import pytest
import json
from api import on_message, get_db_connection, get_last_message, set_last_message

class DummyMsg:
    def __init__(self, payload):
        self.payload = payload.encode()

@pytest.fixture(autouse=True)
def clean_database():
    """Clean the database before each test"""
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("TRUNCATE TABLE sensor_data RESTART IDENTITY;")
    conn.commit()
    cur.close()
    conn.close()
    # Clear the last MQTT message stored in the Flask app context
    try:
        set_last_message({})
    except Exception:
        # If set_last_message is not available for any reason, ignore
        pass

def test_on_message_valid_data():
    """Test processing of a message with valid data"""
    payload = json.dumps({
        "device_id": 1,
        "temperature": 25,
        "humidity": 50,
        "light": 200,
        "gas": 0.5
    })
    msg = DummyMsg(payload)
    
    on_message(None, None, msg)

    last = get_last_message()
    assert last.get('temperature') == 25
    assert last.get('humidity') == 50
    assert last.get('light') == 200
    assert last.get('gas') == 0.5
    
    # Vérifier l'insertion en base
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM sensor_data WHERE device_id=1;")
    row = cur.fetchone()
    cur.close()
    conn.close()
    
    assert row is not None
    assert row[0] == 1     # device_id
    assert row[1] == 25    # temperature
    assert row[2] == 50    # humidity
    assert row[3] == 200   # light
    assert row[4] == 0.5   # gas

def test_on_message_invalid_data():
    """Test le traitement d'un message avec des données invalides"""
    payload = json.dumps({
        "device_id": 1,
        "temperature": "nan",
        "humidity": 50,
        "light": 200,
        "gas": 0.5
    })
    msg = DummyMsg(payload)
    
    on_message(None, None, msg)

    last = get_last_message()
    assert 'temperature' not in last
    
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM sensor_data WHERE device_id=1;")
    rows = cur.fetchall()
    cur.close()
    conn.close()
    
    assert len(rows) == 0

def test_on_message_missing_fields():
    """Test le traitement d'un message avec des champs manquants"""
    payload = json.dumps({
        "device_id": 1,
        "temperature": 25,
        # humidity manquant
        "light": 200,
        "gas": 0.5
    })
    msg = DummyMsg(payload)
    
    on_message(None, None, msg)

    last = get_last_message()
    assert 'humidity' not in last
    
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM sensor_data WHERE device_id=1;")
    rows = cur.fetchall()
    cur.close()
    conn.close()
    
    assert len(rows) == 0

def test_on_message_non_json_payload():
    """Test le traitement d'un message non-JSON"""
    payload = "Ceci n'est pas du JSON"
    msg = DummyMsg(payload)
    
    on_message(None, None, msg)

    last = get_last_message()
    assert 'temperature' not in last
    
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM sensor_data;")
    rows = cur.fetchall()
    cur.close()
    conn.close()
    
    assert len(rows) == 0

def test_on_message_string_numbers():
    """Test le traitement de nombres sous forme de chaînes"""
    payload = json.dumps({
        "device_id": 1,
        "temperature": "25",
        "humidity": "50",
        "light": "200",
        "gas": "0.5"
    })
    msg = DummyMsg(payload)
    
    on_message(None, None, msg)
    
    last = get_last_message()
    assert last.get('temperature') == 25
    assert last.get('humidity') == 50
    assert last.get('light') == 200
    assert last.get('gas') == 0.5
    

def test_on_message_zero_gas():
    """Test le traitement d'un message avec gas = 0"""
    payload = json.dumps({
        "device_id": 1,
        "temperature": 25,
        "humidity": 50,
        "light": 200,
        "gas": 0
    })
    msg = DummyMsg(payload)
    
    on_message(None, None, msg)

    last = get_last_message()
    assert last.get('temperature') == 25
    assert last.get('humidity') == 50
    assert last.get('light') == 200
    assert last.get('gas') == 1  # gas corrected to 1
    
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM sensor_data WHERE device_id=1;")
    row = cur.fetchone()
    cur.close()
    conn.close()
    
    assert row is not None
    assert row[0] == 1     # device_id
    assert row[1] == 25    # temperature
    assert row[2] == 50    # humidity
    assert row[3] == 200   # light
    assert row[4] == 1     # gas corrigé à 1

def test_on_message_all_nan():
    """Test le traitement d'un message avec toutes les valeurs à NaN"""
    payload = json.dumps({
        "device_id": 1,
        "temperature": "nan",
        "humidity": "nan",
        "light": "nan",
        "gas": "nan"
    })
    msg = DummyMsg(payload)
    
    on_message(None, None, msg)

    last = get_last_message()
    assert 'temperature' not in last
    
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM sensor_data WHERE device_id=1;")
    rows = cur.fetchall()
    cur.close()
    conn.close()
    
    assert len(rows) == 0

