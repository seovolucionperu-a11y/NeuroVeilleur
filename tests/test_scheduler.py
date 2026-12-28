from datetime import datetime
from neuroveilleur.database import Database
from neuroveilleur.scheduler import DailyScheduler

class FakeCollector:
    def __init__(self, result=None, error=None):
        self.result, self.error = result or {"inserted": 2}, error
    def collect(self):
        if self.error:
            raise self.error
        return self.result

def test_first_launch_runs_immediately_and_persists_success(tmp_path):
    db = Database(tmp_path / "scheduler.sqlite")
    now = datetime(2026, 12, 24, 7, 0)
    scheduler = DailyScheduler(db, lambda: FakeCollector(), hour=8, clock=lambda: now)
    assert scheduler.due(now)
    assert scheduler.run_if_due(now)
    assert scheduler.last_successful_date() == now.date()
    assert not scheduler.due(now)

def test_missed_daily_run_catches_up_after_configured_hour(tmp_path):
    db = Database(tmp_path / "scheduler.sqlite")
    with db.connect() as con:
        con.execute("INSERT INTO runs(started_at,finished_at,status,details) VALUES(?,?,?,?)",
                    ("2026-12-22T08:00:00", "2026-12-22T08:01:00", "success", '{"source":"daily_scheduler"}'))
    now = datetime(2026, 12, 24, 10, 0)
    scheduler = DailyScheduler(db, lambda: FakeCollector(), hour=8, clock=lambda: now)
    assert scheduler.due(now)
    assert scheduler.run_if_due(now)
    assert scheduler.last_successful_date() == now.date()

def test_before_daily_hour_waits_if_previous_day_succeeded(tmp_path):
    db = Database(tmp_path / "scheduler.sqlite")
    with db.connect() as con:
        con.execute("INSERT INTO runs(started_at,finished_at,status,details) VALUES(?,?,?,?)",
                    ("2026-12-23T08:00:00", "2026-12-23T08:01:00", "success", '{"source":"daily_scheduler"}'))
    scheduler = DailyScheduler(db, lambda: FakeCollector(), hour=8, clock=lambda: datetime(2026, 12, 24, 7, 30))
    assert not scheduler.due()

def test_failure_is_recorded_and_can_be_retried(tmp_path):
    db = Database(tmp_path / "scheduler.sqlite")
    now = datetime(2026, 12, 24, 9, 0)
    scheduler = DailyScheduler(db, lambda: FakeCollector(error=RuntimeError("network")), hour=8, clock=lambda: now)
    assert scheduler.run_if_due(now)
    with db.connect() as con:
        row = con.execute("SELECT status, details FROM runs ORDER BY id DESC LIMIT 1").fetchone()
    assert row["status"] == "error"
    assert "network" in row["details"]
    assert not scheduler.due(now)  # pas de boucle de relance le même jour
    assert scheduler.due(datetime(2026, 12, 25, 9, 0))
