def test_health(client):
    response = client.get("/")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"


def test_healthz(client):
    response = client.get("/healthz")
    assert response.status_code == 200
