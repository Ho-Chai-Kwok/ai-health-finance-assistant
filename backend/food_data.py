"""Where food data and meal logs live.

Snowflake is used when SNOWFLAKE_ACCOUNT / SNOWFLAKE_USER /
SNOWFLAKE_PASSWORD are all set — the original setup (S3 -> Lambda ->
Snowflake COPY INTO, tables FOOD_DB.CLEAN.FOODS and MEAL_LOGS).

Without them (the public demo), a bundled copy of the USDA SR Legacy food
table (data/foods.csv, built by scripts/build_food_csv.py) is loaded into
SQLite. Meal logs then go to a local SQLite file and reset when the server
restarts.

Meal logs can live elsewhere: with MEALS_DATABASE_URL set (a Postgres URL,
e.g. Supabase's connection pooler), they're stored there permanently;
otherwise they go wherever the foods are.

All of these return a DB-API connection, and queries use %s placeholders,
so callers don't care which one they got.
"""
import csv
import os
import re
import sqlite3
import threading

DATA_CSV = os.path.join(os.path.dirname(__file__), "data", "foods.csv")
SQLITE_PATH = os.environ.get("FOOD_DB_PATH", "/tmp/food.db")

USE_SNOWFLAKE = all(
    os.environ.get(k) for k in ("SNOWFLAKE_ACCOUNT", "SNOWFLAKE_USER", "SNOWFLAKE_PASSWORD")
)

_init_lock = threading.Lock()
_initialised = False


class _Cursor:
    """sqlite3 cursor that accepts Snowflake-style %s placeholders."""

    def __init__(self, cur):
        self._cur = cur

    def execute(self, sql, params=()):
        self._cur.execute(sql.replace("%s", "?"), params)
        return self

    def fetchone(self):
        return self._cur.fetchone()

    def fetchall(self):
        return self._cur.fetchall()

    @property
    def rowcount(self):
        return self._cur.rowcount


class _Connection:
    def __init__(self, conn):
        self._conn = conn

    def cursor(self):
        return _Cursor(self._conn.cursor())

    def commit(self):
        self._conn.commit()

    def close(self):
        self._conn.close()


def _init_sqlite():
    global _initialised
    with _init_lock:
        if _initialised:
            return
        conn = sqlite3.connect(SQLITE_PATH)
        conn.executescript(
            """
            DROP TABLE IF EXISTS FOODS;
            CREATE TABLE FOODS (
                name TEXT, calories REAL, protein REAL, carbs REAL,
                fat REAL, fiber REAL, sugar REAL, nutrition_category TEXT,
                kind TEXT
            );
            CREATE TABLE IF NOT EXISTS MEAL_LOGS (
                user_id TEXT,
                meal_name TEXT, food_name TEXT, quantity REAL,
                calories REAL, protein REAL, carbs REAL,
                fat REAL, fiber REAL, sugar REAL,
                logged_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """
        )
        with open(DATA_CSV, newline="", encoding="utf-8") as f:
            rows = [
                (r["name"], float(r["calories"]), float(r["protein"]), float(r["carbs"]),
                 float(r["fat"]), float(r["fiber"]), float(r["sugar"]), r["nutrition_category"],
                 r.get("kind", "ingredient"))
                for r in csv.DictReader(f)
            ]
        conn.executemany("INSERT INTO FOODS VALUES (?,?,?,?,?,?,?,?,?)", rows)
        conn.execute("CREATE INDEX IF NOT EXISTS foods_name ON FOODS(name)")
        conn.commit()
        conn.close()
        _initialised = True
        print(f"Loaded {len(rows)} foods from {os.path.basename(DATA_CSV)} into SQLite")


def get_conn():
    if USE_SNOWFLAKE:
        import snowflake.connector

        return snowflake.connector.connect(
            account=os.environ["SNOWFLAKE_ACCOUNT"],
            user=os.environ["SNOWFLAKE_USER"],
            password=os.environ["SNOWFLAKE_PASSWORD"],
            warehouse="FOOD_WH",
            database="FOOD_DB",
            schema="CLEAN",
        )
    _init_sqlite()
    return _Connection(sqlite3.connect(SQLITE_PATH, check_same_thread=False))


