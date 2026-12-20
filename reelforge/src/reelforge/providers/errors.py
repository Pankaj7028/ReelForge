from __future__ import annotations


class ProviderError(Exception):
    def __init__(self, provider: str, message: str, retriable: bool = False, status: int | None = None) -> None:
        super().__init__(f"[{provider}] {message}")
        self.provider = provider
        self.retriable = retriable
        self.status = status


class NotConfigured(ProviderError):
    def __init__(self, provider: str, what: str = "API key missing") -> None:
        super().__init__(provider, what, retriable=False)


class AllProvidersFailed(Exception):
    pass


RETRIABLE_STATUS = {408, 409, 425, 429, 500, 502, 503, 504}
