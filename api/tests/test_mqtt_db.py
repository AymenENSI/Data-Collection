import pytest
import paho.mqtt.client as mqtt
import time
import psycopg2
import os
import json

MQTT_BROKER = os.getenv("MQTT_BROKER", "mqtt")  # Service name from docker-compose
MQTT_PORT = 1883
MQTT_TOPIC = "esp32/data"

DB_HOST = os.getenv("DB_HOST", "db")
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASSWORD = os.getenv("DB_PASSWORD", "postgres")
DB_NAME = os.getenv("DB_NAME", "data_collection")

@pytest.fixture(autouse=True)
def clean_database():
    # Clean the database before each test
    conn = psycopg2.connect(
        dbname=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD,
        host=DB_HOST
    )
    cur = conn.cursor()
    cur.execute("TRUNCATE TABLE sensor_data RESTART IDENTITY;")
    conn.commit()
    cur.close()
    conn.close()

def publish_test_message():
    client = mqtt.Client()
    client.connect(MQTT_BROKER, MQTT_PORT, 60)
    payload = json.dumps({
        "device_id": 1,
        "temperature": 25,
        "humidity": 50,
        "light": 200,
        "gas": 0.5
    })
    client.publish(MQTT_TOPIC, payload)
    client.disconnect()

def test_mqtt_inserts_into_db():
    publish_test_message()
    # Wait for the message to be processed and inserted
    time.sleep(2)

    conn = psycopg2.connect(
        dbname=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD,
        host=DB_HOST
    )
    cur = conn.cursor()
    cur.execute("SELECT * FROM sensor_data WHERE device_id=1 ORDER BY date DESC, hour DESC LIMIT 1;")
    row = cur.fetchone()
    cur.close()
    conn.close()

    assert row is not None
    assert row[1] == 1    # device_id
    assert row[2] == 25   # temperature
    assert row[3] == 50   # humidity
    assert row[4] == 200  # light
    assert row[5] == 0.5  # gas
