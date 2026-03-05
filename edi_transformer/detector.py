from .errors import UnknownTransactionError


def detect_transaction_type(segments: list[list[str]]) -> str:
    """
    Find the ST segment and return the transaction set identifier code.
    e.g. "204", "214", "990"
    """
    for seg in segments:
        if seg[0] == "ST":
            if len(seg) < 2 or not seg[1].strip():
                raise UnknownTransactionError("ST segment found but transaction type is empty")
            return seg[1].strip()

    raise UnknownTransactionError("No ST segment found in EDI input")
