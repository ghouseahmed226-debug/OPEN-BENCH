"""Security and authentication unit/integration tests."""
from fastapi.testclient import TestClient
from apps.api.app.main import app
from apps.api.app.security import create_access_token, decode_access_token, hash_password, verify_password


def test_password_hashing_and_verification():
    hashed = hash_password("StrongPass!2026")
    assert hashed.startswith("pbkdf2_sha256$")
    assert verify_password("StrongPass!2026", hashed) is True
    assert verify_password("wrong-password", hashed) is False


def test_token_signing_and_tamper_rejection():
    token = create_access_token("researcher1", "researcher", ttl_seconds=60)
    claims = decode_access_token(token)
    assert claims is not None
    assert claims["sub"] == "researcher1"

    tampered = token[:-2] + ("AA" if not token.endswith("AA") else "BB")
    assert decode_access_token(tampered) is None


def test_auth_me_requires_bearer_token():
    with TestClient(app) as client:
        res = client.get("/api/v1/auth/me")
        assert res.status_code == 401
        bad = client.get("/api/v1/auth/me", headers={"Authorization": "Bearer invalid.token.here"})
        assert bad.status_code == 401
