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
