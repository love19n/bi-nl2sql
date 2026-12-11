from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class ModelRoute:
    model_id: str
    capability: str
    weight: int = 100
    max_tokens: int = 4096
    timeout_seconds: int = 30


@dataclass
class TokenBudget:
    prompt_tokens: int = 0
    completion_tokens: int = 0
    limit: int = 20000

    def consume(self, prompt: int, completion: int) -> None:
        self.prompt_tokens += prompt
        self.completion_tokens += completion
        if self.total > self.limit:
            raise RuntimeError("Token 预算超限")

    @property
    def total(self) -> int:
        return self.prompt_tokens + self.completion_tokens


class LLMGateway:
    """Model routing, fallback, token budget and prompt cache."""

    def __init__(self, routes: list[ModelRoute]) -> None:
        self.routes = routes

    def select(self, capability: str, prefer: str | None = None) -> ModelRoute:
        candidates = [route for route in self.routes if route.capability == capability]
        if prefer:
            candidates.sort(key=lambda route: 0 if route.model_id == prefer else 1)
        if not candidates:
            raise RuntimeError(f"没有可用模型: {capability}")
        return candidates[0]

    async def complete(self, capability: str, prompt: str, budget: TokenBudget) -> str:
        route = self.select(capability)
        # Wire vLLM / OpenAI-compatible client here.
        budget.consume(len(prompt) // 2, 0)
        raise NotImplementedError(f"wire model call here: {route.model_id}")