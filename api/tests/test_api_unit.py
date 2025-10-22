import json
from unittest.mock import patch, MagicMock
from api import get_db_connection, on_message, on_connect, start_mqtt



# Test unitaire : Connexion PostgreSQL réussie

@patch('psycopg2.connect')
def test_get_db_connection_success(mock_connect):
    mock_conn = MagicMock()
    mock_connect.return_value = mock_conn
    conn = get_db_connection()
    assert conn == mock_conn
    mock_connect.assert_called_once()


# Test unitaire : Connexion PostgreSQL échouée
@patch('psycopg2.connect', side_effect=Exception("DB error"))
def test_get_db_connection_fail(mock_connect):
    try:
        get_db_connection()
    except Exception as e:
        assert str(e) == "DB error"


# Test unitaire : message MQTT valide (insertion DB)
@patch('api.get_db_connection')
def test_on_message_valid_data(mock_db_conn):
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_db_conn.return_value = mock_conn
    mock_conn.cursor.return_value = mock_cursor

    class Msg:
        payload = json.dumps({
            "device_id": 1,
            "temperature": 23.5,
            "humidity": 48.1,
            "light": 200,
            "gas": 0.04
        }).encode()

    on_message(None, None, Msg())

    mock_cursor.execute.assert_called_once()
    mock_conn.commit.assert_called_once()
    mock_conn.close.assert_called_once()


# Test unitaire : message MQTT invalide (nan)
@patch('api.get_db_connection')
def test_on_message_invalid_data(mock_db_conn):
    class Msg:
        payload = b'{"device_id":1,"temperature":null,"humidity":null,"light":null,"gas":null}'
    
    result = on_message(None, None, Msg())
    
    # Comme la fonction insère None, la connexion DB est appelée
    mock_db_conn.assert_called_once()
    assert result is None



# Test unitaire : erreur lors de l'insertion DB

@patch('api.get_db_connection')
def test_on_message_db_error(mock_db_conn):
    mock_conn = MagicMock()
    mock_conn.cursor.side_effect = Exception("SQL insert failed")
    mock_db_conn.return_value = mock_conn

    class Msg:
        payload = json.dumps({
            "device_id": 2,
            "temperature": 21.0,
            "humidity": 50.2,
            "light": 300,
            "gas": 0.01
        }).encode()

    # Ne doit pas lever d’erreur non gérée
    on_message(None, None, Msg())



# Test unitaire : fonction on_connect

def test_on_connect_success():
    client = MagicMock()
    on_connect(client, None, None, 0)
    client.subscribe.assert_called_once()


def test_on_connect_fail():
    client = MagicMock()
    on_connect(client, None, None, 1)
    client.subscribe.assert_not_called()


# Test unitaire : démarrage du client MQTT

@patch('api.mqtt_client.connect')
@patch('api.mqtt_client.loop_forever')
def test_start_mqtt_success(mock_loop, mock_connect):
    start_mqtt()
    mock_connect.assert_called_once()
    mock_loop.assert_called_once()


@patch('api.mqtt_client.connect', side_effect=Exception("Connection refused"))
def test_start_mqtt_fail(mock_connect):
    start_mqtt()
    mock_connect.assert_called_once()