def source_name():
    return "snowflake" if USE_SNOWFLAKE else "usda-sr-legacy (bundled)"


# ---- Meal logs ---------------------------------------------------------

MEALS_DATABASE_URL = os.environ.get("MEALS_DATABASE_URL")
_pg_lock = threading.Lock()
_pg_ready = False


def _init_postgres(conn):
    global _pg_ready
    with _pg_lock:
        if _pg_ready:
            return
        with conn.cursor() as cur:
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS meal_logs (
                    id         bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
                    meal_name  text NOT NULL,
                    food_name  text NOT NULL,
                    quantity   double precision NOT NULL,
                    calories   double precision, protein double precision,
                    carbs      double precision, fat     double precision,
                    fiber      double precision, sugar   double precision,
                    logged_at  timestamptz NOT NULL DEFAULT now()
                )
                """
            )
            # One person's log each (Supabase Auth user id); rows logged
            # before accounts existed have none and are never shown.
            cur.execute("ALTER TABLE meal_logs ADD COLUMN IF NOT EXISTS user_id uuid")
            cur.execute("CREATE INDEX IF NOT EXISTS meal_logs_user ON meal_logs (user_id, logged_at DESC)")
            # Only this backend (the table owner) touches it. With RLS on and
            # no policies, Supabase's public API keys can't read or write it.
            cur.execute("ALTER TABLE meal_logs ENABLE ROW LEVEL SECURITY")
        conn.commit()
        _pg_ready = True


def get_meals_conn():
    if MEALS_DATABASE_URL:
        import psycopg

        # prepare_threshold=None: Supabase's transaction pooler can't keep
        # server-side prepared statements between requests.
        conn = psycopg.connect(MEALS_DATABASE_URL, prepare_threshold=None, connect_timeout=10)
        _init_postgres(conn)
        return conn
    return get_conn()


def meals_id_column():
    """Column that identifies one meal-log row: Postgres has an id, the
    SQLite fallback its built-in rowid; Snowflake's table has neither."""
    if MEALS_DATABASE_URL:
        return "id"
    return None if USE_SNOWFLAKE else "rowid"


def meals_source_name():
    if MEALS_DATABASE_URL:
        return "postgres"
    return "snowflake" if USE_SNOWFLAKE else "sqlite (resets on restart)"


FOOD_COLUMNS = "name, calories, protein, carbs, fat, fiber, sugar, nutrition_category"

_STOP = {"with", "and", "of", "the", "a", "an", "in", "on", "or", "nfs", "ns", "fresh"}
_PENALTY = ("meatless", "dried", "dehydrated", "babyfood", "baby food", "substitute",
            "imitation", "powder", "mix,", "dry mix", "fast food", "'s,", "topping from",
            "frozen", "restaurant", "school lunch",
            # restaurant chains in SR Legacy
            "burger king", "pizza hut", "taco bell", "kfc", "subway", "papa john",
            "little caesars", "popeyes", "applebee", "olive garden", "chick-fil-a",
            "carrabba", "on the border", "t.g.i.", "domino", "dunkin", "starbucks",
            # condiments that share a dish's first word ("steak sauce")
            "sauce", "dressing", "spread", "seasoning", "rolls", "cuban", "creamer",
            "sticks", "nuggets", "crackers", "snack", "pepperidge farm",
            "food distribution program")
_BONUS = ("raw", "cooked", "nfs", "boiled", "baked", "roasted", "grilled", "plain")


def _stem(w):
    if len(w) > 4 and w.endswith("ies"):
        return w[:-3] + "y"
    if len(w) > 3 and w.endswith("es") and w[-3] in "sxzh":
        return w[:-2]
    if len(w) > 3 and w.endswith("s") and not w.endswith("ss"):
        return w[:-1]
    return w


def _words(text):
    return [_stem(w) for w in re.findall(r"[a-z]+", text.lower()) if w not in _STOP]


