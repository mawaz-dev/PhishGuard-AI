from fastapi.testclient import TestClient
import pytest
from app.baseline import review, score
from app.main import app


def test_explanation_points_and_no_echo():
    result = review(url="http://127.0.0.1:8080/private?token=demo")
    assert result["priority"] == "high"
    assert result["score"] == sum(s["points"] for s in result["signals"]) == 45
    assert "token" not in str(result)
    assert review(url="https://example.test")["score"] == 0


def test_message_without_links_not_http():
    assert review(message="From: a@example.test\n\nNo links")["score"] == 0
    assert review(message="From: a@example.test\nReply-To: b@example.invalid\n\nText")["score"] == 25


def test_invalid_vector_and_route():
    with pytest.raises(ValueError):
        score([1])
    with TestClient(app,headers={"Authorization":"Bearer "+"r"*32}) as client:
        assert client.post("/api/v1/review/url",json={"url":"file:///tmp/private"}).status_code == 422
        result=client.post("/api/v1/review/url",json={"url":"https://example.test"})
        assert result.status_code == 200
        assert result.json()["priority"] == "low"
