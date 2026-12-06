"""
Tests for health endpoints
"""
import pytest
from fastapi.testclient import TestClient

from src.main import app


@pytest.fixture
def client():
    """Create test client"""
    return TestClient(app)


def test_root_endpoint(client):
    """Test root endpoint"""
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["app"] == "AutomationWhatsapp"
    assert "version" in data
    assert data["status"] == "ok"


def test_health_check(client):
    """Test health check endpoint"""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["app"] == "AutomationWhatsapp"


def test_liveness_check(client):
    """Test liveness check endpoint"""
    response = client.get("/live")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "alive"


def test_docs_endpoint(client):
    """Test OpenAPI docs endpoint"""
    response = client.get("/docs")
    assert response.status_code == 200
