from abc import ABC, abstractmethod


class IPdfPageCounter(ABC):
    @abstractmethod
    def count_pages(self, content: bytes) -> int:
        """Raise UnreadableFile if the PDF can't be opened."""