# British (and a few everyday) names for foods USDA lists differently.
_SYNONYMS = {
    "porridge": "oatmeal", "crisps": "potato chips", "chips": "french fries",
    "prawn": "shrimp", "prawns": "shrimp", "aubergine": "eggplant",
    "courgette": "zucchini", "mince": "ground beef", "biscuit": "cookie",
    "biscuits": "cookies", "jacket potato": "baked potato", "burger": "hamburger",
    "burgers": "hamburger", "yoghurt": "yogurt", "coriander": "cilantro",
    "spring onion": "green onion", "rocket": "arugula",
    "donut": "doughnut", "donuts": "doughnuts", "cup cakes": "cupcakes",
}


def _apply_synonyms(term):
    t = " " + " ".join(str(term).lower().split()) + " "
    for uk, us in sorted(_SYNONYMS.items(), key=lambda kv: -len(kv[0])):
        t = t.replace(f" {uk} ", f" {us} ")
    return t.strip()


def search_foods_scored(cur, term, limit=5):
    """[(row, coverage)] best first; coverage = share of the search words
    found in the food's name (1.0 = every word).

    Rows are FOOD_COLUMNS (+ kind). One score: word coverage first, then
    the search words being the name's main part ("coffee, brewed"), plain
    foods over dried / baby food / branded / condiments, dishes for
    multi-word searches, and fewest extra words. Works on Snowflake and
    SQLite.
    """
    query = _words(_apply_synonyms(str(term)[:80]))[:6]
    query = [w for w in dict.fromkeys(query) if len(w) >= 2]
    if not query:
        return []
    kind_col = "'' AS kind" if USE_SNOWFLAKE else "kind"
    where = " OR ".join("name LIKE %s" for _ in query)
    cur.execute(f"SELECT {FOOD_COLUMNS}, {kind_col} FROM FOODS WHERE {where} LIMIT 5000",
                tuple(f"%{w}%" for w in query))
    scored = []
    q = set(query)
    for row in cur.fetchall():
        name = row[0].lower()
        words = _words(name)
        wordset = set(words)
        # Whole words count fully; a word that only starts a longer one
        # ("macaron" in "macaroni") counts half, so it can't pass for a
        # full match (and the AI estimate gets a chance instead).
        hits = sum(1 if w in wordset else 0.5 if any(x.startswith(w) for x in wordset) else 0
                   for w in query)
        if not hits:
            continue
        coverage = hits / len(query)
        # USDA names read "main food, details": reward the search words
        # being the main part ("coffee, brewed"; "cake, chocolate").
        parts = name.split(",")
        main = set(_words(parts[0]))
        head = main | set(_words(parts[1] if len(parts) > 1 else ""))
        exact_main = 1 if main == q else 0
        head_cov = len(q & head) / len(q)
        starts = 1 if words and words[0] in q else 0
        penalty = sum(p in name and p.strip(",") not in q for p in _PENALTY)
        bonus = 1 if any(b in wordset for b in _BONUS) else 0
        nfs = 1 if "nfs" in name else 0
        dish = 1 if (row[8] == "dish" and len(query) > 1) else 0
        extra = len(wordset - q)
        score = (coverage * 100 + exact_main * 10 + head_cov * 6 + starts * 3 + nfs * 1.5
                 + bonus * 2 + dish * 2 - penalty * 6 - extra * 1.2 - len(name) / 200)
        scored.append(((-score,), row, coverage))
    scored.sort(key=lambda t: t[0])
    return [(row, coverage) for _, row, coverage in scored[:limit]]


def search_foods(cur, term, limit=5):
    """Best matches for a food name, as rows of FOOD_COLUMNS (+ kind)."""
    return [row for row, _ in search_foods_scored(cur, term, limit)]


# ---- Meal logs ---------------------------------------------------------

MEALS_DATABASE_URL = os.environ.get("MEALS_DATABASE_URL")
_pg_lock = threading.Lock()
_pg_ready = False


