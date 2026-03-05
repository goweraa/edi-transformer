from abc import ABC, abstractmethod
from ..parser import Envelope


class BaseHandler(ABC):
    @abstractmethod
    def transform(
        self,
        segments: list[list[str]],
        envelope: Envelope,
        sub_sep: str,
    ) -> dict:
        """Transform a list of EDI segments into a structured dict."""
        ...
