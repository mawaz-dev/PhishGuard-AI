import sqlite3
import pytest
from app.baseline import review
from app.storage import Store
from app.recovery import copy_database


def test_backup_restore_case_alert_and_history(tmp_path):
    source=tmp_path/"source.sqlite";backup=tmp_path/"backup.sqlite";restored=tmp_path/"restored.sqlite"
    original=Store(path=str(source));original.initialize()
    case=original.create("url",review(url="http://127.0.0.1:8080"))
    original.decide(case["id"],1,"reviewed","confirmed")
    original.acknowledge(case["id"])
    copy_database(source,backup)
    copy_database(backup,restored)
    recovered=Store(path=str(restored))
    assert recovered.report()==original.report()
    assert recovered.get(case["id"])==original.get(case["id"])
    assert recovered.history(case["id"])==original.history(case["id"])
    assert recovered.alerts()==original.alerts()
    with pytest.raises(FileExistsError):
        copy_database(source,restored)


def test_invalid_source_rejected(tmp_path):
    blank=tmp_path/"blank.sqlite"
    with sqlite3.connect(blank) as connection:
        connection.execute("CREATE TABLE unrelated(x)")
    dest=tmp_path/"copy.sqlite"
    with pytest.raises(ValueError):
        copy_database(blank,dest)
    assert not dest.exists()
