from .handler_204 import Handler204
from .handler_214 import Handler214
from .handler_990 import Handler990
from ..errors import UnsupportedTransactionError

HANDLER_REGISTRY = {
    "204": Handler204,
    "214": Handler214,
    "990": Handler990,
}


def get_handler(tx_type: str):
    if tx_type not in HANDLER_REGISTRY:
        raise UnsupportedTransactionError(
            f"Transaction type '{tx_type}' is not supported. Supported types: {', '.join(HANDLER_REGISTRY)}"
        )
    return HANDLER_REGISTRY[tx_type]()
