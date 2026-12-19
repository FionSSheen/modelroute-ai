
from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class ProviderResponse:
    model: str
    response: str
    input_tokens: int
    output_tokens: int
    latency_ms: float
    estimated_cost: float
    truncated: bool = False


class BaseProvider(ABC):

    @abstractmethod
    def generate(self, prompt: str) -> ProviderResponse:
        pass
  