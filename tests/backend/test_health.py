"""Health endpoint tests.

These tests validate the backend foundation without depending on document,
retrieval, or RAG features.
"""

from fastapi.testclient import TestClient

from app.main import app


def test_health_endpoint_returns_service_status() -> None:
    """The liveness endpoint should return the stable service contract."""

    client = TestClient(app)

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "healthy", "service": "doculens-api"}
