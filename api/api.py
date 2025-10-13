import psycopg2
from flask import Flask, jsonify
import json
import paho.mqtt.client as mqtt
from datetime import datetime
import threading
import os

app = Flask(__name__)

# -----------------------------
# Database configuration
# -----------------------------
def get_db_connection():
    return psycopg2.connect(
        dbname=os.getenv("DB_NAME", "data_collection"),
        user=os.getenv("DB_USER", "postgres"),
        password=os.getenv("DB_PASSWORD", "postgres"),
        host=os.getenv("DB_HOST", "db"),  
        port=os.getenv("DB_PORT", "5432")
    )

# -----------------------------
# MQTT configuration
# -----------------------------
MQTT_BROKER = MQTT_BROKER = os.getenv("MQTT_BROKER", "192.168.1.53")
MQTT_PORT = 1883
MQTT_TOPIC = "esp32/data"

# -----------------------------
# MQTT callbacks
# -----------------------------

# Store data in Flask application context
def get_last_message():
    if not hasattr(app, 'last_mqtt_message'):
        app.last_mqtt_message = {}
    return app.last_mqtt_message

def set_last_message(message):
    app.last_mqtt_message = message
def on_connect(client, userdata, flags, reasonCode, properties):
    if reasonCode == 0:
        print("Connected successfully to MQTT broker (v5)")
        client.subscribe(MQTT_TOPIC)
    else:
        print(f"Failed to connect, reason code {reasonCode}")

def on_message(client, userdata, msg):
    try:
        payload = msg.payload.decode()
        payload = payload.replace("nan", "null")
        data = json.loads(payload)

        print(f"MQTT received raw: {data}")

        # Check if values are valid (not NaN)
        if any(str(data[key]).lower() == 'nan' for key in ['temperature', 'humidity', 'light', 'gas']):
            print("Invalid data received, skipping insertion")
            return

        # Store the last valid message
        set_last_message(data)

        # -----------------------------
        # Insert into PostgreSQL
        # -----------------------------
        device_id = data['device_id']
        temperature = data['temperature']
        humidity = data['humidity']
        light = data['light']
        gas = data['gas']

        if temperature == 'nan' :
            temperature = 1
        if humidity == 'nan' :
            humidity = 1
            return
        if light == 'nan' :
            light = 1   
        if gas == 'nan' or gas == 0:
            gas = 1

        now = datetime.now()
        date_str = now.date()
        hour_str = now.time()

        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO sensor_data
            (device_id, temperature, humidity, light, gas, date, hour)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """, (device_id, temperature, humidity, light, gas, date_str, hour_str))
        conn.commit()
        cur.close()
        conn.close()
        print(f"Data inserted successfully from device {device_id}")

    except Exception as e:
        print(f"Error handling MQTT message: {e}")

# -----------------------------
# Initialize MQTT client
# -----------------------------
mqtt_client = mqtt.Client(client_id="", protocol=mqtt.MQTTv5)
mqtt_client.on_connect = on_connect
mqtt_client.on_message = on_message

def start_mqtt():
    """Starts the MQTT client in a separate thread"""
    try:
        mqtt_client.connect(MQTT_BROKER, MQTT_PORT, 60)
        mqtt_client.loop_forever()  # Bloquant
    except Exception as e:
        print(f"Could not connect to MQTT broker: {e}")

# Start MQTT in a separate thread
threading.Thread(target=start_mqtt, daemon=True).start()

# -----------------------------
# Flask routes
# -----------------------------
@app.route('/')
def index():
    return jsonify({"message": "MQTT Flask API running"})

@app.route('/last', methods=['GET'])
def last_message():
    """Returns the last received MQTT message"""
    last_data = get_last_message()
    if not last_data or len(last_data) == 0:
        return jsonify({"message": "No MQTT data received yet"})
    return jsonify(last_data.copy())

# -----------------------------
# Run Flask app
# -----------------------------
if __name__ == '__main__':
    # Flask on a different HTTP port than 1883
    app.run(host="0.0.0.0", port=5000, debug=False)
