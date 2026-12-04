def test_fastapi_responds_and_uses_test_database(client):
    home_response = client.get("/")

    assert home_response.status_code == 200
    assert home_response.json()["application"] == "Tacon Six"

    health_response = client.get("/api/health")

    assert health_response.status_code == 200
    assert health_response.json() == {
        "status": "online",
        "api": "operational",
        "database": "connected",
    }
