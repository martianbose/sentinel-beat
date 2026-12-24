from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field, field_validator

GENESIS_HASH = "0" * 64


def _canonical_json(payload: dict[str, Any]) -> str:
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


class AuditAssignment(BaseModel):
    h3_cell: str = Field(min_length=1)
    beat: str = Field(min_length=1)
    unit_type: str = Field(min_length=1)
    count: int = Field(ge=0)


class DispatchAuditEntry(BaseModel):
    seq: int = Field(ge=0)
    reference_ts: int
    replay_fingerprint: str = Field(min_length=8)
    solver_status: str = Field(min_length=1)
    operator_id: str | None = None
    confirmed_by_dispatcher: bool = False
    fault_flags: dict[str, list[str]] = Field(default_factory=dict)
    assignments: list[AuditAssignment] = Field(default_factory=list)
    prev_hash: str = Field(default=GENESIS_HASH)
    entry_hash: str = Field(default="")

    @field_validator("prev_hash", "entry_hash")
    @classmethod
    def _validate_hex_hash(cls, v: str) -> str:
        if v == "":
            return v
        if len(v) != 64 or any(c not in "0123456789abcdef" for c in v):
            raise ValueError("hash must be a 64-character lowercase hex digest")
        return v

    def unsigned_payload(self) -> dict[str, Any]:
        data = self.model_dump(mode="json")
        data.pop("entry_hash", None)
        return data

    def compute_hash(self) -> str:
        raw = _canonical_json(self.unsigned_payload()).encode("utf-8")
        return hashlib.sha256(raw).hexdigest()


class HashChainedAuditLog:
    """Append-only JSONL audit log with SHA-256 hash chaining."""

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)

    def _last_hash_and_next_seq(self) -> tuple[str, int]:
        if not self.path.exists() or self.path.stat().st_size == 0:
            return GENESIS_HASH, 0
        lines = self.path.read_text(encoding="utf-8").splitlines()
        last_entry = DispatchAuditEntry.model_validate_json(lines[-1])
        return last_entry.entry_hash, last_entry.seq + 1

    def append(
        self,
        *,
        reference_ts: int,
        replay_fingerprint: str,
        solver_status: str,
        assignments: list[dict[str, Any] | AuditAssignment],
        fault_flags: dict[str, list[str]] | None = None,
        operator_id: str | None = None,
        confirmed_by_dispatcher: bool = False,
    ) -> DispatchAuditEntry:
        prev_hash, seq = self._last_hash_and_next_seq()
        normalized = [
            a if isinstance(a, AuditAssignment) else AuditAssignment.model_validate(a)
            for a in assignments
        ]
        entry = DispatchAuditEntry(
            seq=seq,
            reference_ts=reference_ts,
            replay_fingerprint=replay_fingerprint,
            solver_status=solver_status,
            operator_id=operator_id,
            confirmed_by_dispatcher=confirmed_by_dispatcher,
            fault_flags=fault_flags or {},
            assignments=normalized,
            prev_hash=prev_hash,
        )
        entry = entry.model_copy(update={"entry_hash": entry.compute_hash()})
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as fh:
            fh.write(entry.model_dump_json() + "\n")
        return entry

    def verify(self) -> tuple[bool, str]:
        if not self.path.exists():
            return True, "empty log"
        lines = self.path.read_text(encoding="utf-8").splitlines()
        expected_prev = GENESIS_HASH
        for idx, line in enumerate(lines):
            entry = DispatchAuditEntry.model_validate_json(line)
            if entry.seq != idx:
                return False, f"sequence mismatch at line {idx}: got {entry.seq}"
            if entry.prev_hash != expected_prev:
                return False, f"prev_hash mismatch at seq {idx}"
            if entry.entry_hash != entry.compute_hash():
                return False, f"entry_hash mismatch at seq {idx}"
            expected_prev = entry.entry_hash
        return True, f"verified {len(lines)} entries"
