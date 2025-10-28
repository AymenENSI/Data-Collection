import pytest
from unittest.mock import patch
from api import app


@pytest.fixture
def client():
    """Client Flask pour les tests HTTP"""
    app.testing = True
    with app.test_client() as client:
        yield client



# Test route racine "/"

def test_index_route(client):
    res = client.get('/')
    assert res.status_code == 200
    data = res.get_json()
    assert "MQTT Flask API running" in data["message"]


#  Test route "/last" sans donnée

def test_last_no_data(client):
    with patch('api.mqtt_data', None):
        res = client.get('/last')
        data = res.get_json()
        assert res.status_code == 200
        assert "No MQTT data" in data["message"]


# Test route "/last" avec donnée simulée

def test_last_with_data(client):
    fake_data = {
        "device_id": 99,
        "temperature": 25.6,
        "humidity": 60.5,
        "light": 400,
        "gas": 0.05
    }

    with patch('api.mqtt_data', fake_data):
        res = client.get('/last')
        data = res.get_json()
        assert res.status_code == 200
        assert data["device_id"] == 99
        assert data["temperature"] == 25.6



# Test route non existante

def test_not_found_route(client):
    res = client.get('/unknown')
    assert res.status_code == 404


#Test format JSON correct
def test_content_type_is_json(client):
    res = client.get('/')
    assert res.content_type == 'application/json'


# Test multiples requêtes /last (cache MQTT)
def test_last_multiple_requests(client):
    fake_data = {"device_id": 10, "temperature": 30}
    with patch('api.mqtt_data', fake_data):
        res1 = client.get('/last')
        res2 = client.get('/last')
        assert res1.status_code == 200
        assert res2.status_code == 200
        assert res1.get_json() == res2.get_json()
