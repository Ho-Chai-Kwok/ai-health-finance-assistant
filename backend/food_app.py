from flask import Flask, request, jsonify
from datetime import datetime, timezone
from ml_predictor import FoodMLClassifier
from food_data import get_conn, get_meals_conn, source_name, meals_source_name, meals_id_column, search_foods_scored
import auth
import ai_estimate
import limits

# Served under /nutrition by server.py (CORS is handled there).
app = Flask(__name__)
print("Pre-loading ML models...")
predictor = FoodMLClassifier()
print("Models ready!")

def get_predictor():
    return predictor


def find_foods(cur, term, limit=5):
    """USDA matches for `term`, with an AI estimate first when none of them
    contains every search word. Estimates obey the AI spending limits; if
    AI is off or over its limit, the partial USDA matches are returned."""
    if ai_estimate.is_estimate_name(term):
        row = ai_estimate.cached(term) or _try_estimate(term)
        return [row] if row else []
    scored = search_foods_scored(cur, term, limit)
    rows = [row for row, _ in scored]
    if scored and scored[0][1] >= 1.0:
        return rows
    est = _try_estimate(term)
    return ([est] + rows)[:limit] if est else rows


def _try_estimate(term):
    if ai_estimate.cached(term) is None:
        try:
            limits.spend_for_ip(limits.ip_from_headers(request.headers, request.remote_addr), 1)
        except limits.LimitError:
            return None
    try:
        return ai_estimate.estimate(term)
    except Exception as e:
        print("AI ESTIMATE ERROR:", e)
        return None

@app.route('/health')
def health():
    return jsonify({"status" : "ok", "version" : "3.1.0", "ml" : "enabled", "data" : source_name(), "meal_logs" : meals_source_name(), "accounts" : auth.ENABLED})

@app.route('/predict/image', methods = ['POST'])
def predict_image():
    if 'image' not in request.files:
        return jsonify({"error" : "No image uploaded"}), 400
    image_bytes = request.files['image'].read()
    p = get_predictor()

    predictions = p.predict_from_image(image_bytes)
    top_food= predictions[0]['food']

    conn = get_conn()
    cur = conn.cursor()
    found = find_foods(cur, top_food, limit=1)
    row = found[0] if found else None
    conn.close()

    nutrition = {}
    if row:
        nutrition = {   
            "name": row[0],
            "calories": row[1],
            "protein": row[2],
            "carbs": row[3],
            "fat": row[4],
            "fiber": row[5],
            "sugar": row[6],
            "category": row[7],
            "source": {"ai": "ai_estimate", "dish": "usda_dish"}.get(row[8], "usda"),
        }
    return jsonify({
        "predictions" : predictions,
        "top_food" : top_food,
        "nutrition" : nutrition,
        "category" : p.predict_category(top_food)
    })

@app.route('/predict/text', methods = ['POST'])
def predict_text():
    data = request.json
    food_name = data.get('food', '')
    p = get_predictor()
    category = p.predict_category(food_name)
    conn = get_conn()
    cur = conn.cursor()
    rows = [{"name" : row[0], "calories" : row[1], "protein" : row[2], "carbs" : row[3], "fat" : row[4], "fiber" : row[5], "sugar" : row[6]} for row in find_foods(cur, food_name, limit=3)]
    conn.close()
    return jsonify({
        "food" : food_name,
        "predicted_category" : category,
        "matches" : rows
    })

@app.route('/food/<name>')
def look_up_food(name):
    conn = get_conn()
    cur  = conn.cursor()
    rows = [{"name":r[0],"calories":r[1],"protein":r[2],"carbs":r[3],
             "fat":r[4],"fiber":r[5],"sugar":r[6],"category":r[7],
             "source": {"ai": "ai_estimate", "dish": "usda_dish"}.get(r[8], "usda")}
            for r in find_foods(cur, name, limit=5)]
    conn.close()
    if not rows:
        return jsonify({"error": f"{name} not found"}), 404
    return jsonify(rows)

