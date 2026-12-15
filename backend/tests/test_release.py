import json
from fastapi.testclient import TestClient
from app.main import app
from app.learning import train


def test_research_inference_roundtrip(tmp_path,monkeypatch):
    client=TestClient(app,headers={"Authorization":"Bearer "+"r"*32})
    route="/api/v1/ml/url"
    payload={"url":"https://example.test/private"}
    monkeypatch.delenv("PHISHGUARD_MODEL_PATH",raising=False)
    assert client.post(route,json=payload).status_code==503
    model,_=train()
    path=tmp_path/"model.json";path.write_text(json.dumps(model))
    monkeypatch.setenv("PHISHGUARD_MODEL_PATH",str(path))
    response=client.post(route,json=payload)
    assert response.status_code==200
    assert 0<=response.json()["synthetic_model_score"]<=1
    assert "private" not in response.text
    assert client.post("/api/v1/ml/message",json={"message":"Subject: Synthetic\n\nAccount today!"}).status_code==200
    assert TestClient(app).post(route,json=payload).status_code==401
    path.write_text("x"*70000)
    assert client.post(route,json=payload).status_code==503


def test_privacy_full_workflow(tmp_path,monkeypatch):
    monkeypatch.setenv("PHISHGUARD_SQLITE_PATH",str(tmp_path/"release.sqlite"))
    analyst=TestClient(app,headers={"Authorization":"Bearer "+"a"*32})
    token="synthetic-private-value"
    response=analyst.post("/api/v1/cases",json={"kind":"url","value":f"http://127.0.0.1:8080/?private={token}"})
    key=response.json()["id"]
    assert response.status_code==201
    assert analyst.post(f"/api/v1/cases/{key}/decision",json={"version":1,"action":"reviewed","reason":"confirmed"}).status_code==200
    assert analyst.post(f"/api/v1/alerts/{key}/acknowledge").status_code==200
    assert token.encode() not in (tmp_path/"release.sqlite").read_bytes()
    assert token not in analyst.get("/api/v1/report.csv").text
