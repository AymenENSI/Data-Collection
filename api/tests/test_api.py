from api import app as flask_app

def test_index():
    client = flask_app.test_client()
    rv = client.get('/')
    assert rv.status_code == 200
    assert "message" in rv.get_json()
