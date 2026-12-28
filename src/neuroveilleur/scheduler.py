"""Daily local scheduler with persistent success tracking and downtime catch-up."""
from __future__ import annotations

from datetime import datetime, date
import json
import threading
import time
from typing import Callable


class DailyScheduler:
    def __init__(self, database, collector_factory: Callable[[], object], *, hour: int = 8,
                 on_complete: Callable[[dict, bool], None] | None = None,
                 clock: Callable[[], datetime] = datetime.now):
        if not 0 <= int(hour) <= 23:
            raise ValueError("L'heure de collecte doit être comprise entre 0 et 23.")
        self.db = database
        self.collector_factory = collector_factory
        self.hour = int(hour)
        self.on_complete = on_complete
        self.clock = clock
        self._lock = threading.Lock()
        self._thread: threading.Thread | None = None
        self._stop = threading.Event()

    def last_successful_date(self):
        with self.db.connect() as con:
            row = con.execute("SELECT finished_at FROM runs WHERE status='success' AND details LIKE '%daily_scheduler%' ORDER BY id DESC LIMIT 1").fetchone()
        if not row or not row[0]:
            return None
        try:
            return datetime.fromisoformat(row[0].replace('Z', '+00:00')).date()
        except ValueError:
            try:
                return date.fromisoformat(row[0][:10])
            except ValueError:
                return None

    def last_attempt_date(self):
        with self.db.connect() as con:
            row = con.execute("SELECT started_at FROM runs WHERE details LIKE '%daily_scheduler%' ORDER BY id DESC LIMIT 1").fetchone()
        if not row or not row[0]:
            return None
        try:
            return datetime.fromisoformat(row[0].replace('Z', '+00:00')).date()
        except ValueError:
            try:
                return date.fromisoformat(row[0][:10])
            except ValueError:
                return None

    def due(self, now: datetime | None = None) -> bool:
        now = now or self.clock()
        last_success = self.last_successful_date()
        last_attempt = self.last_attempt_date()
        # First launch: run immediately. Later, run once per local day after
        # the configured hour; a missed day is caught up on the next launch/check.
        if last_attempt == now.date():
            return False
        if last_success is None:
            return True
        return last_success < now.date() and now.hour >= self.hour

    def run_if_due(self, now: datetime | None = None) -> bool:
        now = now or self.clock()
        if not self.due(now) or not self._lock.acquire(blocking=False):
            return False
        run_id = None
        try:
            with self.db.connect() as con:
                cur = con.execute("INSERT INTO runs(started_at,status,details) VALUES(?, 'running', ?)",
                                  (now.isoformat(timespec='seconds'), json.dumps({"source": "daily_scheduler", "scheduled_hour": self.hour})))
                run_id = cur.lastrowid
            try:
                result = self.collector_factory().collect()
                finished = self.clock().isoformat(timespec='seconds')
                details = {"source": "daily_scheduler", "result": result}
                with self.db.connect() as con:
                    con.execute("UPDATE runs SET finished_at=?, status='success', details=? WHERE id=?",
                                (finished, json.dumps(details, ensure_ascii=False), run_id))
                if self.on_complete:
                    self.on_complete(result, True)
            except Exception as exc:
                finished = self.clock().isoformat(timespec='seconds')
                with self.db.connect() as con:
                    con.execute("UPDATE runs SET finished_at=?, status='error', details=? WHERE id=?",
                                (finished, json.dumps({"source": "daily_scheduler", "error": str(exc)}, ensure_ascii=False), run_id))
                if self.on_complete:
                    self.on_complete({"error": str(exc)}, False)
            return True
        finally:
            self._lock.release()

    def start(self, interval_seconds: int = 60):
        if self._thread and self._thread.is_alive():
            return
        self._stop.clear()
        def loop():
            while not self._stop.is_set():
                self.run_if_due()
                self._stop.wait(interval_seconds)
        self._thread = threading.Thread(target=loop, name="NeuroVeilleurScheduler", daemon=True)
        self._thread.start()

    def stop(self):
        self._stop.set()
