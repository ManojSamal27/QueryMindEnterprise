
from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class LLMResponse:

    text: str
    model: str
    provider: str
    input_tokens: int = 0
    output_tokens: int = 0
    total_tokens: int = 0


class BaseLLMProvider(ABC):

    @abstractmethod
    def generate(self, prompt: str) -> LLMResponse:

        pass
