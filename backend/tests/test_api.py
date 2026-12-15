import asyncio
import socket
from fastapi.testclient import TestClient
from app.main import app, BoundedRequests, MAX_BODY

client=TestClient(app,headers={"Authorization":"Bearer "+"r"*32})


def test_api_health():
    assert client.get("/health").json()=={"status":"ok","version":"1.0.0"}


def test_offline_response_and_no_network(monkeypatch):
    def forbidden(*args,**kwargs):
        raise AssertionError("network access attempted")
    monkeypatch.setattr(socket,"getaddrinfo",forbidden)
    monkeypatch.setattr(socket.socket,"connect",forbidden)
    r=client.post("/api/v1/inspect/url",json={"url":"https://example.test/?token=private"})
    assert r.status_code==200 and "private" not in r.text and "example.test" not in r.text
    assert r.headers["cache-control"]=="no-store"
    assert r.json()["features"]["query_present"]
    r=client.post("/api/v1/inspect/message",json={"message":"Subject: demo\n\nhttps://example.test"})
    assert r.status_code==200 and r.json()["link_count"]==1


def test_invalid_payload_never_echoed():
    r=client.post("/api/v1/inspect/url",json={"url":"file:///private-secret"})
    assert r.status_code==422 and "private-secret" not in r.text
    r=client.post("/api/v1/inspect/message",json={"message":{"secret":"private-secret"}})
    assert r.status_code==422 and "private-secret" not in r.text


def test_body_limit():
    assert client.post("/api/v1/inspect/message",content=b"x"*(MAX_BODY+1)).status_code==413


def test_chunked_limit():
    async def exercise():
        chunks=iter([{"type":"http.request","body":b"x"*MAX_BODY,"more_body":True},
                     {"type":"http.request","body":b"y","more_body":False}])
        result=[]
        async def receive():return next(chunks)
        async def send(m):result.append(m)
        async def downstream(*args):raise AssertionError("oversized body reached app")
        await BoundedRequests(downstream)({"type":"http","path":"/api/v1/inspect/message","headers":[]},receive,send)
        assert result[0]["status"]==413
    asyncio.run(exercise())
