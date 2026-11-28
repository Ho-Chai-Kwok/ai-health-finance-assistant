"""Accounts: each user sees only their own meal log.

Stands up a fake Supabase signing-key endpoint (JWKS, ES256), signs tokens
for two users, and drives the real Flask app with its SQLite meal log.

    cd backend && python tests/test_accounts.py
(loads the ML models, so needs FOOD_BERT_MODEL or backend/food_bert_model/)
"""
import json, os, sys, threading, time, http.server, socketserver
import jwt
from cryptography.hazmat.primitives.asymmetric import ec
from jwt.algorithms import ECAlgorithm

key = ec.generate_private_key(ec.SECP256R1())
jwk = json.loads(ECAlgorithm.to_jwk(key.public_key())); jwk.update(kid="test", alg="ES256", use="sig")
other = ec.generate_private_key(ec.SECP256R1())

class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        body = json.dumps({"keys": [jwk]}).encode()
        self.send_response(200); self.send_header("Content-Type", "application/json"); self.end_headers(); self.wfile.write(body)
    def log_message(self, *a): pass
srv = socketserver.TCPServer(("127.0.0.1", 0), H); port = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = f"http://127.0.0.1:{port}"
os.environ["SUPABASE_URL"] = BASE
import tempfile
os.environ["FOOD_DB_PATH"] = os.path.join(tempfile.mkdtemp(), "food.db")
os.environ.setdefault("FOOD_BERT_MODEL", "JacksonKwok/food-nutrition-distilbert")
os.environ.pop("MEALS_DATABASE_URL", None)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from food_app import app
c = app.test_client()

def tok(sub, k=key, **over):
    claims = {"sub": sub, "aud": "authenticated", "iss": f"{BASE}/auth/v1", "exp": int(time.time()) + 600, **over}
    return "Bearer " + jwt.encode(claims, k, algorithm="ES256", headers={"kid": "test"})
A, B = "11111111-1111-1111-1111-111111111111", "22222222-2222-2222-2222-222222222222"
meal = lambda h, food: c.post("/analyse", json={"meal_name": "lunch", "items": [{"name": food}]}, headers=h)
failures, total = [], [0]
def ok(cond, label):
    total[0] += 1
    print(("PASS " if cond else "FAIL ") + label)
    if not cond: failures.append(label)

ok(meal({}, "banana").status_code == 401, "signed out: logging a meal is refused")
ok(c.get("/history").status_code == 401, "signed out: history is refused")
ra = meal({"Authorization": tok(A)}, "banana")
rb = meal({"Authorization": tok(B)}, "egg")
ok(ra.status_code == 200, "user A logs banana")
ok(rb.status_code == 200, "user B logs egg")
a_cal = ra.get_json()["totals"]["calories"]
b_cal = rb.get_json()["totals"]["calories"]
ha = c.get("/history", headers={"Authorization": tok(A)}).get_json()
hb = c.get("/history", headers={"Authorization": tok(B)}).get_json()
ok(len(ha) == 1 and ha[0]["calories"] == a_cal, f"A sees only A's meal ({ha})")
ok(len(hb) == 1 and hb[0]["calories"] == b_cal, f"B sees only B's meal ({hb})")
ok(meal({"Authorization": tok(A, k=other)}, "x").status_code == 401, "token signed with a different key is refused")
ok(meal({"Authorization": tok(A, exp=int(time.time()) - 5)}, "x").status_code == 401, "expired token is refused")
ok(meal({"Authorization": tok(A, aud="anon")}, "x").status_code == 401, "wrong audience is refused")
ok(meal({"Authorization": tok(A, iss="https://evil.example/auth/v1")}, "x").status_code == 401, "wrong issuer is refused")
ok(meal({"Authorization": "Bearer not-a-token"}, "x").status_code == 401, "garbage token is refused")
ok(c.get("/food/banana").status_code == 200, "food search still works signed out")

# Deleting: only your own entries.
a_id = c.get("/history", headers={"Authorization": tok(A)}).get_json()[0]["id"]
ok(c.delete(f"/history/{a_id}").status_code == 401, "signed out: deleting is refused")
ok(c.delete(f"/history/{a_id}", headers={"Authorization": tok(B)}).status_code == 404, "B can't delete A's entry")
ok(len(c.get("/history", headers={"Authorization": tok(A)}).get_json()) == 1, "...and A's entry is still there")
ok(c.delete(f"/history/{a_id}", headers={"Authorization": tok(A)}).status_code == 200, "A deletes their own entry")
ok(c.get("/history", headers={"Authorization": tok(A)}).get_json() == [], "...and it's gone")
ok(len(c.get("/history", headers={"Authorization": tok(B)}).get_json()) == 1, "B's entry is untouched")

print(f"\n{total[0] - len(failures)} passed, {len(failures)} failed")
sys.exit(1 if failures else 0)
