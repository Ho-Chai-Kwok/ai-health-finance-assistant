import os, snowflake.connector
from flask import Flask, request, jsonify
from flask_cors import CORS
from datetime import datetime
from ml_predictor import FoodMLClassifier
app = Flask(__name__)
CORS(app)
print("Pre-loading ML models...")
predictor = FoodMLClassifier() 
print("Models ready!")

def get_predictor():
    return predictor

def get_conn():
    return snowflake.connector.connect(
        account = os.environ["SNOWFLAKE_ACCOUNT"],
        user = os.environ["SNOWFLAKE_USER"],
        password = os.environ["SNOWFLAKE_PASSWORD"],
        warehouse = 'FOOD_WH',
        database = 'FOOD_DB',
        schema = 'CLEAN'
    )

@app.route('/health')
def health():
    return jsonify({"status" : "ok", "version" : "3.0.0", "ml" : "enabled"})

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
    cur.execute('''
        SELECT name, calories, protein, carbs, fat, fiber, sugar
        FROM FOODS WHERE name LIKE %s LIMIT 1
                ''', (f'%{top_food.split()[0].lower()}%',))
    row = cur.fetchone()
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
            "sugar": row[6]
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
    cur.execute('''
        SELECT name, calories, protein, carbs, fat, fiber, sugar
        FROM FOODS WHERE name LIKE %s LIMIT 3
                ''', (f"%{food_name.lower()}%", ))
    rows = [{"name" : row[0], "calories" : row[1], "protein" : row[2], "carbs" : row[3], "fat" : row[4], "fiber" : row[5], "sugar" : row[6]} for row in cur.fetchall()]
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
    cur.execute("""
        SELECT name, calories, protein, carbs, fat, fiber, sugar, nutrition_category
        FROM FOODS WHERE name LIKE %s LIMIT 5
    """, (f"%{name.lower()}%",))
    rows = [{"name":r[0],"calories":r[1],"protein":r[2],"carbs":r[3],
             "fat":r[4],"fiber":r[5],"sugar":r[6],"category":r[7]}
            for r in cur.fetchall()]
    conn.close()
    if not rows:
        return jsonify({"error": f"{name} not found"}), 404
    return jsonify(rows)

@app.route('/analyse', methods=['POST'])
def analyse():
    data      = request.json
    items     = data.get("items", [])
    meal_name = data.get("meal_name", "unnamed")
    conn      = get_conn()
    cur       = conn.cursor()
    totals    = {"calories":0.0,"protein":0.0,"carbs":0.0,
                 "fat":0.0,"fiber":0.0,"sugar":0.0}
    breakdown = []
    try:
        for item in items:
            cur.execute("""
                SELECT name, calories, protein, carbs, fat, fiber, sugar
                FROM FOODS WHERE name LIKE %s LIMIT 1
            """, (f"%{item['name'].lower()}%",))
            row = cur.fetchone()
            if row:
                qty   = item.get('quantity', 1)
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
                cur.execute("""
                    INSERT INTO MEAL_LOGS
                    (meal_name,food_name,quantity,calories,protein,carbs,fat,fiber,sugar)
                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
                """, (meal_name, entry['name'], qty, entry['calories'],
                      entry['protein'], entry['carbs'], entry['fat'],
                      entry['fiber'], entry['sugar']))
        conn.commit()
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    finally:
        conn.close()

    return jsonify({
        "meal":      meal_name,
        "totals":    {k: round(v,1) for k,v in totals.items()},
        "breakdown": breakdown,
        "logged_at": datetime.utcnow().isoformat()
    })
@app.route('/history')
def history():
    conn = get_conn()
    cur  = conn.cursor()
    cur.execute("""
        SELECT meal_name, SUM(calories), SUM(protein), DATE(logged_at)
        FROM MEAL_LOGS
        GROUP BY meal_name, DATE(logged_at)
        ORDER BY DATE(logged_at) DESC LIMIT 10
    """)
    rows = [{"meal":r[0],"calories":r[1],"protein":r[2],"date":str(r[3])}
            for r in cur.fetchall()]
    conn.close()
    return jsonify(rows)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5001, debug=True)