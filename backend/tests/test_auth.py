from fastapi import FastAPI, Depends
from fastapi.testclient import TestClient
from app.main import app
from app.auth import analyst_only

def test_credentials_and_roles(monkeypatch):
    client=TestClient(app)
    assert client.get("/health").status_code==200
    assert client.get("/api/v1/session").status_code==401
    assert client.get("/api/v1/session",headers={"Authorization":"Bearer "+"r"*32}).json()=={"role":"reader"}
    assert client.get("/api/v1/session",headers={"Authorization":"Bearer "+"a"*32}).json()=={"role":"analyst"}
    invalid=client.get("/api/v1/session",headers={"Authorization":"Bearer secret-invalid"})
    assert invalid.status_code==401 and "secret-invalid" not in invalid.text
    monkeypatch.delenv("PHISHGUARD_ANALYST_TOKEN")
    assert client.get("/api/v1/session").status_code==503


def test_analyst_dependency():
    service=FastAPI()
    @service.get("/")
    def write(_=Depends(analyst_only)): return {"ok":True}
    client=TestClient(service)
    assert client.get("/",headers={"Authorization":"Bearer "+"r"*32}).status_code==403
    assert client.get("/",headers={"Authorization":"Bearer "+"a"*32}).status_code==200
