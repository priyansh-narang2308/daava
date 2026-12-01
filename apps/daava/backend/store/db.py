"""SQLite store with append-only hash-chained audit log (DAAVA-015).

Zero external dependencies (Python stdlib `sqlite3` only).
- Operational tables (`messages`, `claims`, `approvals`, `pending_clarifications`,
  `activity_log`, `idempotency_keys`) survive process restarts.
- `audit` table is append-only (enforced via SQLite BEFORE UPDATE / BEFORE DELETE
  triggers) and SHA-256 hash-chained from GENESIS_HASH (`"0" * 64`). Any direct
  file or row modification is detected by `verify_audit_chain()`.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import re
import sqlite3
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any
from urllib.parse import unquote

from ..models.claim import Claim
from ..models.message import InboundMessage, Language, OutboundMessage, OutboundStatus
from ..models.money import Money
from ..rules.engine import LineDecision, LineDecisionKind

if TYPE_CHECKING:
    from ..engine.pipeline import Pending
    from ..ingestion.world import World

GENESIS_HASH = "0" * 64
_TAIL_NUM = re.compile(r"(\d+)$")


class StoreError(RuntimeError):
    """Base error for Daava SQLite persistence."""


class AuditTamperedError(StoreError):
    """Raised when SHA-256 verification of the append-only audit log fails."""


@dataclass(frozen=True)
class AuditVerification:
    ok: bool
    count: int
    broken_seq: int | None = None
    reason: str | None = None


def parse_sqlite_url(url_or_path: str | Path) -> str:
    """Resolve `sqlite:///...`, `:memory:`, or a filesystem path into a sqlite3 target."""
    if isinstance(url_or_path, Path):
        return str(url_or_path)
    raw = str(url_or_path).strip()
    if raw == ":memory:" or raw == "sqlite:///:memory:":
        return ":memory:"
    if raw.startswith("sqlite:///"):
        return unquote(raw[len("sqlite:///"):])
    if "://" in raw:
        raise ValueError(f"Unsupported database scheme (expected sqlite): {raw}")
    return raw


def _canonical_json(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _compute_row_hash(
    prev_hash: str,
    *,
    event_type: str,
    entity_id: str,
    actor_kind: str,
    actor_id: str,
    payload_json: str,
    created_at: str,
) -> str:
    body = _canonical_json({
        "event_type": event_type,
        "entity_id": entity_id,
        "actor_kind": actor_kind,
        "actor_id": actor_id,
        "payload_json": payload_json,
        "created_at": created_at,
    })
    return hashlib.sha256(f"{prev_hash}|{body}".encode("utf-8")).hexdigest()


def _max_suffix(ids: list[str]) -> int:
    top = 0
    for item in ids:
        m = _TAIL_NUM.search(item)
        if m:
            top = max(top, int(m.group(1)))
    return top


class DaavaStore:
    """Thread-safe SQLite repository and tamper-evident audit chain."""

    def __init__(self, db_target: str | Path = ":memory:") -> None:
        self.target = parse_sqlite_url(db_target)
        if self.target != ":memory:":
            Path(self.target).parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self.conn = sqlite3.connect(self.target, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        with self._lock:
            self.conn.execute("PRAGMA foreign_keys = ON")
            if self.target != ":memory:":
                self.conn.execute("PRAGMA journal_mode = WAL")
            self._init_schema()

    @classmethod
    def from_database_url(cls, database_url: str) -> DaavaStore:
        return cls(parse_sqlite_url(database_url))

    def close(self) -> None:
        with self._lock:
            self.conn.close()

    def _init_schema(self) -> None:
        self.conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS messages (
                id TEXT PRIMARY KEY,
                direction TEXT NOT NULL,
                idempotency_key TEXT,
                channel TEXT NOT NULL,
                sender TEXT NOT NULL,
                claim_id TEXT,
                status TEXT NOT NULL,
                payload_json TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_messages_idem ON messages(idempotency_key);

            CREATE TABLE IF NOT EXISTS idempotency_keys (
                key TEXT PRIMARY KEY,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS claims (
                id TEXT PRIMARY KEY,
                scheme_id TEXT NOT NULL,
                party_id TEXT NOT NULL,
                status TEXT NOT NULL,
                version INTEGER NOT NULL,
                claim_json TEXT NOT NULL,
                dossier_json TEXT NOT NULL,
                trace_json TEXT NOT NULL,
                used_lines_json TEXT NOT NULL,
                decision_kind TEXT NOT NULL,
                eligible_qty INTEGER NOT NULL,
                excess_qty INTEGER NOT NULL,
                amount TEXT NOT NULL,
                held_amount TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS approvals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                claim_id TEXT NOT NULL,
                action TEXT NOT NULL,
                approver_id TEXT NOT NULL,
                approval_id TEXT,
                reason TEXT NOT NULL,
                dossier_version INTEGER NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (claim_id) REFERENCES claims(id)
            );

            CREATE TABLE IF NOT EXISTS pending_clarifications (
                phone TEXT PRIMARY KEY,
                pending_json TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS activity_log (
                seq INTEGER PRIMARY KEY AUTOINCREMENT,
                at TEXT NOT NULL,
                payload_json TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS webhook_jobs (
                id TEXT PRIMARY KEY,
                idempotency_key TEXT,
                status TEXT NOT NULL,
                received_at TEXT NOT NULL,
                started_at TEXT,
                finished_at TEXT,
                results_json TEXT,
                error TEXT
            );

            CREATE TABLE IF NOT EXISTS audit (
                seq INTEGER PRIMARY KEY AUTOINCREMENT,
                event_type TEXT NOT NULL,
                entity_id TEXT NOT NULL,
                actor_kind TEXT NOT NULL,
                actor_id TEXT NOT NULL,
                payload_json TEXT NOT NULL,
                created_at TEXT NOT NULL,
                prev_hash TEXT NOT NULL,
                row_hash TEXT NOT NULL
            );

            CREATE TRIGGER IF NOT EXISTS audit_no_update
            BEFORE UPDATE ON audit
            BEGIN
                SELECT RAISE(ABORT, 'audit log is append-only');
            END;

            CREATE TRIGGER IF NOT EXISTS audit_no_delete
            BEFORE DELETE ON audit
            BEGIN
                SELECT RAISE(ABORT, 'audit log is append-only');
            END;
            """
        )
        self.conn.commit()

    def reset_demo_state(self) -> None:
        """Reset all runtime tables (intended only for development demo reset)."""
        with self._lock:
            self.conn.executescript(
                """
                DROP TRIGGER IF EXISTS audit_no_update;
                DROP TRIGGER IF EXISTS audit_no_delete;
                DROP TABLE IF EXISTS approvals;
                DROP TABLE IF EXISTS messages;
                DROP TABLE IF EXISTS idempotency_keys;
                DROP TABLE IF EXISTS pending_clarifications;
                DROP TABLE IF EXISTS activity_log;
                DROP TABLE IF EXISTS webhook_jobs;
                DROP TABLE IF EXISTS claims;
                DROP TABLE IF EXISTS audit;
                """
            )
            self._init_schema()

    # ------------------------------------------------------------------ idempotency & messages
    def record_idempotency_key(self, key: str | None, *, now: dt.datetime | None = None) -> bool:
        if not key:
            return True
        ts = (now or dt.datetime.now(dt.timezone.utc)).isoformat()
        with self._lock:
            cur = self.conn.execute(
                "INSERT OR IGNORE INTO idempotency_keys (key, created_at) VALUES (?, ?)",
                (key, ts),
            )
            self.conn.commit()
            return cur.rowcount == 1

    def record_inbound_message(self, msg: InboundMessage, *, status: str) -> None:
        payload = msg.model_dump(mode="json")
        idem = msg.kapso.idempotency_key if msg.kapso else None
        with self._lock:
            self.conn.execute(
                """
                INSERT OR REPLACE INTO messages
                (id, direction, idempotency_key, channel, sender, claim_id, status, payload_json, created_at)
                VALUES (?, 'inbound', ?, ?, ?, NULL, ?, ?, ?)
                """,
                (
                    f"in:{msg.id}",
                    idem,
                    msg.channel.value,
                    msg.sender.masked,
                    status,
                    _canonical_json(payload),
                    msg.received_at.isoformat(),
                ),
            )
            self.conn.commit()

    def record_outbound_message(self, msg: OutboundMessage, *, at: dt.datetime) -> None:
        payload = msg.model_dump(mode="json")
        with self._lock:
            self.conn.execute(
                """
                INSERT OR REPLACE INTO messages
                (id, direction, idempotency_key, channel, sender, claim_id, status, payload_json, created_at)
                VALUES (?, 'outbound', NULL, 'whatsapp', ?, ?, ?, ?, ?)
                """,
                (
                    f"out:{msg.id}",
                    msg.to.masked,
                    msg.claim_id,
                    msg.status.value,
                    _canonical_json(payload),
                    at.isoformat(),
                ),
            )
            self.conn.commit()

    # ------------------------------------------------------------------ claims & approvals
    def save_claim(
        self,
        claim: Claim,
        dossier: dict[str, Any],
        trace_steps: list[dict[str, Any]],
        dec: LineDecision,
        *,
        updated_at: dt.datetime,
        actor_kind: str = "system",
        actor_id: str = "daava-pipeline",
    ) -> None:
        used_keys = [ln.key for ln in dec.used_lines]
        ts = updated_at.isoformat()
        with self._lock:
            exists = self.conn.execute("SELECT 1 FROM claims WHERE id = ?", (claim.id,)).fetchone() is not None
            self.conn.execute(
                """
                INSERT INTO claims (
                    id, scheme_id, party_id, status, version, claim_json, dossier_json, trace_json,
                    used_lines_json, decision_kind, eligible_qty, excess_qty, amount, held_amount, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    status = excluded.status,
                    version = excluded.version,
                    claim_json = excluded.claim_json,
                    dossier_json = excluded.dossier_json,
                    trace_json = excluded.trace_json,
                    used_lines_json = excluded.used_lines_json,
                    decision_kind = excluded.decision_kind,
                    eligible_qty = excluded.eligible_qty,
                    excess_qty = excluded.excess_qty,
                    amount = excluded.amount,
                    held_amount = excluded.held_amount,
                    updated_at = excluded.updated_at
                """,
                (
                    claim.id,
                    claim.scheme_id,
                    claim.party_id,
                    claim.status.value,
                    claim.version,
                    claim.model_dump_json(),
                    _canonical_json(dossier),
                    _canonical_json(trace_steps),
                    _canonical_json(used_keys),
                    dec.decision.value,
                    dec.eligible_qty,
                    dec.excess_qty,
                    str(dec.amount.amount),
                    str(dec.held_amount.amount),
                    ts,
                ),
            )
            if not exists:
                self._append_audit_unlocked(
                    event_type="CLAIM_CREATED",
                    entity_id=claim.id,
                    actor_kind=actor_kind,
                    actor_id=actor_id,
                    payload={
                        "scheme_id": claim.scheme_id,
                        "party_id": claim.party_id,
                        "status": claim.status.value,
                        "version": claim.version,
                        "amount": str(dec.amount.amount),
                        "held_amount": str(dec.held_amount.amount),
                        "used_lines": used_keys,
                    },
                    created_at=ts,
                )
            self.conn.commit()

    def save_approval(
        self,
        claim: Claim,
        dossier: dict[str, Any],
        trace_steps: list[dict[str, Any]],
        *,
        action: str,
        approver_id: str,
        approval_id: str | None,
        reason: str,
        at: dt.datetime,
    ) -> None:
        ts = at.isoformat()
        with self._lock:
            self.conn.execute(
                """
                UPDATE claims
                SET status = ?, version = ?, claim_json = ?, dossier_json = ?, trace_json = ?, updated_at = ?
                WHERE id = ?
                """,
                (
                    claim.status.value,
                    claim.version,
                    claim.model_dump_json(),
                    _canonical_json(dossier),
                    _canonical_json(trace_steps),
                    ts,
                    claim.id,
                ),
            )
            self.conn.execute(
                """
                INSERT INTO approvals (claim_id, action, approver_id, approval_id, reason, dossier_version, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (claim.id, action, approver_id, approval_id, reason, claim.version, ts),
            )
            self._append_audit_unlocked(
                event_type=f"CLAIM_{action}",
                entity_id=claim.id,
                actor_kind="human",
                actor_id=approver_id,
                payload={
                    "status": claim.status.value,
                    "approval_id": approval_id,
                    "reason": reason,
                    "dossier_version": claim.version,
                    "amount": dossier.get("amount"),
                },
                created_at=ts,
            )
            self.conn.commit()

    def save_pending(self, pending: Pending, phone: str, *, at: dt.datetime) -> None:
        data = {
            "party_id": pending.party_id,
            "options": pending.options,
            "qty": pending.qty,
            "invoice_refs": list(pending.invoice_refs),
            "language": pending.language.value,
            "phrase": pending.phrase,
            "source_message_id": pending.source_message_id,
            "source_text": pending.source_text,
        }
        with self._lock:
            self.conn.execute(
                """
                INSERT INTO pending_clarifications (phone, pending_json, updated_at)
                VALUES (?, ?, ?)
                ON CONFLICT(phone) DO UPDATE SET pending_json = excluded.pending_json, updated_at = excluded.updated_at
                """,
                (phone, _canonical_json(data), at.isoformat()),
            )
            self.conn.commit()

    def delete_pending(self, phone: str) -> None:
        with self._lock:
            self.conn.execute("DELETE FROM pending_clarifications WHERE phone = ?", (phone,))
            self.conn.commit()

    def append_activity(self, entry: dict[str, Any]) -> None:
        with self._lock:
            self.conn.execute(
                "INSERT INTO activity_log (at, payload_json) VALUES (?, ?)",
                (str(entry.get("at") or ""), _canonical_json(entry)),
            )
            self.conn.commit()

    # ------------------------------------------------------------------ webhook jobs
    def create_webhook_job(self, job_id: str, idempotency_key: str | None, *, received_at: dt.datetime) -> None:
        with self._lock:
            self.conn.execute(
                """
                INSERT INTO webhook_jobs (id, idempotency_key, status, received_at, results_json)
                VALUES (?, ?, 'QUEUED', ?, '[]')
                """,
                (job_id, idempotency_key, received_at.isoformat()),
            )
            self.conn.commit()

    def update_webhook_job(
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
            self.conn.execute(
                """
                UPDATE webhook_jobs
                SET status = ?,
                    started_at = COALESCE(?, started_at),
                    finished_at = COALESCE(?, finished_at),
                    results_json = COALESCE(?, results_json),
                    error = COALESCE(?, error)
                WHERE id = ?
                """,
                (
                    status,
                    started_at.isoformat() if started_at else None,
                    finished_at.isoformat() if finished_at else None,
                    _canonical_json(results) if results is not None else None,
                    error,
                    job_id,
                ),
            )
            self.conn.commit()

    def get_webhook_job(self, job_id: str) -> dict[str, Any] | None:
        with self._lock:
            r = self.conn.execute("SELECT * FROM webhook_jobs WHERE id = ?", (job_id,)).fetchone()
        if not r:
            return None
        return {
            "job_id": r["id"],
            "idempotency_key": r["idempotency_key"],
            "status": r["status"],
            "received_at": r["received_at"],
            "started_at": r["started_at"],
            "finished_at": r["finished_at"],
            "results": json.loads(r["results_json"] or "[]"),
            "error": r["error"],
        }

    def list_webhook_jobs(self, limit: int = 50) -> list[dict[str, Any]]:
        with self._lock:
            rows = self.conn.execute(
                "SELECT * FROM webhook_jobs ORDER BY rowid DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [
            {
                "job_id": r["id"],
                "idempotency_key": r["idempotency_key"],
                "status": r["status"],
                "received_at": r["received_at"],
                "started_at": r["started_at"],
                "finished_at": r["finished_at"],
                "results": json.loads(r["results_json"] or "[]"),
                "error": r["error"],
            }
            for r in rows
        ]

    # ------------------------------------------------------------------ hash-chained audit
    def _append_audit_unlocked(
        self,
        *,
        event_type: str,
        entity_id: str,
        actor_kind: str,
        actor_id: str,
        payload: dict[str, Any],
        created_at: str,
    ) -> dict[str, Any]:
        last = self.conn.execute("SELECT row_hash FROM audit ORDER BY seq DESC LIMIT 1").fetchone()
        prev_hash = last["row_hash"] if last else GENESIS_HASH
        payload_json = _canonical_json(payload)
        row_hash = _compute_row_hash(
            prev_hash,
            event_type=event_type,
            entity_id=entity_id,
            actor_kind=actor_kind,
            actor_id=actor_id,
            payload_json=payload_json,
            created_at=created_at,
        )
        cur = self.conn.execute(
            """
            INSERT INTO audit (event_type, entity_id, actor_kind, actor_id, payload_json, created_at, prev_hash, row_hash)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (event_type, entity_id, actor_kind, actor_id, payload_json, created_at, prev_hash, row_hash),
        )
        return {"seq": cur.lastrowid, "prev_hash": prev_hash, "row_hash": row_hash}

    def append_audit(
        self,
        *,
        event_type: str,
        entity_id: str,
        actor_kind: str,
        actor_id: str,
        payload: dict[str, Any],
        created_at: dt.datetime | None = None,
    ) -> dict[str, Any]:
        ts = (created_at or dt.datetime.now(dt.timezone.utc)).isoformat()
        with self._lock:
            res = self._append_audit_unlocked(
                event_type=event_type,
                entity_id=entity_id,
                actor_kind=actor_kind,
                actor_id=actor_id,
                payload=payload,
                created_at=ts,
            )
            self.conn.commit()
            return res

    def verify_audit_chain(self) -> AuditVerification:
        with self._lock:
            rows = self.conn.execute(
                "SELECT seq, event_type, entity_id, actor_kind, actor_id, payload_json, created_at, prev_hash, row_hash "
                "FROM audit ORDER BY seq ASC"
            ).fetchall()
        expected_prev = GENESIS_HASH
        for r in rows:
            if r["prev_hash"] != expected_prev:
                return AuditVerification(
                    ok=False,
                    count=len(rows),
                    broken_seq=r["seq"],
                    reason=f"prev_hash mismatch at seq {r['seq']}",
                )
            computed = _compute_row_hash(
                expected_prev,
                event_type=r["event_type"],
                entity_id=r["entity_id"],
                actor_kind=r["actor_kind"],
                actor_id=r["actor_id"],
                payload_json=r["payload_json"],
                created_at=r["created_at"],
            )
            if r["row_hash"] != computed:
                return AuditVerification(
                    ok=False,
                    count=len(rows),
                    broken_seq=r["seq"],
                    reason=f"row_hash mismatch at seq {r['seq']}",
                )
            expected_prev = r["row_hash"]
        return AuditVerification(ok=True, count=len(rows))

    def assert_audit_valid(self) -> AuditVerification:
        v = self.verify_audit_chain()
        if not v.ok:
            raise AuditTamperedError(v.reason or "audit verification failed")
        return v

    def list_audit(self, entity_id: str | None = None) -> list[dict[str, Any]]:
        with self._lock:
            if entity_id:
                rows = self.conn.execute(
                    "SELECT seq, event_type, entity_id, actor_kind, actor_id, payload_json, created_at, prev_hash, row_hash "
                    "FROM audit WHERE entity_id = ? ORDER BY seq ASC",
                    (entity_id,),
                ).fetchall()
            else:
                rows = self.conn.execute(
                    "SELECT seq, event_type, entity_id, actor_kind, actor_id, payload_json, created_at, prev_hash, row_hash "
                    "FROM audit ORDER BY seq ASC"
                ).fetchall()
        return [
            {
                "seq": r["seq"],
                "event_type": r["event_type"],
                "entity_id": r["entity_id"],
                "actor_kind": r["actor_kind"],
                "actor_id": r["actor_id"],
                "payload": json.loads(r["payload_json"]),
                "created_at": r["created_at"],
                "prev_hash": r["prev_hash"],
                "row_hash": r["row_hash"],
            }
            for r in rows
        ]

    # ------------------------------------------------------------------ full state rehydration
    def load_state(self, world: World) -> dict[str, Any]:
        from ..engine.pipeline import Pending

        self.assert_audit_valid()
        lines_by_key = {ln.key: ln for ln in world.invoice_lines}
        claims: dict[str, Claim] = {}
        dossiers: dict[str, dict] = {}
        decisions: dict[str, list[LineDecision]] = {}
        traces: dict[str, list[dict]] = {}
        pending: dict[str, Pending] = {}
        out_sent: list[OutboundMessage] = []
        out_held: list[OutboundMessage] = []
        out_ids: list[str] = []

        with self._lock:
            claim_rows = self.conn.execute("SELECT * FROM claims ORDER BY rowid ASC").fetchall()
            pending_rows = self.conn.execute("SELECT phone, pending_json FROM pending_clarifications").fetchall()
            act_rows = self.conn.execute("SELECT payload_json FROM activity_log ORDER BY seq ASC").fetchall()
            out_rows = self.conn.execute(
                "SELECT payload_json FROM messages WHERE direction = 'outbound' ORDER BY rowid ASC"
            ).fetchall()

        for r in claim_rows:
            cid = r["id"]
            claim = Claim.model_validate_json(r["claim_json"])
            claims[cid] = claim
            dossiers[cid] = json.loads(r["dossier_json"])
            traces[cid] = json.loads(r["trace_json"])
            used_keys = json.loads(r["used_lines_json"])
            used_lines = tuple(lines_by_key[k] for k in used_keys if k in lines_by_key)
            decisions[cid] = [
                LineDecision(
                    decision=LineDecisionKind(r["decision_kind"]),
                    results=[],
                    eligible_qty=int(r["eligible_qty"]),
                    excess_qty=int(r["excess_qty"]),
                    amount=Money(r["amount"]),
                    held_amount=Money(r["held_amount"]),
                    used_lines=used_lines,
                )
            ]

        for r in pending_rows:
            p = json.loads(r["pending_json"])
            pending[r["phone"]] = Pending(
                party_id=p["party_id"],
                options=p["options"],
                qty=p["qty"],
                invoice_refs=tuple(p["invoice_refs"]),
                language=Language(p["language"]),
                phrase=p["phrase"],
                source_message_id=p["source_message_id"],
                source_text=p["source_text"],
            )

        activity = [json.loads(r["payload_json"]) for r in act_rows]
        for r in out_rows:
            msg = OutboundMessage.model_validate_json(r["payload_json"])
            out_ids.append(msg.id)
            if msg.status is OutboundStatus.SENT:
                out_sent.append(msg)
            else:
                out_held.append(msg)

        return {
            "claims": claims,
            "dossiers": dossiers,
            "decisions": decisions,
            "traces": traces,
            "pending": pending,
            "activity": activity,
            "outbox_sent": out_sent,
            "outbox_held": out_held,
            "next_claim_seq": _max_suffix(list(claims)) + 1,
            "next_out_seq": _max_suffix(out_ids) + 1,
        }
