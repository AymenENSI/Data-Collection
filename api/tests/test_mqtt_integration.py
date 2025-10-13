import pytest
import paho.mqtt.client as mqtt
import time
import psycopg2
import os
import json

# MQTT Configuration
MQTT_BROKER = os.getenv("MQTT_BROKER", "mqtt")
MQTT_PORT = 1883
MQTT_TOPIC = "esp32/data"

# Database Configuration
DB_HOST = os.getenv("DB_HOST", "db")
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASSWORD = os.getenv("DB_PASSWORD", "postgres")
DB_NAME = os.getenv("DB_NAME", "data_collection")

@pytest.fixture(autouse=True)
def clean_database():
    """Clean the database before each test"""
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

def test_mqtt_message_insertion():
    """Test data insertion via MQTT"""
    # Publish test message
    client = mqtt.Client()
    client.connect(MQTT_BROKER, MQTT_PORT, 60)
    
    test_data = {
        "device_id": 1,
        "temperature": 25,
        "humidity": 50,
        "light": 200,
        "gas": 0.5
    }
    
    client.publish(MQTT_TOPIC, json.dumps(test_data))
    client.disconnect()

    # Wait for message processing
    time.sleep(2)

    # Check database insertion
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

    # Verify data
    assert row is not None, "No data was inserted"
    assert row[0] == 1     # device_id
    assert row[1] == 25    # temperature
    assert row[2] == 50    # humidity
    assert row[3] == 200   # light
    assert row[4] == 0.5   # gas

def test_mqtt_multiple_messages():
    """Test multiple MQTT messages insertion"""
    client = mqtt.Client()
    client.connect(MQTT_BROKER, MQTT_PORT, 60)
    
    # Send 3 different messages
    messages = [
        {
            "device_id": 1,
            "temperature": 25,
            "humidity": 50,
            "light": 200,
            "gas": 0.5
        },
        {
            "device_id": 2,
            "temperature": 26,
            "humidity": 51,
            "light": 201,
            "gas": 0.6
        },
        {
            "device_id": 3,
            "temperature": 27,
            "humidity": 52,
            "light": 202,
            "gas": 0.7
        }
    ]
    
    for msg in messages:
        client.publish(MQTT_TOPIC, json.dumps(msg))
        time.sleep(0.5)  # Small delay between messages
    
    client.disconnect()
    
    # Wait for messages processing
    time.sleep(2)
    
    # Check insertions
    conn = psycopg2.connect(
        dbname=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD,
        host=DB_HOST
    )
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM sensor_data;")
    count = cur.fetchone()[0]
    
    # Verify each message
    for i, msg in enumerate(messages, 1):
        cur.execute(f"SELECT * FROM sensor_data WHERE device_id={i} ORDER BY date DESC, hour DESC LIMIT 1;")
        row = cur.fetchone()
        assert row is not None, f"Message {i} not inserted"
        assert row[0] == i                   # device_id
        assert row[1] == msg["temperature"]  # temperature
        assert row[2] == msg["humidity"]     # humidity
        assert row[3] == msg["light"]        # light
        assert row[4] == msg["gas"]          # gas
    
    cur.close()
    conn.close()
    
    assert count == 3, "The three messages were not inserted"