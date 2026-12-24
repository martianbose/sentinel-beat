from __future__ import annotations

from pathlib import Path

from src.dispatch.audit import HashChainedAuditLog


def test_audit_log_chain_and_tamper_detection(tmp_path: Path) -> None:
    log_path = tmp_path / "dispatch_audit.jsonl"
    log = HashChainedAuditLog(log_path)

    e0 = log.append(
        reference_ts=1350,
        replay_fingerprint="deadbeef12345678",
        solver_status="OPTIMAL",
        fault_flags={"stale_feed": ["cell_stadium"], "storm_flagged": ["cell_weapons"]},
        assignments=[{"h3_cell": "cell_stadium", "beat": "beat-north", "unit_type": "traffic", "count": 1}],
        operator_id="disp_01",
        confirmed_by_dispatcher=True,
    )
    e1 = log.append(
        reference_ts=1410,
        replay_fingerprint="cafebabe87654321",
        solver_status="OPTIMAL",
        assignments=[{"h3_cell": "cell_quiet", "beat": "beat-south", "unit_type": "patrol", "count": 1}],
        operator_id="disp_01",
        confirmed_by_dispatcher=True,
    )

    assert e1.prev_hash == e0.entry_hash
    ok, msg = log.verify()
    assert ok is True, msg

    lines = log_path.read_text(encoding="utf-8").splitlines()
    lines[0] = lines[0].replace('"count":1', '"count":9')
    log_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    ok_after_tamper, _ = log.verify()
    assert ok_after_tamper is False
