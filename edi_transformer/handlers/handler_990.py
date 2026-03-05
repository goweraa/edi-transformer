from .base import BaseHandler
from ..parser import Envelope, _e
from ..constants import L11_QUALIFIER_LABELS, B1_ACTION_LABELS, S5_STOP_TYPE_LABELS


class Handler990(BaseHandler):
    """
    EDI 990 — Response to a Load Tender.

    Key segments processed:
      B1   — Beginning Segment (SCAC, tender reference, action code)
      L11  — Reference Numbers
      S5   — Conditionally accepted stops (partial accept)
    """

    def transform(self, segments: list[list[str]], envelope: Envelope, sub_sep: str) -> dict:
        envelope.transaction_type = "990"

        result = {
            "transaction_type": "990",
            "envelope": {
                "sender_id": envelope.sender_id,
                "receiver_id": envelope.receiver_id,
                "interchange_date": envelope.interchange_date,
                "interchange_time": envelope.interchange_time,
                "interchange_control_number": envelope.interchange_control_number,
                "functional_group": envelope.functional_group,
            },
            "response": None,
            "references": [],
            "stops": [],
        }

        for seg in segments:
            sid = seg[0]

            if sid == "B1":
                action_code = _e(seg, 4)
                result["response"] = {
                    "scac": _e(seg, 1),
                    "tender_reference": _e(seg, 2),
                    "action_code": action_code,
                    "action_label": B1_ACTION_LABELS.get(action_code, action_code),
                }

            elif sid == "L11":
                qualifier = _e(seg, 2)
                result["references"].append({
                    "qualifier": qualifier,
                    "label": L11_QUALIFIER_LABELS.get(qualifier, qualifier),
                    "value": _e(seg, 1),
                })

            elif sid == "S5":
                type_code = _e(seg, 2)
                result["stops"].append({
                    "sequence": int(_e(seg, 1)) if _e(seg, 1).isdigit() else _e(seg, 1),
                    "type_code": type_code,
                    "type_label": S5_STOP_TYPE_LABELS.get(type_code, type_code),
                })

            elif sid in ("SE", "GE", "IEA"):
                break

        return result
