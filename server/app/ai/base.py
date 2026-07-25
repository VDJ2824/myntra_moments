from __future__ import annotations

from abc import ABC, abstractmethod

from app.ai.schemas import AICandidateScoreRequest, AIMomentBriefRequest


class AIProviderBase(ABC):
    provider_name = "base"

    @abstractmethod
    async def extract_preferences(self, text: str, timezone: str) -> str:
        raise NotImplementedError

    @abstractmethod
    async def score_candidates(self, payload: AICandidateScoreRequest) -> str:
        raise NotImplementedError

    @abstractmethod
    async def compose_moment_brief(self, payload: AIMomentBriefRequest) -> str:
        raise NotImplementedError
