from abc import ABC, abstractmethod

from src.schema.console.console import ConsoleInput, ConsoleBatchResult

class Console(ABC):
    @abstractmethod
    def _init_console(self, console_input: ConsoleInput) -> ConsoleBatchResult:
        pass

    @abstractmethod
    def run(self, console_input: ConsoleInput) -> ConsoleBatchResult:
        pass

    @abstractmethod
    def close(self) -> None:
        pass
