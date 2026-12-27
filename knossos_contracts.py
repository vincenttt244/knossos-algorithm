"""Data-only boundaries shared by independent Knossos calculations."""

import hashlib
import json
from dataclasses import dataclass
from fractions import Fraction


def digest(data):
    return hashlib.sha256(
        json.dumps(
            data,
            ensure_ascii=False,
            sort_keys=True,
            allow_nan=False,
            separators=(",", ":"),
        ).encode()
    ).hexdigest()


@dataclass(frozen=True)
class CorpusScope:
    name: str
    excluded: tuple[str, ...] = ()

    def predicate(self, alias):
        if not self.excluded:
            return "", []
        if alias not in ("tb", "b"):
            raise ValueError("unsupported tablet alias")
        return " AND ".join(f"{alias}.provenance != ?" for _ in self.excluded), list(
            self.excluded
        )


@dataclass(frozen=True)
class RunProvenance:
    engine: str
    scope: CorpusScope
    source_sha256: str
    parameters: dict
    version: str


@dataclass(frozen=True)
class EvidenceEnvelope:
    run: RunProvenance
    evidence_kind: str
    payload: object


@dataclass(frozen=True)
class QuantityObservation:
    source: str | None
    entry: int | None
    line: int | None
    operator: str | None
    commodity: str | None
    value: Fraction | None
    reason: str
    flags: tuple[str, ...] = ()
    unvalued: tuple[str, ...] = ()
    version: int = 1
    numeric_head: Fraction | None = None


def decode_quantity(translit: str | None) -> tuple[Fraction | None, bool]:
    """Visible numeric head and independent unvalued-fraction flag."""
    if translit is None:
        return None, False
    try:
        value = Fraction(translit.partition("(")[0].strip())
    except (ValueError, ZeroDivisionError):
        value = None
    return value, "(+" in translit


def quantity_evidence(translit: str | None) -> dict:
    """JSON sidecar: never present a partial head as a measured amount."""
    head, unvalued = decode_quantity(translit)
    if unvalued:
        status = "partial" if head else "unvalued"
    elif head is None:
        status = "missing" if translit is None else "unknown"
    else:
        status = "zero" if head == 0 else "known"
    return {"raw": translit, "status": status,
            "value": str(head) if head is not None and not unvalued else None,
            "numeric_head": str(head) if head is not None and status != "unvalued" else None}
