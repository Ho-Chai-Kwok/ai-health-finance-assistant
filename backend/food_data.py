"""Where food data and meal logs live.

Snowflake is used when SNOWFLAKE_ACCOUNT / SNOWFLAKE_USER /
SNOWFLAKE_PASSWORD are all set — the original setup (S3 -> Lambda ->
Snowflake COPY INTO, tables FOOD_DB.CLEAN.FOODS and MEAL_LOGS).

Without them (the public demo), a bundled copy of the USDA SR Legacy food
table (data/foods.csv, built by scripts/build_food_csv.py) is loaded into
SQLite. Meal logs then go to a local SQLite file and reset when the server
restarts.

Both return a DB-API connection, and queries use Snowflake's %s
placeholders, so callers don't care which one they got.
"""
import csv
import os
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
                fat REAL, fiber REAL, sugar REAL, nutrition_category TEXT
            );
            CREATE TABLE IF NOT EXISTS MEAL_LOGS (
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
                 float(r["fat"]), float(r["fiber"]), float(r["sugar"]), r["nutrition_category"])
                for r in csv.DictReader(f)
            ]
        conn.executemany("INSERT INTO FOODS VALUES (?,?,?,?,?,?,?,?)", rows)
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
