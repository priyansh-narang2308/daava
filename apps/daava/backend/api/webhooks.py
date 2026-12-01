"""Background worker queue for asynchronous Kapso webhook processing (DAAVA-060).

Kapso retries webhooks at +0 s, +10 s, and +40 s if an HTTP response does not return
2xx quickly. Enqueueing verified webhook batches lets POST /webhooks/kapso respond
immediately (202 Accepted + `job_id`) while Whisper/embedding/guard execution completes
on a background worker thread and persists status to `DaavaStore`.
"""
from __future__ import annotations

import datetime as dt
import itertools
import queue
import threading
from dataclasses import dataclass, field
from typing import Any, Callable

from ..engine.pipeline import Daava
from ..models.message import InboundMessage, UnsupportedMessage


def process_kapso_events(
    daava: Daava,
    events: list[dict[str, Any]],
    *,
    received_at: dt.datetime,
    idempotency_key: str | None,
) -> list[dict[str, Any]]:
    """Run parsed Kapso webhook events sequentially through `daava.handle`."""
    out: list[dict[str, Any]] = []
    for event in events:
        try:
            msg = InboundMessage.from_kapso(event, received_at=received_at, idempotency_key=idempotency_key)
        except UnsupportedMessage as exc:
            out.append({"status": "UNSUPPORTED", "detail": str(exc)})
            continue
        r = daava.handle(msg)
        out.append({
            "message_id": msg.id,
            "status": r.status,
            "claim_id": r.claim.id if r.claim else None,
            "reply": r.reply.text if r.reply else None,
            "reply_status": r.reply.status.value if r.reply else None,
        })
    return out


@dataclass
class _QueuedTask:
    job_id: str
    events: list[dict[str, Any]]
    received_at: dt.datetime
    idempotency_key: str | None


class WebhookQueue:
    """In-process background worker queue with optional SQLite job persistence."""

    def __init__(self, daava: Daava, *, clock: Callable[[], dt.datetime]) -> None:
        self.daava = daava
        self.clock = clock
        self._q: queue.Queue[_QueuedTask | None] = queue.Queue()
        self._lock = threading.RLock()
        self._jobs: dict[str, dict[str, Any]] = {}
        self._seq = itertools.count(1)
        if daava.store is not None:
            for j in daava.store.list_webhook_jobs(limit=200):
                self._jobs[j["job_id"]] = j
                tail = j["job_id"].rsplit("-", 1)[-1]
                if tail.isdigit():
                    self._seq = itertools.count(max(next(self._seq), int(tail) + 1))
        self._stopped = threading.Event()
        self._thread: threading.Thread | None = None

    def ensure_started(self) -> None:
        with self._lock:
            if self._stopped.is_set():
                return
            if self._thread is None or not self._thread.is_alive():
                self._thread = threading.Thread(target=self._run, name="daava-webhook-worker", daemon=True)
                self._thread.start()

    def enqueue(
        self,
        events: list[dict[str, Any]],
        *,
        received_at: dt.datetime,
        idempotency_key: str | None,
    ) -> dict[str, Any]:
        with self._lock:
            job_id = f"job-{next(self._seq):04d}"
            record = {
                "job_id": job_id,
                "idempotency_key": idempotency_key,
                "status": "QUEUED",
                "received_at": received_at.isoformat(),
                "started_at": None,
                "finished_at": None,
                "results": [],
                "error": None,
            }
            self._jobs[job_id] = record
            if self.daava.store is not None:
                self.daava.store.create_webhook_job(job_id, idempotency_key, received_at=received_at)
        self.ensure_started()
        self._q.put(_QueuedTask(job_id, events, received_at, idempotency_key))
        return dict(record)

    def get(self, job_id: str) -> dict[str, Any] | None:
        if self.daava.store is not None:
            persisted = self.daava.store.get_webhook_job(job_id)
            if persisted is not None:
                return persisted
        with self._lock:
            item = self._jobs.get(job_id)
            return dict(item) if item is not None else None

    def list(self, limit: int = 50) -> list[dict[str, Any]]:
        if self.daava.store is not None:
            return self.daava.store.list_webhook_jobs(limit=limit)
        with self._lock:
            return list(reversed(list(self._jobs.values())))[:limit]

    def reset(self) -> None:
        with self._lock:
            self._jobs.clear()
            self._seq = itertools.count(1)

    def wait_idle(self, timeout: float = 5.0) -> bool:
        """Wait until all currently queued jobs finish (returns False on timeout)."""
        deadline = dt.datetime.now(dt.timezone.utc).timestamp() + timeout
        while True:
            with self._q.all_tasks_done:
                if self._q.unfinished_tasks == 0:
                    return True
                remaining = deadline - dt.datetime.now(dt.timezone.utc).timestamp()
                if remaining <= 0:
                    return False
                self._q.all_tasks_done.wait(timeout=min(remaining, 0.05))

    def shutdown(self, *, wait: bool = True, timeout: float = 3.0) -> None:
        self._stopped.set()
        if wait:
            self.wait_idle(timeout=timeout)
        thread = self._thread
        if thread and thread.is_alive():
            self._q.put(None)
            thread.join(timeout=timeout)

    def _run(self) -> None:
        while True:
            task = self._q.get()
            if task is None:
                self._q.task_done()
                return
            started = self.clock()
            self._update(task.job_id, "PROCESSING", started_at=started)
            try:
                results = process_kapso_events(
                    self.daava,
                    task.events,
                    received_at=task.received_at,
                    idempotency_key=task.idempotency_key,
                )
                self._update(task.job_id, "COMPLETED", finished_at=self.clock(), results=results)
            except Exception as exc:  # noqa: BLE001 - isolate failing job so worker stays alive
                self._update(
                    task.job_id,
                    "FAILED",
                    finished_at=self.clock(),
                    error=f"{type(exc).__name__}: {exc}",
                )
            finally:
                self._q.task_done()

    def _update(
        self,
        job_id: str,
        status: str,
        *,
        started_at: dt.datetime | None = None,
        finished_at: dt.datetime | None = None,
        results: list[dict[str, Any]] | None = None,
        error: str | None = None,
    ) -> None:
        with self._lock:
            row = self._jobs.get(job_id)
            if row is not None:
                row["status"] = status
                if started_at is not None:
                    row["started_at"] = started_at.isoformat()
                if finished_at is not None:
                    row["finished_at"] = finished_at.isoformat()
                if results is not None:
                    row["results"] = results
                if error is not None:
                    row["error"] = error
            if self.daava.store is not None:
                self.daava.store.update_webhook_job(
                    job_id,
                    status,
                    started_at=started_at,
                    finished_at=finished_at,
                    results=results,
                    error=error,
                )
