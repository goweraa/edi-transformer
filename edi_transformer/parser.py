from dataclasses import dataclass
from .errors import EDIParseError


@dataclass
class Envelope:
    sender_id: str
    receiver_id: str
    interchange_date: str
    interchange_time: str
    interchange_control_number: str
    functional_group: str
    application_sender: str
    application_receiver: str
    group_control_number: str
    transaction_type: str = ""


def _e(seg: list, idx: int, default: str = "") -> str:
    """Safely get element at index from a segment list."""
    try:
        val = seg[idx]
        return val.strip() if val else default
    except IndexError:
        return default


def tokenize(raw: str) -> tuple[list[list[str]], str]:
    """
    Tokenize a raw EDI string into a list of segments (each segment is a list of elements).
    Also returns the sub-element delimiter.

    The ISA segment is always exactly 106 characters, which lets us bootstrap
    delimiters without assuming defaults.
    """
    raw = raw.strip()
    if len(raw) < 106:
        raise EDIParseError(
            f"Input too short to be valid EDI (got {len(raw)} chars, need at least 106 for ISA segment)"
        )
    if not raw.startswith("ISA"):
        raise EDIParseError("EDI must begin with an ISA segment")

    element_sep = raw[3]     # character at index 3 (typically '*')
    sub_sep = raw[104]       # ISA element 16 sub-element delimiter (typically ':')
    seg_term = raw[105]      # segment terminator (typically '~')

    raw_segments = raw.split(seg_term)
    segments = []
    for raw_seg in raw_segments:
        raw_seg = raw_seg.strip()
        if raw_seg:
            segments.append(raw_seg.split(element_sep))

    return segments, sub_sep


def parse_envelope(segments: list[list[str]]) -> Envelope:
    """Extract ISA and GS metadata from the segment list."""
    isa = None
    gs = None

    for seg in segments:
        sid = seg[0]
        if sid == "ISA":
            isa = seg
        elif sid == "GS":
            gs = seg
        elif sid == "ST":
            break

    if isa is None:
        raise EDIParseError("No ISA segment found")
    if gs is None:
        raise EDIParseError("No GS segment found")

    # Normalize date: YYMMDD -> YYYY-MM-DD (2-digit year, assume 2000s)
    raw_date = _e(isa, 9)
    if len(raw_date) == 6:
        interchange_date = f"20{raw_date[:2]}-{raw_date[2:4]}-{raw_date[4:6]}"
    elif len(raw_date) == 8:
        interchange_date = f"{raw_date[:4]}-{raw_date[4:6]}-{raw_date[6:8]}"
    else:
        interchange_date = raw_date

    # Normalize time: HHMM -> HH:MM
    raw_time = _e(isa, 10)
    interchange_time = f"{raw_time[:2]}:{raw_time[2:4]}" if len(raw_time) >= 4 else raw_time

    return Envelope(
        sender_id=_e(isa, 6).strip(),
        receiver_id=_e(isa, 8).strip(),
        interchange_date=interchange_date,
        interchange_time=interchange_time,
        interchange_control_number=_e(isa, 13),
        functional_group=_e(gs, 1),
        application_sender=_e(gs, 2),
        application_receiver=_e(gs, 3),
        group_control_number=_e(gs, 6),
    )
