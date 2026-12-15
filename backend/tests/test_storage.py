import os
from fastapi.testclient import TestClient
import pytest
from app.baseline import review
from app.storage import Store
from app.main import app


@pytest.fixture(params=["sqlite","postgres"])
def store(request,tmp_path):
    if request.param=="postgres":
        dsn=os.environ.get("TEST_POSTGRES_DSN")
        if not dsn:
            pytest.skip("PostgreSQL CI service not configured locally")
        s=Store(dsn=dsn)
    else:
        s=Store(path=str(tmp_path/"cases.sqlite"))
    s.initialize()
    return s


def test_storage_contract(store):
    result=store.create("url",review(url="https://example.test/private"))
    assert result["status"]=="open" and result["version"]==1
    assert store.get(result["id"])==result
    assert result in store.list(100)
    assert "private" not in str(result) and "example.test" not in str(result)
    assert store.get("' OR 1=1 --") is None


def test_case_api_scope_and_storage(tmp_path,monkeypatch):
    monkeypatch.setenv("PHISHGUARD_SQLITE_PATH",str(tmp_path/"api.sqlite"))
    reader=TestClient(app,headers={"Authorization":"Bearer "+"r"*32})
    analyst=TestClient(app,headers={"Authorization":"Bearer "+"a"*32})
    data={"kind":"url","value":"https://example.test/path?secret=demo"}
    assert reader.post("/api/v1/cases",json=data).status_code==403
    response=analyst.post("/api/v1/cases",json=data)
    assert response.status_code==201
    assert "secret" not in response.text
    key=response.json()["id"]
    assert reader.get("/api/v1/cases/"+key).json()==response.json()
    assert len(reader.get("/api/v1/cases").json()["cases"])==1
    assert reader.get("/api/v1/cases?limit=1000").status_code==422


def test_decision_transaction_and_stale_version(store):
    from app.storage import CaseConflict
    case=store.create("url",review(url="https://example.test"))
    key=case["id"]
    assert store.history(key)==[]
    with pytest.raises(ValueError):
        store.decide(key,1,"dismissed","confirmed")
    updated=store.decide(key,1,"reviewed","confirmed")
    assert updated["status"]=="reviewed" and updated["version"]==2
    assert store.history(key)[0]["reason"]=="confirmed"
    with pytest.raises(CaseConflict):
        store.decide(key,1,"dismissed","false_positive")
    assert len(store.history(key))==1


def test_decision_api(tmp_path,monkeypatch):
    monkeypatch.setenv("PHISHGUARD_SQLITE_PATH",str(tmp_path/"decision.sqlite"))
    reader=TestClient(app,headers={"Authorization":"Bearer "+"r"*32})
    analyst=TestClient(app,headers={"Authorization":"Bearer "+"a"*32})
    key=analyst.post("/api/v1/cases",json={"kind":"url","value":"https://example.test"}).json()["id"]
    route=f"/api/v1/cases/{key}/decision"
    payload={"version":1,"action":"dismissed","reason":"false_positive"}
    assert reader.post(route,json=payload).status_code==403
    assert analyst.post(route,json=payload).status_code==200
    assert analyst.post(route,json=payload).status_code==409
    assert len(reader.get(f"/api/v1/cases/{key}/history").json()["events"])==1


def test_alert_durable_and_idempotent(store):
    low=store.create("url",review(url="https://example.test"))
    high=store.create("url",review(url="http://127.0.0.1:8080/path"))
    keyed={a["case_id"]:a for a in store.alerts(100)}
    assert low["id"] not in keyed and keyed[high["id"]]["acknowledged_at"] is None
    first=store.acknowledge(high["id"])
    assert first["acknowledged_at"]
    assert store.acknowledge(high["id"])==first
    assert sum(a["case_id"]==high["id"] for a in store.alerts(100))==1


def test_alert_scopes(tmp_path,monkeypatch):
    monkeypatch.setenv("PHISHGUARD_SQLITE_PATH",str(tmp_path/"alerts.sqlite"))
    reader=TestClient(app,headers={"Authorization":"Bearer "+"r"*32})
    analyst=TestClient(app,headers={"Authorization":"Bearer "+"a"*32})
    key=analyst.post("/api/v1/cases",json={"kind":"url","value":"http://127.0.0.1:8080"}).json()["id"]
    assert reader.get("/api/v1/alerts").json()["alerts"][0]["case_id"]==key
    assert reader.post(f"/api/v1/alerts/{key}/acknowledge").status_code==403
    assert analyst.post(f"/api/v1/alerts/{key}/acknowledge").status_code==200


def test_full_aggregate(store):
    before=store.report()
    store.create("url",review(url="https://example.test"))
    high=store.create("url",review(url="http://127.0.0.1:8080"))
    store.decide(high["id"],1,"reviewed","confirmed")
    after=store.report()
    assert after["total_cases"]==before["total_cases"]+2
    assert after["by_priority_and_status"]["high"]["reviewed"]==before["by_priority_and_status"]["high"]["reviewed"]+1
    assert after["total_alerts"]==before["total_alerts"]+1


def test_csv_aggregate_export(tmp_path,monkeypatch):
    import csv,io
    monkeypatch.setenv("PHISHGUARD_SQLITE_PATH",str(tmp_path/"report.sqlite"))
    reader=TestClient(app,headers={"Authorization":"Bearer "+"r"*32})
    analyst=TestClient(app,headers={"Authorization":"Bearer "+"a"*32})
    analyst.post("/api/v1/cases",json={"kind":"url","value":"https://example.test/private"})
    response=reader.get("/api/v1/report.csv")
    assert response.status_code==200 and "attachment" in response.headers["content-disposition"]
    rows=list(csv.reader(io.StringIO(response.text)))
    assert ["all","total_cases","1"] in rows
    assert "private" not in response.text and "example.test" not in response.text


def test_readiness(tmp_path,monkeypatch):
    monkeypatch.delenv("PHISHGUARD_DATABASE_URL",raising=False)
    monkeypatch.delenv("PHISHGUARD_SQLITE_PATH",raising=False)
    client=TestClient(app)
    assert client.get("/health").status_code==200
    assert client.get("/ready").status_code==503
    monkeypatch.setenv("PHISHGUARD_SQLITE_PATH",str(tmp_path/"ready.sqlite"))
    assert client.get("/ready").json()=={"status":"ready"}
