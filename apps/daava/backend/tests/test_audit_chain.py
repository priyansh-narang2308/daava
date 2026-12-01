"""DAAVA-015: Append-only audit log enforcement and SHA-256 tamper detection."""

from __future__ import annotations

import datetime as dt
import sqlite3
from pathlib import Path

import pytest

from apps.daava.backend.store.db import AuditTamperedError, DaavaStore, GENESIS_HASH

NOW = dt.datetime(2026, 12, 2, 5, 0, tzinfo=dt.timezone.utc)


def test_audit_chain_links_from_genesis_and_blocks_update_delete(tmp_path: Path):
    db_path = tmp_path / "audit.db"
    store = DaavaStore(db_path)

    r1 = store.append_audit(
        event_type="CLAIM_CREATED",
        entity_id="C-0001",
        actor_kind="system",
        actor_id="daava-pipeline",
        payload={"amount": "1200.00"},
        created_at=NOW,
    )
    r2 = store.append_audit(
        event_type="CLAIM_APPROVED",
        entity_id="C-0001",
        actor_kind="human",
        actor_id="acc-1",
        payload={"approval_id": "APR-0001"},
        created_at=NOW,
    )
    assert r1["prev_hash"] == GENESIS_HASH
    assert r2["prev_hash"] == r1["row_hash"]
    assert store.verify_audit_chain().ok is True

    # SQLite triggers must block any direct UPDATE or DELETE
    with pytest.raises(sqlite3.DatabaseError, match="append-only"):
        store.conn.execute("UPDATE audit SET actor_id = 'attacker' WHERE seq = 1")
    with pytest.raises(sqlite3.DatabaseError, match="append-only"):
        store.conn.execute("DELETE FROM audit WHERE seq = 2")
    store.close()


def test_audit_tampering_detected_after_trigger_bypass(tmp_path: Path):
    db_path = tmp_path / "tamper.db"
    store = DaavaStore(db_path)
    store.append_audit(
        event_type="CLAIM_CREATED",
        entity_id="C-0001",
        actor_kind="system",
        actor_id="daava-pipeline",
        payload={"amount": "1200.00"},
        created_at=NOW,
    )
    store.append_audit(
        event_type="CLAIM_APPROVED",
        entity_id="C-0001",
        actor_kind="human",
        actor_id="acc-1",
        payload={"approval_id": "APR-0001"},
        created_at=NOW,
    )
    store.close()

    # Simulate an out-of-band file/trigger attacker modifying payload row 1
    raw_conn = sqlite3.connect(db_path)
    raw_conn.execute("DROP TRIGGER audit_no_update")
    raw_conn.execute("UPDATE audit SET payload_json = '{\"amount\":\"999999.00\"}' WHERE seq = 1")
    raw_conn.commit()
    raw_conn.close()

    reopened = DaavaStore(db_path)
    verdict = reopened.verify_audit_chain()
    assert verdict.ok is False and verdict.broken_seq == 1
    with pytest.raises(AuditTamperedError):
        reopened.assert_audit_valid()
    reopened.close()
