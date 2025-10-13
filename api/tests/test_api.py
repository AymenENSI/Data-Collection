import requests
import os

BASE_URL = f"http://{os.getenv('API_HOST', 'localhost')}:5000"

def test_index():
    r = requests.get(f"{BASE_URL}/")
    assert r.status_code == 200
    assert "MQTT Flask API" in r.text

def test_last_message_empty():
    r = requests.get(f"{BASE_URL}/last")
    assert r.status_code == 200
    data = r.json()
    assert "message" in data
