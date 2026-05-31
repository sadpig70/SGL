"""AuditStore — immutable audit store (DESIGN: Audit).

Reference section 3 Audit, section 13 audit log 100%, section 14 accountability
(immutable audit). Append-only + hash chain for tamper detection. Each record
includes the hash of the previous record.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field

GENESIS_HASH = "0" * 64


def _hash(prev_hash: str, payload: dict) -> str:
    body = json.dumps(payload, sort_keys=True, default=str, ensure_ascii=False)
    return hashlib.sha256((prev_hash + body).encode("utf-8")).hexdigest()


@dataclass
class AuditStore:
    """Append-only hash-chain audit store."""
    _chain: list = field(default_factory=list)

    def append(self, step: str, payload: dict) -> dict:
        prev = self._chain[-1]["hash"] if self._chain else GENESIS_HASH
        record_body = {"seq": len(self._chain), "step": step, "data": payload,
                       "prev": prev}
        h = _hash(prev, record_body)
        record = {**record_body, "hash": h}
        self._chain.append(record)
        return record

    @property
    def chain(self) -> list:
        return list(self._chain)

    def verify(self) -> bool:
        """Verify chain integrity — returns False if tampered."""
        prev = GENESIS_HASH
        for rec in self._chain:
            if rec["prev"] != prev:
                return False
            body = {k: rec[k] for k in ("seq", "step", "data", "prev")}
            if _hash(prev, body) != rec["hash"]:
                return False
            prev = rec["hash"]
        return True
