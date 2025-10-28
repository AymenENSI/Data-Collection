import os
import psycopg2
from flask import Flask, jsonify
import json
import paho.mqtt.client as mqtt
from datetime import datetime
import threading

app = Flask(__name__)

# Database configuration (depuis les variables d'environnement Docker)
DB_HOST = os.getenv("DB_HOST", "postgres")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_NAME = os.getenv("DB_NAME", "data_collection")
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASSWORD = os.getenv("DB_PASSWORD", "postgres")

def get_db_connection():
    return psycopg2.connect(
        dbname=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD,
        host=DB_HOST,
        port=DB_PORT
    )

# MQTT configuration (depuis les variables d'environnement Docker)
MQTT_BROKER = os.getenv("MQTT_BROKER", "mosquitto")
MQTT_PORT = int(os.getenv("MQTT_PORT", 1883))
MQTT_TOPIC = "esp32/data"


# MQTT callbacks
def on_connect(client, userdata, flags, reasonCode, properties=None):
    if reasonCode == 0:
        print(f"Connected to MQTT broker {MQTT_BROKER}:{MQTT_PORT}")
        client.subscribe(MQTT_TOPIC)
    else:
        print(f"Failed to connect, reason code {reasonCode}")

def on_message(client, userdata, msg):
    global mqtt_data
    try:
        payload = msg.payload.decode()
        #payload = payload.replace("nan", "null")  # corriger les NaN
        data = json.loads(payload)
        print(f"MQTT received: {data}")

        # Vérifier si les valeurs sont valides
        if any(str(data[key]).lower() == 'nan' for key in ['temperature', 'humidity', 'light', 'gas']):
            print("Invalid data received, skipping insertion")
            return

        mqtt_data = data  # stocker le dernier message valide

        # Insert into PostgreSQL
        device_id = data.get('device_id')
        temperature = data.get('temperature', 0)
        humidity = data.get('humidity', 0)
        light = data.get('light', 0)
        gas = data.get('gas', 0)

        now = datetime.now()
        date_str = now.date()
        hour_str = now.time()

        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO sensor_data (device_id, temperature, humidity, light, gas, date, hour)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """, (device_id, temperature, humidity, light, gas, date_str, hour_str))
        conn.commit()
        cur.close()
        conn.close()

        print(f"Data inserted successfully from device {device_id}")

    except Exception as e:
        print(f"Error handling MQTT message: {e}")

# Initialize MQTT client
mqtt_client = mqtt.Client(client_id="", protocol=mqtt.MQTTv5)
mqtt_client.on_connect = on_connect
mqtt_client.on_message = on_message

def start_mqtt():
    """Lance le client MQTT dans un thread séparé"""
    try:
        mqtt_client.connect(MQTT_BROKER, MQTT_PORT, 60)
        mqtt_client.loop_forever()
    except Exception as e:
        print(f"❌ Could not connect to MQTT broker: {e}")

# Lancer MQTT dans un thread séparé
threading.Thread(target=start_mqtt, daemon=True).start()


# Flask routes

@app.route('/')
def index():
    return jsonify({"message": "MQTT Flask API running"})

@app.route('/last', methods=['GET'])
def last_message():
    """Retourne le dernier message MQTT reçu"""
    global mqtt_data
    if not mqtt_data:
        return jsonify({"message": "No MQTT data received yet"})
    return jsonify(mqtt_data)


# Run Flask app

if __name__ == '__main__':
    app.run(host="0.0.0.0", port=5000, debug=False)