def test_on_message_partial_nan():
    """Test le traitement d'un message avec certaines valeurs à NaN"""
    payload = json.dumps({
        "device_id": 1,
        "temperature": 25,
        "humidity": "nan",
        "light": 200,
        "gas": 0.5
    })
    msg = DummyMsg(payload)
    
    on_message(None, None, msg)

    last = get_last_message()
    assert 'humidity' not in last
    
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM sensor_data WHERE device_id=1;")
    rows = cur.fetchall()
    cur.close()
    conn.close()
    
    assert len(rows) == 0

def test_on_message_extra_fields():
    """Test le traitement d'un message avec des champs supplémentaires"""
    payload = json.dumps({
        "device_id": 1,
        "temperature": 25,
        "humidity": 50,
        "light": 200,
        "gas": 0.5,
        "extra_field": "extra_value"
    })
    msg = DummyMsg(payload)
    
    on_message(None, None, msg)

    last = get_last_message()
    assert last.get('temperature') == 25
    assert last.get('humidity') == 50
    assert last.get('light') == 200
    assert last.get('gas') == 0.5
    
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM sensor_data WHERE device_id=1;")
    row = cur.fetchone()
    cur.close()
    conn.close()
    
    assert row is not None
    assert row[0] == 1     # device_id
    assert row[1] == 25    # temperature
    assert row[2] == 50    # humidity
    assert row[3] == 200   # light
    assert row[4] == 0.5   # gas

def test_on_message_non_numeric_values():
    """Test le traitement d'un message avec des valeurs non numériques"""
    payload = json.dumps({
        "device_id": 1,
        "temperature": "twenty five",
        "humidity": 50,
        "light": 200,
        "gas": 0.5
    })
    msg = DummyMsg(payload)
    
    on_message(None, None, msg)

    last = get_last_message()
    assert 'temperature' not in last
    
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM sensor_data WHERE device_id=1;")
    rows = cur.fetchall()
    cur.close()
    conn.close()
    
    assert len(rows) == 0

def test_on_message_empty_payload():
    """Test le traitement d'un message avec une charge utile vide"""
    payload = ""
    msg = DummyMsg(payload)
    
    on_message(None, None, msg)

    last = get_last_message()
    assert 'temperature' not in last
    
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM sensor_data;")
    rows = cur.fetchall()
    cur.close()
    conn.close()
    
    assert len(rows) == 0

def test_on_message_null_values():
    """Test le traitement d'un message avec des valeurs nulles"""
    payload = json.dumps({
        "device_id": 1,
        "temperature": None,
        "humidity": 50,
        "light": 200,
        "gas": 0.5
    })
    msg = DummyMsg(payload)
    
    on_message(None, None, msg)
    
    last = get_last_message()
    assert 'temperature' not in last
    
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM sensor_data WHERE device_id=1;")
    rows = cur.fetchall()
    cur.close()
    conn.close()
    
    assert len(rows) == 0

def test_on_message_large_numbers():
    """Test le traitement d'un message avec de grandes valeurs numériques"""
    payload = json.dumps({
        "device_id": 1,
        "temperature": 1e6,
        "humidity": 1e6,
        "light": 1e6,
        "gas": 1e6
    })
    msg = DummyMsg(payload)
    
    on_message(None, None, msg)

    last = get_last_message()
    assert last.get('temperature') == 1e6
    assert last.get('humidity') == 1e6
    assert last.get('light') == 1e6
    assert last.get('gas') == 1e6
    
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM sensor_data WHERE device_id=1;")
    row = cur.fetchone()
    cur.close()
    conn.close()
    
    assert row is not None
    assert row[0] == 1         # device_id
    assert row[1] == 1e6       # temperature
    assert row[2] == 1e6       # humidity
    assert row[3] == 1e6       # light
    assert row[4] == 1e6       # gas

def test_on_message_negative_numbers():
    """Test le traitement d'un message avec des valeurs négatives"""
    payload = json.dumps({
        "device_id": 1,
        "temperature": -25,
        "humidity": -50,
        "light": -200,
        "gas": -0.5
    })
    msg = DummyMsg(payload)
    
    on_message(None, None, msg)

    last = get_last_message()
    assert last.get('temperature') == -25
    assert last.get('humidity') == -50
    assert last.get('light') == -200
    assert last.get('gas') == -0.5
    
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM sensor_data WHERE device_id=1;")
    row = cur.fetchone()
    cur.close()
    conn.close()
    
    assert row is not None
    assert row[0] == 1      # device_id
    assert row[1] == -25    # temperature
    assert row[2] == -50    # humidity
    assert row[3] == -200   # light
    assert row[4] == -0.5   # gas
