from fastapi.testclient import TestClient
from app.main import app


def test_dashboard_serves_local_assets_with_csp():
    client=TestClient(app)
    page=client.get("/")
    assert page.status_code==200 and "Analyst review desk" in page.text
    assert "frame-ancestors 'none'" in page.headers["content-security-policy"]
    js=client.get("/assets/dashboard.js")
    assert js.status_code==200 and "textContent" in js.text
    assert all(value not in js.text for value in ("innerHTML","localStorage","sessionStorage"))
    assert client.get("/assets/dashboard.css").status_code==200