def _init_postgres(conn):
    global _pg_ready
    with _pg_lock:
        if _pg_ready:
            return
        with conn.cursor() as cur:
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS meal_logs (
                    id         bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
                    meal_name  text NOT NULL,
                    food_name  text NOT NULL,
                    quantity   double precision NOT NULL,
                    calories   double precision, protein double precision,
                    carbs      double precision, fat     double precision,
                    fiber      double precision, sugar   double precision,
                    logged_at  timestamptz NOT NULL DEFAULT now()
                )
                """
            )
            # One person's log each (Supabase Auth user id); rows logged
            # before accounts existed have none and are never shown.
            cur.execute("ALTER TABLE meal_logs ADD COLUMN IF NOT EXISTS user_id uuid")
            cur.execute("CREATE INDEX IF NOT EXISTS meal_logs_user ON meal_logs (user_id, logged_at DESC)")
            # Only this backend (the table owner) touches it. With RLS on and
            # no policies, Supabase's public API keys can't read or write it.
            cur.execute("ALTER TABLE meal_logs ENABLE ROW LEVEL SECURITY")
        conn.commit()
        _pg_ready = True


def get_meals_conn():
    if MEALS_DATABASE_URL:
        import psycopg

        # prepare_threshold=None: Supabase's transaction pooler can't keep
        # server-side prepared statements between requests.
        conn = psycopg.connect(MEALS_DATABASE_URL, prepare_threshold=None, connect_timeout=10)
        _init_postgres(conn)
        return conn
    return get_conn()


def meals_source_name():
    if MEALS_DATABASE_URL:
        return "postgres"
    return "snowflake" if USE_SNOWFLAKE else "sqlite (resets on restart)"


FOOD_COLUMNS = "name, calories, protein, carbs, fat, fiber, sugar, nutrition_category"


# Plain whole foods ("..., raw", "..., whole", "..., cooked") before
# processed, dried, meatless, baby-food or restaurant versions.
_GENERIC_RANK = """(
    CASE WHEN name LIKE '%meatless%' OR name LIKE '%dried%' OR name LIKE '%dehydrated%'
              OR name LIKE '%babyfood%' OR name LIKE '%''s,%' OR name LIKE '%fast foods%'
              OR name LIKE '%restaurant%' OR name LIKE '%substitute%' OR name LIKE '%imitation%'
         THEN 1 ELSE 0 END
  - CASE WHEN name LIKE '%raw%' OR name LIKE '%whole%' OR name LIKE '%cooked%'
              OR name LIKE '%roasted%' OR name LIKE '%baked%'
         THEN 1 ELSE 0 END
)"""


def search_foods(cur, term, limit=5):
    """Best matches for a food name, as rows of FOOD_COLUMNS.

    Ranks foods that *start* with the term ("egg, whole, raw" for "egg")
    above ones that merely contain it ("eggnog", "fat, chicken"), plain
    whole foods above processed ones, and shorter names first. Multi-word
    terms fall back to names containing all the words, then single words.
    Works the same on Snowflake and SQLite.
    """
    term = " ".join(str(term).lower().split())[:60]
    if not term:
        return []
    words = [w for w in term.split() if len(w) >= 3]
    # 1. the whole phrase, 2. a name containing every word ("chicken,
    # broilers or fryers, breast" for "grilled chicken breast"), 3. single
    # words, main noun first: it usually comes last ("grilled salmon").
    attempts = [(term, [])]
    if len(words) > 1:
        for drop in range(len(words)):
            # all words, then all but the leading adjective(s)
            rest = words[drop:]
            if len(rest) > 1:
                attempts.append((rest[-1], rest[:-1]))
    attempts += [(w, []) for w in reversed(words) if w != term]
    for t, also in attempts:
        if len(t) < 3:
            continue
        extra = "".join(" AND name LIKE %s" for _ in also)
        cur.execute(
            f"""
            SELECT {FOOD_COLUMNS} FROM FOODS
            WHERE name LIKE %s{extra}
            ORDER BY CASE WHEN name LIKE %s THEN 0
                          WHEN name LIKE %s THEN 1
                          WHEN name LIKE %s THEN 2
                          ELSE 3 END,
                     {_GENERIC_RANK},
                     LENGTH(name)
            LIMIT {int(limit)}
            """,
            (f"%{t}%", *[f"%{w}%" for w in also], f"{t},%", f"{t}%", f"% {t}%"),
        )
        rows = cur.fetchall()
        if rows:
            return rows
    return []
