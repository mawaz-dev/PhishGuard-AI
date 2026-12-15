import pytest


@pytest.fixture(autouse=True)
def service_credentials(monkeypatch):
    monkeypatch.setenv("PHISHGUARD_READER_TOKEN","r"*32)
    monkeypatch.setenv("PHISHGUARD_ANALYST_TOKEN","a"*32)
