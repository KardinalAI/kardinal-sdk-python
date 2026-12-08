"""Kardinal Python SDK.

Using a coding agent? The docs page "Start here if you're an AI agent"
holds the modeling rules for a plan. That page lists the questions to ask
the business whose tours you plan before a plan is built, such as the break
rules and how strict the time windows are. The address
https://developers.kardinal.ai/getting-started/agent-modeling-checklist.md
returns its full text as plain Markdown.
"""

from __future__ import annotations

from types import TracebackType
from typing import TYPE_CHECKING, Optional, Type

from pydantic import BaseModel

from ._core.auth import EmptyApiKeyError, MissingApiKeyError, resolve_api_key
from ._core.errors import (
    KardinalAuthError,
    KardinalConnectionError,
    KardinalError,
    KardinalForbiddenError,
    KardinalLimitError,
    KardinalNotFoundError,
    KardinalOptimizationError,
    KardinalRateLimitError,
    KardinalServerError,
    KardinalTimeoutError,
    KardinalValidationError,
    UnknownFieldError,
    UnknownFieldWarning,
)
from ._core.pagination import Page
from ._core.transport import Transport

if TYPE_CHECKING:
    from .routing.plans import PlansAPI
    from .routing.solutions import SolutionsAPI

__all__ = [
    "Kardinal",
    "Page",
    "Whoami",
    "KardinalError",
    "KardinalAuthError",
    "KardinalLimitError",
    "KardinalForbiddenError",
    "KardinalValidationError",
    "UnknownFieldError",
    "UnknownFieldWarning",
    "KardinalNotFoundError",
    "KardinalRateLimitError",
    "KardinalServerError",
    "KardinalTimeoutError",
    "KardinalOptimizationError",
    "KardinalConnectionError",
    "MissingApiKeyError",
    "EmptyApiKeyError",
]


class Whoami(BaseModel):
    """The host and the agency that an API key resolves to."""

    baseUrl: str
    agencyId: Optional[str] = None


class _Routing:
    plans: "PlansAPI"
    solutions: "SolutionsAPI"

    def __init__(self, transport: Transport) -> None:
        # Imported here, not at module level: `kardinal.cli` is a submodule
        # of this package, so importing it for `--help` already runs this
        # file — keeping these lazy is what lets `--help` answer without
        # loading kardinal.routing.models or opening a connection.
        from .routing.plans import PlansAPI
        from .routing.solutions import SolutionsAPI

        self.plans = PlansAPI(transport)
        self.solutions = SolutionsAPI(transport, self.plans)


class Kardinal:
    """`Kardinal(api_key=None, base_url=None, timeout=30, max_retries=3)`

    `api_key` defaults to the `KARDINAL_API_KEY` environment variable.
    `base_url` defaults to `KARDINAL_BASE_URL`, then
    `https://app.kardinal.ai/api/v2`: sandbox and production share that host,
    and the API key determines which agency a call applies to.

    `timeout` (seconds) is each request's `httpx` timeout, applied to each
    phase (connect, read, write) separately. `max_retries` is how many times
    a read, `update()`, `delete()`, `start()` or `stop()` is retried after a
    network error, a 429 or a 5xx (`submit()` never is).

    Usable as a context manager, or call `close()` directly.
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        *,
        base_url: Optional[str] = None,
        timeout: float = 30,
        max_retries: int = 3,
    ) -> None:
        resolved_key = resolve_api_key(api_key)
        self._transport = Transport(
            api_key=resolved_key,
            base_url=base_url,
            timeout=timeout,
            max_retries=max_retries,
        )
        self.routing = _Routing(self._transport)

    def whoami(self) -> Whoami:
        """Reports the host this client calls and the agency its API key
        resolves to.

        It is free, because it makes one read of the plan list.
        It is retried like any read.
        At startup, compare `agencyId` with your own configuration. This
        catches a sandbox key where you expect a production one.
        """
        response = self._transport.request(
            "GET", "/plans", params={"page": 1, "itemsPerPage": 1, "archived": "excluded"}
        )
        return Whoami(baseUrl=self._transport.base_url, agencyId=response.get("agencyId"))

    def close(self) -> None:
        """Closes the underlying `httpx` connection pool. Idempotent; any
        request made afterwards raises `KardinalError` (`CLIENT_CLOSED`).
        """
        self._transport.close()

    def __enter__(self) -> "Kardinal":
        return self

    def __exit__(
        self,
        exc_type: Optional[Type[BaseException]],
        exc: Optional[BaseException],
        traceback: Optional[TracebackType],
    ) -> None:
        self.close()
