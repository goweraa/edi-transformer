from dataclasses import dataclass, field, asdict
from .base import BaseHandler
from ..parser import Envelope, _e
from ..constants import (
    N1_ROLE_LABELS,
    L11_QUALIFIER_LABELS,
    AT7_STATUS_LABELS,
    AT7_REASON_LABELS,
    G62_DATE_QUALIFIER_LABELS,
)


def _normalize_date(raw: str) -> str:
    """Convert YYYYMMDD or YYMMDD to YYYY-MM-DD."""
    raw = raw.strip()
    if len(raw) == 8:
        return f"{raw[:4]}-{raw[4:6]}-{raw[6:8]}"
    if len(raw) == 6:
        return f"20{raw[:2]}-{raw[2:4]}-{raw[4:6]}"
    return raw


def _normalize_time(raw: str) -> str:
    """Convert HHMM or HHMMSS to HH:MM."""
    raw = raw.strip()
    if len(raw) >= 4:
        return f"{raw[:2]}:{raw[2:4]}"
    return raw


class Handler214(BaseHandler):
    """
    EDI 214 — Transportation Carrier Shipment Status Message.

    Key segments processed:
      BSX  — Beginning Segment (PRO#, SCAC, shipment ID)
      AT7  — Shipment Status Details (status code, reason, date, time)
      MS1  — Equipment/Shipment Location (city, state, country)
      L11  — Reference Numbers (BOL#, PO#, etc.)
      N1   — Party name + role
      N3   — Address
      N4   — City/State/Zip/Country
      DTM  — Date/Time Reference
    """

    def transform(self, segments: list[list[str]], envelope: Envelope, sub_sep: str) -> dict:
        envelope.transaction_type = "214"

        result = {
            "transaction_type": "214",
            "envelope": {
                "sender_id": envelope.sender_id,
                "receiver_id": envelope.receiver_id,
                "interchange_date": envelope.interchange_date,
                "interchange_time": envelope.interchange_time,
                "interchange_control_number": envelope.interchange_control_number,
                "functional_group": envelope.functional_group,
            },
            "shipment": {},
            "status": None,
            "location": None,
            "references": [],
            "parties": [],
            "dates": [],
        }

        current_party = None

        for seg in segments:
            sid = seg[0]

            if sid == "BSX":
                result["shipment"] = {
                    "pro_number": _e(seg, 1),
                    "transport_method": _e(seg, 2),
                    "scac": _e(seg, 5),
                    "shipment_id": _e(seg, 6),
                }

            elif sid == "AT7":
                status_code = _e(seg, 1)
                reason_code = _e(seg, 2)
                result["status"] = {
                    "code": status_code,
                    "label": AT7_STATUS_LABELS.get(status_code, status_code),
                    "reason_code": reason_code,
                    "reason_label": AT7_REASON_LABELS.get(reason_code, reason_code),
                    "date": _normalize_date(_e(seg, 5)) if _e(seg, 5) else None,
                    "time": _normalize_time(_e(seg, 6)) if _e(seg, 6) else None,
                    "time_qualifier": _e(seg, 7),
                }

            elif sid == "MS1":
                result["location"] = {
                    "city": _e(seg, 1),
                    "state": _e(seg, 2),
                    "country": _e(seg, 3) or "US",
                    "longitude": _e(seg, 4) or None,
                    "latitude": _e(seg, 5) or None,
                }

            elif sid == "L11":
                qualifier = _e(seg, 2)
                result["references"].append({
                    "qualifier": qualifier,
                    "label": L11_QUALIFIER_LABELS.get(qualifier, qualifier),
                    "value": _e(seg, 1),
                })
                # Also pull into shipment if it's a PRO or BOL
                if qualifier in ("BM",) and not result["shipment"].get("bill_of_lading"):
                    result["shipment"]["bill_of_lading"] = _e(seg, 1)
                if qualifier in ("PRO",) and not result["shipment"].get("pro_number"):
                    result["shipment"]["pro_number"] = _e(seg, 1)

            elif sid == "N1":
                if current_party:
                    result["parties"].append(current_party)
                role_code = _e(seg, 1)
                current_party = {
                    "role_code": role_code,
                    "role_label": N1_ROLE_LABELS.get(role_code, role_code),
                    "name": _e(seg, 2),
                    "id_qualifier": _e(seg, 3),
                    "id": _e(seg, 4),
                    "address": None,
                    "city": None,
                    "state": None,
                    "zip": None,
                    "country": None,
                }

            elif sid == "N3":
                if current_party is not None:
                    current_party["address"] = _e(seg, 1)

            elif sid == "N4":
                if current_party is not None:
                    current_party["city"] = _e(seg, 1)
                    current_party["state"] = _e(seg, 2)
                    current_party["zip"] = _e(seg, 3)
                    current_party["country"] = _e(seg, 4) or "US"

            elif sid == "DTM":
                qualifier = _e(seg, 1)
                raw_date = _e(seg, 2)
                raw_time = _e(seg, 3)
                result["dates"].append({
                    "qualifier": qualifier,
                    "label": G62_DATE_QUALIFIER_LABELS.get(qualifier, qualifier),
                    "date": _normalize_date(raw_date) if raw_date else None,
                    "time": _normalize_time(raw_time) if raw_time else None,
                })

            elif sid in ("SE", "GE", "IEA"):
                break

        if current_party:
            result["parties"].append(current_party)

        return result