@app.route('/analyse', methods=['POST'])
def analyse():
    data      = request.json
    items     = data.get("items", [])
    meal_name = data.get("meal_name", "unnamed")
    try:
        user_id = auth.user_id_from_header(request.headers.get("Authorization"))
    except auth.AuthError as e:
        return jsonify({"error": str(e), "auth_required": True}), 401
    if not isinstance(items, list) or not items or len(items) > 20:
        return jsonify({"error": "Send 1 to 20 items"}), 400
    meal_name = str(meal_name)[:80]
    conn      = get_conn()          # food lookups
    cur       = conn.cursor()
    meals     = get_meals_conn()    # where the log is written
    mcur      = meals.cursor()
    totals    = {"calories":0.0,"protein":0.0,"carbs":0.0,
                 "fat":0.0,"fiber":0.0,"sugar":0.0}
    breakdown = []
    try:
        for item in items:
            found = find_foods(cur, str(item.get('name', '')), limit=1)
            row = found[0] if found else None
            if row:
                try:
                    # quantity = portions of 100 g (the USDA unit): 1 g to 5 kg
                    qty = min(max(float(item.get('quantity', 1)), 0.01), 50)
                except (TypeError, ValueError):
                    qty = 1
                entry = {
                    "name":     row[0], "quantity": qty,
                    "calories": round(row[1]*qty, 1),
                    "protein":  round(row[2]*qty, 1),
                    "carbs":    round(row[3]*qty, 1),
                    "fat":      round(row[4]*qty, 1),
                    "fiber":    round(row[5]*qty, 1),
                    "sugar":    round(row[6]*qty, 1),
                }
                breakdown.append(entry)
                for k in totals: totals[k] += entry[k]
                mcur.execute("""
                    INSERT INTO MEAL_LOGS
                    (user_id,meal_name,food_name,quantity,calories,protein,carbs,fat,fiber,sugar)
                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                """, (user_id, meal_name, entry['name'], qty, entry['calories'],
                      entry['protein'], entry['carbs'], entry['fat'],
                      entry['fiber'], entry['sugar']))
        meals.commit()
    except Exception as e:
        print("MEAL LOG ERROR:", e)
        return jsonify({"error": "Could not save the meal. Please try again."}), 500
    finally:
        conn.close()
        meals.close()

    return jsonify({
        "meal":      meal_name,
        "totals":    {k: round(v,1) for k,v in totals.items()},
        "breakdown": breakdown,
        "logged_at": datetime.utcnow().isoformat()
    })
def _iso_utc(value):
    """Postgres gives a datetime, SQLite a 'YYYY-MM-DD HH:MM:SS' UTC string."""
    if hasattr(value, "isoformat"):
        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
    return str(value).replace(" ", "T") + "Z" if value else None


@app.route('/history')
def history():
    try:
        user_id = auth.user_id_from_header(request.headers.get("Authorization"))
    except auth.AuthError as e:
        return jsonify({"error": str(e), "auth_required": True}), 401
    conn = get_meals_conn()
    cur  = conn.cursor()
    # Only this person's meals (with accounts off, the shared log).
    where, params = ("WHERE user_id = %s", (user_id,)) if user_id else ("WHERE user_id IS NULL", ())
    # One row per food logged, newest first, with the exact time (UTC,
    # ISO 8601) so the app can show local times and group by local day.
    id_col = meals_id_column() or "NULL"
    cur.execute(f"""
        SELECT food_name, meal_name, quantity, calories, protein, carbs, fat, logged_at, {id_col}
        FROM MEAL_LOGS
        {where}
        ORDER BY logged_at DESC LIMIT 200
    """, params)
    rows = [{
        "food":     r[0],
        "source":   "scan" if (r[1] or "").startswith("scan") else "manual",
        "grams":    round((r[2] or 0) * 100),
        "calories": round(r[3] or 0, 1),
        "protein":  round(r[4] or 0, 1),
        "carbs":    round(r[5] or 0, 1),
        "fat":      round(r[6] or 0, 1),
        "logged_at": _iso_utc(r[7]),
        "id":       r[8],
    } for r in cur.fetchall()]
    conn.close()
    return jsonify(rows)

@app.route('/history/<int:entry_id>', methods=['DELETE'])
def delete_entry(entry_id):
    """Delete one logged food, only if it belongs to the signed-in user."""
    try:
        user_id = auth.user_id_from_header(request.headers.get("Authorization"))
    except auth.AuthError as e:
        return jsonify({"error": str(e), "auth_required": True}), 401
    id_col = meals_id_column()
    if not id_col:
        return jsonify({"error": "Deleting isn't supported for this meal log"}), 400
    owner, params = ("user_id = %s", (entry_id, user_id)) if user_id else ("user_id IS NULL", (entry_id,))
    conn = get_meals_conn()
    try:
        cur = conn.cursor()
        cur.execute(f"DELETE FROM MEAL_LOGS WHERE {id_col} = %s AND {owner}", params)
        deleted = cur.rowcount
        conn.commit()
    finally:
        conn.close()
    if not deleted:
        return jsonify({"error": "Entry not found"}), 404
    return jsonify({"deleted": entry_id})


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5001, debug=True)