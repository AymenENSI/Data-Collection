import pytest
from api import app, set_last_message

@pytest.fixture
def client():
    """Créer un client de test Flask"""
    app.config['TESTING'] = True
    with app.test_client() as client:
        yield client


def test_index_route(client):
    """✅ Teste la route GET /"""
    response = client.get('/')
    assert response.status_code == 200
    data = response.get_json()
    assert "message" in data
    assert data["message"] == "MQTT Flask API running"


def test_last_route_no_data(client):
    """✅ Teste la route /last sans message MQTT"""
    # Réinitialiser le message
    set_last_message({})
    response = client.get('/last')
    assert response.status_code == 200
    data = response.get_json()
    assert "message" in data
    assert data["message"] == "No MQTT data received yet"


def test_last_route_with_data(client):
    """✅ Teste la route /last avec un message MQTT stocké"""
    mock_message = {
        "device_id": 1,
        "temperature": 25.5,
        "humidity": 60,
        "light": 1200,
        "gas": 0.04
    }
    set_last_message(mock_message)

    response = client.get('/last')
    assert response.status_code == 200
    data = response.get_json()

    # Vérifie que les données retournées correspondent à celles simulées
    assert data["device_id"] == 1
    assert data["temperature"] == 25.5
    assert data["humidity"] == 60
    assert data["light"] == 1200
    assert data["gas"] == 0.04
