class EDITransformerError(Exception):
    """Base exception for all edi-transformer errors."""


class EDIParseError(EDITransformerError):
    """Raised when raw EDI cannot be tokenized or is structurally invalid."""


class UnknownTransactionError(EDIParseError):
    """Raised when no ST segment is found."""


class UnsupportedTransactionError(EDITransformerError):
    """Raised when the ST transaction type has no registered handler."""


class MissingRequiredSegmentError(EDIParseError):
    """Raised when a segment required for the transaction type is absent."""
