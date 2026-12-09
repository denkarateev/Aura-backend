"""
iiko Cloud API client — READ-only integration with api-ru.iiko.services.

Phase 1 goal: fetch organizations + terminal groups to validate an apiLogin key,
and receive raw webhook events for mapping later.

API docs: https://api-ru.iiko.services/api/0/#tag/Authorization
Auth: Bearer token obtained via POST /api/1/access_token (token TTL = 1 hour).
      We cache tokens in-process for 55 minutes to avoid re-auth per request.

Security: api_login is a secret — NEVER log it or return it in API responses.
"""
from __future__ import annotations

import logging
import time
from typing import Any, Dict, List, Optional

import httpx

logger = logging.getLogger(__name__)

_BASE_URL = "https://api-ru.iiko.services"
_TIMEOUT_SECONDS = 10.0

# In-memory token cache: api_login -> {"token": str, "expires_at": float}
# Keyed by api_login hash to avoid storing the secret directly in a dict key
# that might appear in debug dumps. We use the value as-is because the dict
# lives only in the process memory and is not serialised anywhere.
_token_cache: Dict[str, Dict[str, Any]] = {}
_TOKEN_TTL_SECONDS = 55 * 60  # 55 minutes (iiko token lives 1 hour)


class IikoApiError(Exception):
    """Raised when iiko Cloud API returns an error or is unreachable."""
    def __init__(self, message: str, status_code: Optional[int] = None):
        super().__init__(message)
        self.status_code = status_code


def _masked(api_login: str) -> str:
    """Return a safe representation for logging (first 4 chars + stars)."""
    if len(api_login) <= 4:
        return "****"
    return api_login[:4] + "****"


def get_access_token(api_login: str) -> str:
    """
    Return a valid Bearer token for the given apiLogin.

    Tokens are cached in-memory for 55 minutes so repeated calls within a
    single process don't re-auth on every request.

    Raises IikoApiError on network failure or non-2xx response.
    """
    now = time.monotonic()
    cached = _token_cache.get(api_login)
    if cached and cached["expires_at"] > now:
        return cached["token"]

    logger.info("iiko: obtaining access token for apiLogin=%s", _masked(api_login))

    try:
        with httpx.Client(base_url=_BASE_URL, timeout=_TIMEOUT_SECONDS) as client:
            resp = client.post(
                "/api/1/access_token",
                json={"apiLogin": api_login},
            )
    except httpx.HTTPError as exc:
        raise IikoApiError(f"iiko: network error during get_access_token: {exc}") from exc

    if resp.status_code != 200:
        raise IikoApiError(
            f"iiko: get_access_token returned HTTP {resp.status_code}",
            status_code=resp.status_code,
        )

    data = resp.json()
    token = data.get("token")
    if not token:
        raise IikoApiError("iiko: get_access_token response missing 'token' field")

    _token_cache[api_login] = {
        "token": token,
        "expires_at": now + _TOKEN_TTL_SECONDS,
    }
    logger.info("iiko: token obtained and cached for apiLogin=%s", _masked(api_login))
    return token


def invalidate_token(api_login: str) -> None:
    """Remove cached token (e.g. after a 401 response)."""
    _token_cache.pop(api_login, None)


def get_organizations(token: str) -> List[Dict[str, Any]]:
    """
    Fetch the list of organizations available to this token.

    POST /api/1/organizations
    Returns a list of dicts with at minimum: id, name, country, utcOffset.

    Raises IikoApiError on failure.
    """
    try:
        with httpx.Client(base_url=_BASE_URL, timeout=_TIMEOUT_SECONDS) as client:
            resp = client.post(
                "/api/1/organizations",
                json={"returnAdditionalInfo": False, "includeDisabled": False},
                headers={"Authorization": f"Bearer {token}"},
            )
    except httpx.HTTPError as exc:
        raise IikoApiError(f"iiko: network error during get_organizations: {exc}") from exc

    if resp.status_code != 200:
        raise IikoApiError(
            f"iiko: get_organizations returned HTTP {resp.status_code}",
            status_code=resp.status_code,
        )

    data = resp.json()
    organizations = data.get("organizations", [])
    logger.info("iiko: fetched %d organizations", len(organizations))
    return organizations


def get_terminal_groups(
    token: str,
    organization_ids: List[str],
) -> List[Dict[str, Any]]:
    """
    Fetch terminal groups for the given organization IDs.

    POST /api/1/terminal_groups
    Returns a list of terminal group objects.

    Raises IikoApiError on failure.
    """
    try:
        with httpx.Client(base_url=_BASE_URL, timeout=_TIMEOUT_SECONDS) as client:
            resp = client.post(
                "/api/1/terminal_groups",
                json={
                    "organizationIds": organization_ids,
                    "includeDisabled": False,
                },
                headers={"Authorization": f"Bearer {token}"},
            )
    except httpx.HTTPError as exc:
        raise IikoApiError(f"iiko: network error during get_terminal_groups: {exc}") from exc

    if resp.status_code != 200:
        raise IikoApiError(
            f"iiko: get_terminal_groups returned HTTP {resp.status_code}",
            status_code=resp.status_code,
        )

    data = resp.json()
    groups = data.get("terminalGroups", [])
    logger.info("iiko: fetched %d terminal groups", len(groups))
    return groups
