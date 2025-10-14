import psycopg2
from flask import Flask, request, jsonify
import ssl

app = Flask(__name__)

# -----------------------------
# Data base configuration
def get_db_connection():
    conn = psycopg2.connect(
            dbname="Data_coll",          # Database name
            user="postgres",            # Username
            password="admin",           # Password
            host="localhost",           # Host (local machine)
            port="5432"                 # PostgreSQL default port
        )
    return conn


# -----------------------------
# POST : ajouter des données
# -----------------------------
@app.route('/rawdata', methods=['POST'])
def add_raw_data():
    data = request.get_json()
    try:
        #id = data['id']
        temperature = data['temperature']
        humidity = data['humidity']
        distance = data['distance']
    except KeyError:
        return jsonify({"error": "Missing data"}), 400

    conn = get_db_connection()
    cur = conn.cursor()

    try:
        cur.execute(
            """INSERT INTO "data" ( temperature, humidity, distance)
               VALUES (%s, %s, %s)""",
            (temperature, humidity, distance)
        )
        conn.commit()
        return jsonify({"message": "Data added successfully"})
    except psycopg2.errors.UniqueViolation:
        conn.rollback()
        return jsonify({"error": f"L'ID {id} existe déjà."}), 409
    except Exception as e:
        conn.rollback()
        return jsonify({"error": str(e)}), 500
    finally:
        cur.close()
        conn.close()


if __name__ == '__main__':
    # ⚠️ En prod, utiliser gunicorn ou waitress au lieu du serveur dev Flask
    # Exemple avec TLS (à activer si tu veux HTTPS):
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(certfile="cert.pem", keyfile="key.pem")
    app.run(
        host="0.0.0.0",
        port=5000,
        ssl_context= context ,
        debug= True
    )
