"""
Smoke tests for all API endpoints.
Run with: pytest tests/ -v
"""

import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.database import Base, engine


@pytest.fixture(scope="module", autouse=True)
def setup_db():
    """Create tables before tests, drop after."""
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="module")
def client():
    """Test client for the FastAPI app."""
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="module")
def auth_headers(client):
    """Register a user and return auth headers."""
    # Register
    client.post(
        "/api/auth/register",
        json={
            "username": "testuser",
            "email": "test@example.com",
            "password": "testpass123",
            "language_preference": "ASL",
        },
    )
    # Login
    resp = client.post(
        "/api/auth/login",
        json={"username": "testuser", "password": "testpass123"},
    )
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


class TestSystemEndpoints:
    """Test root and health endpoints."""

    def test_root(self, client):
        resp = client.get("/")
        assert resp.status_code == 200
        data = resp.json()
        assert "service" in data
        assert "endpoints" in data

    def test_health(self, client):
        resp = client.get("/health")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "healthy"
        assert "version" in data
        assert "models_loaded" in data


class TestAuthEndpoints:
    """Test authentication endpoints."""

    def test_register(self, client):
        resp = client.post(
            "/api/auth/register",
            json={
                "username": "newuser",
                "email": "new@example.com",
                "password": "password123",
                "language_preference": "KSL",
            },
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["username"] == "newuser"
        assert data["language_preference"] == "KSL"

    def test_register_duplicate_username(self, client):
        resp = client.post(
            "/api/auth/register",
            json={
                "username": "testuser",
                "email": "another@example.com",
                "password": "password123",
            },
        )
        assert resp.status_code == 400

    def test_login(self, client):
        resp = client.post(
            "/api/auth/login",
            json={"username": "testuser", "password": "testpass123"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"
        assert "user" in data

    def test_login_wrong_password(self, client):
        resp = client.post(
            "/api/auth/login",
            json={"username": "testuser", "password": "wrongpass"},
        )
        assert resp.status_code == 401

    def test_get_profile(self, client, auth_headers):
        resp = client.get("/api/auth/me", headers=auth_headers)
        assert resp.status_code == 200
        assert resp.json()["username"] == "testuser"

    def test_get_profile_no_auth(self, client):
        resp = client.get("/api/auth/me")
        assert resp.status_code == 401


class TestLanguageEndpoints:
    """Test language preference endpoints."""

    def test_get_supported_languages(self, client):
        resp = client.get("/api/language/supported")
        assert resp.status_code == 200
        data = resp.json()
        assert "ASL" in data["supported_languages"]
        assert "KSL" in data["supported_languages"]

    def test_set_language(self, client, auth_headers):
        resp = client.post(
            "/api/language",
            json={"language": "KSL"},
            headers=auth_headers,
        )
        assert resp.status_code == 200
        assert resp.json()["language"] == "KSL"

    def test_get_language(self, client, auth_headers):
        resp = client.get("/api/language", headers=auth_headers)
        assert resp.status_code == 200
        assert resp.json()["language"] in ["ASL", "KSL"]

    def test_set_invalid_language(self, client, auth_headers):
        resp = client.post(
            "/api/language",
            json={"language": "BSL"},
            headers=auth_headers,
        )
        assert resp.status_code == 422  # pydantic validation


class TestTextToSignEndpoints:
    """Test text-to-sign conversion."""

    def test_convert_text(self, client):
        resp = client.post(
            "/api/text-to-sign",
            json={
                "text": "Hello, how are you?",
                "language": "ASL",
                "speed": 1.0,
            },
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["original_text"] == "Hello, how are you?"
        assert data["language"] == "ASL"
        assert len(data["signs"]) > 0
        assert data["total_duration_ms"] > 0
        assert data["processing_time_ms"] >= 0

    def test_convert_ksl(self, client):
        resp = client.post(
            "/api/text-to-sign",
            json={"text": "Thank you", "language": "KSL"},
        )
        assert resp.status_code == 200
        assert resp.json()["language"] == "KSL"

    def test_convert_empty_text(self, client):
        resp = client.post(
            "/api/text-to-sign",
            json={"text": "", "language": "ASL"},
        )
        assert resp.status_code == 422  # pydantic min_length=1

    def test_supported_words(self, client):
        resp = client.get("/api/text-to-sign/supported-words")
        assert resp.status_code == 200
        data = resp.json()
        assert "ASL" in data["languages"]
        assert "KSL" in data["languages"]
        assert data["languages"]["ASL"]["word_count"] > 0


class TestTextToSpeechEndpoints:
    """Test text-to-speech conversion."""

    def test_convert_text(self, client):
        resp = client.post(
            "/api/text-to-speech",
            json={"text": "Hello world", "language": "en"},
        )
        # May fail if no TTS engine available in test env
        assert resp.status_code in [200, 503]
        if resp.status_code == 200:
            data = resp.json()
            assert "audio_url" in data
            assert data["text"] == "Hello world"

    def test_list_engines(self, client):
        resp = client.get("/api/text-to-speech/engines")
        assert resp.status_code == 200
        assert "available_engines" in resp.json()


class TestSpeechToTextEndpoints:
    """Test speech-to-text endpoint."""

    def test_list_engines(self, client):
        resp = client.get("/api/speech-to-text/engines")
        assert resp.status_code == 200
        assert "available_engines" in resp.json()


class TestLiveCollaboration:
    """Test live collaboration REST endpoints."""

    def test_create_room(self, client):
        resp = client.post(
            "/api/live/rooms",
            json={"name": "Test Room", "max_participants": 10},
        )
        assert resp.status_code == 201
        data = resp.json()
        assert "room_code" in data
        assert data["name"] == "Test Room"

    def test_list_rooms(self, client):
        resp = client.get("/api/live/rooms")
        assert resp.status_code == 200
        assert "rooms" in resp.json()

    def test_get_room(self, client):
        # Create a room first
        create_resp = client.post(
            "/api/live/rooms",
            json={"name": "Detail Room"},
        )
        code = create_resp.json()["room_code"]

        resp = client.get(f"/api/live/rooms/{code}")
        assert resp.status_code == 200
        assert resp.json()["room_code"] == code

    def test_get_nonexistent_room(self, client):
        resp = client.get("/api/live/rooms/NONEXIST")
        assert resp.status_code == 404

    def test_stats(self, client):
        resp = client.get("/api/live/stats")
        assert resp.status_code == 200
        data = resp.json()
        assert "active_rooms" in data
        assert "total_participants" in data


class TestHistoryEndpoints:
    """Test translation history endpoints."""

    def test_get_history(self, client, auth_headers):
        resp = client.get("/api/history", headers=auth_headers)
        assert resp.status_code == 200
        assert isinstance(resp.json(), list)

    def test_get_stats(self, client, auth_headers):
        resp = client.get("/api/history/stats", headers=auth_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert "total_translations" in data

    def test_history_no_auth(self, client):
        resp = client.get("/api/history")
        assert resp.status_code == 401
