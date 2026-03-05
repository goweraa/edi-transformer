from .base import BaseHandler
from ..parser import Envelope, _e
from ..constants import (
    N1_ROLE_LABELS,
    L11_QUALIFIER_LABELS,
    S5_STOP_TYPE_LABELS,
    G62_DATE_QUALIFIER_LABELS,
)


def _normalize_date(raw: str) -> str:
    raw = raw.strip()
    if len(raw) == 8:
        return f"{raw[:4]}-{raw[4:6]}-{raw[6:8]}"
    if len(raw) == 6:
        return f"20{raw[:2]}-{raw[2:4]}-{raw[4:6]}"
    return raw


def _normalize_time(raw: str) -> str:
    raw = raw.strip()
    if len(raw) >= 4:
        return f"{raw[:2]}:{raw[2:4]}"
    return raw


class Handler204(BaseHandler):
    """
    EDI 204 — Motor Carrier Load Tender.

    Key segments processed:
      B2   — Beginning Segment (SCAC, shipment ID, weight)
      B2A  — Set Purpose
      L11  — Reference Numbers
      G62  — Date/Time (header-level and stop-level)
      N1/N3/N4 — Header-level parties (Shipper, Carrier)
      S5   — Stop Off Details (begins a stop loop)
      OID  — Order Information Detail (within a stop)
    """

    def transform(self, segments: list[list[str]], envelope: Envelope, sub_sep: str) -> dict:
        envelope.transaction_type = "204"

        result = {
            "transaction_type": "204",
            "envelope": {
                "sender_id": envelope.sender_id,
                "receiver_id": envelope.receiver_id,
                "interchange_date": envelope.interchange_date,
                "interchange_time": envelope.interchange_time,
                "interchange_control_number": envelope.interchange_control_number,
                "functional_group": envelope.functional_group,
            },
            "shipment_id": None,
            "scac": None,
            "weight": None,
            "references": [],
            "header_parties": [],
            "stops": [],
            "header_dates": [],
        }

        # State machine: None = header, "stop" = inside an S5 loop
        mode = "header"
        current_party = None   # header-level party being built
        current_stop = None    # stop being built
        current_stop_party = None  # party inside a stop

        def flush_party():
            nonlocal current_party
            if current_party:
                result["header_parties"].append(current_party)
                current_party = None

        def flush_stop_party():
            nonlocal current_stop_party
            if current_stop_party and current_stop is not None:
                current_stop["parties"].append(current_stop_party)
                current_stop_party = None

        def flush_stop():
            nonlocal current_stop
            flush_stop_party()
            if current_stop is not None:
                result["stops"].append(current_stop)
                current_stop = None

        for seg in segments:
            sid = seg[0]

            if sid == "B2":
                result["scac"] = _e(seg, 2)
                result["shipment_id"] = _e(seg, 3)
                raw_weight = _e(seg, 6)
                result["weight"] = {
                    "value": int(raw_weight) if raw_weight.isdigit() else raw_weight,
                    "unit": "LB",
                } if raw_weight else None

            elif sid == "L11":
                qualifier = _e(seg, 2)
                ref = {
                    "qualifier": qualifier,
                    "label": L11_QUALIFIER_LABELS.get(qualifier, qualifier),
                    "value": _e(seg, 1),
                }
                if mode == "header":
                    result["references"].append(ref)
                elif current_stop is not None:
                    current_stop["references"].append(ref)

            elif sid == "G62":
                qualifier = _e(seg, 1)
                raw_date = _e(seg, 2)
                raw_time = _e(seg, 4)
                date_entry = {
                    "qualifier": qualifier,
                    "label": G62_DATE_QUALIFIER_LABELS.get(qualifier, qualifier),
                    "date": _normalize_date(raw_date) if raw_date else None,
                    "time": _normalize_time(raw_time) if raw_time else None,
                }
                if mode == "header":
                    result["header_dates"].append(date_entry)
                elif current_stop is not None:
                    current_stop["dates"].append(date_entry)

            elif sid == "N1":
                role_code = _e(seg, 1)
                party = {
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
                if mode == "header":
                    flush_party()
                    current_party = party
                elif current_stop is not None:
                    flush_stop_party()
                    current_stop_party = party

            elif sid == "N3":
                if mode == "header" and current_party:
                    current_party["address"] = _e(seg, 1)
                elif current_stop_party:
                    current_stop_party["address"] = _e(seg, 1)

            elif sid == "N4":
                target = current_stop_party if current_stop_party else (current_party if mode == "header" else None)
                if target:
                    target["city"] = _e(seg, 1)
                    target["state"] = _e(seg, 2)
                    target["zip"] = _e(seg, 3)
                    target["country"] = _e(seg, 4) or "US"

            elif sid == "S5":
                # New stop — flush previous context first
                flush_party()
                flush_stop()
                mode = "stop"
                type_code = _e(seg, 2)
                raw_weight = _e(seg, 3)
                current_stop = {
                    "sequence": int(_e(seg, 1)) if _e(seg, 1).isdigit() else _e(seg, 1),
                    "type_code": type_code,
                    "type_label": S5_STOP_TYPE_LABELS.get(type_code, type_code),
                    "weight": {
                        "value": int(raw_weight) if raw_weight.isdigit() else raw_weight,
                        "unit": _e(seg, 4) or "LB",
                    } if raw_weight else None,
                    "dates": [],
                    "references": [],
                    "parties": [],
                    "orders": [],
                }

            elif sid == "OID":
                if current_stop is not None:
                    raw_qty = _e(seg, 5)
                    raw_weight = _e(seg, 3)
                    current_stop["orders"].append({
                        "order_id": _e(seg, 1),
                        "weight": int(raw_weight) if raw_weight.isdigit() else raw_weight,
                        "weight_unit": _e(seg, 4) or "LB",
                        "quantity": int(raw_qty) if raw_qty.isdigit() else raw_qty,
                        "package_type": _e(seg, 6),
                        "description": _e(seg, 7),
                    })

            elif sid in ("SE", "GE", "IEA"):
                break

        flush_party()
        flush_stop()

        return result
