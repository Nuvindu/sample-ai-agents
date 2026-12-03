"""The HR chat's line to HHM Consulting's context engine: its MCP endpoint, and the get_context tool.

The endpoint and the credential come from the environment: CONTEXT_ENGINE_MCP_URL names the endpoint, the
admin app's when unset, and CONTEXT_ENGINE_API_KEY, for an engine behind the API Platform gateway, or
HHM_HR_TOKEN, the HR agent's own token, signs in.
"""

import json
import os
import sys
from dataclasses import dataclass

import httpx2
from mcp.client.session import ClientSession
from mcp.client.streamable_http import streamable_http_client
from mcp.shared.exceptions import MCPError

DEFAULT_URL = "https://admin.apps.52-2-192-76.nip.io/v1/mcp"
TOKEN_VAR = "HHM_HR_TOKEN"
TOOL = "get_context"
# Long enough for an agentic search, which takes 40-90 s.
TIMEOUT = 180
REFUSALS = {401: "it doesn't accept {credential}", 403: "{credential} may not read this engine"}
# The most of an error reply's text to show when it doesn't name a reason.
REASON_CHARS = 300


@dataclass(frozen=True)
class Engine:
    """Where the engine's MCP endpoint is, and how to sign in to it."""

    url: str
    headers: dict[str, str]
    # The environment variable the credential came from, named when the engine refuses it.
    credential: str


class EngineError(Exception):
    """The engine didn't answer: it couldn't be reached, refused the sign-in, or refused the call."""


def endpoint():
    """The engine to ask, from the environment; exits when no credential is set."""

    url = os.environ.get("CONTEXT_ENGINE_MCP_URL", "").strip() or DEFAULT_URL
    # The API key for an engine behind the gateway, or the HR agent's own token for one without it.
    key, token = (os.environ.get(name, "").strip() for name in ("CONTEXT_ENGINE_API_KEY", TOKEN_VAR))
    if key:
        return Engine(url, {"X-API-Key": key}, "CONTEXT_ENGINE_API_KEY")
    if token:
        return Engine(url, {"Authorization": "Bearer " + token}, TOKEN_VAR)
    sys.exit(f"Set CONTEXT_ENGINE_API_KEY in hr-chat/.env: make one on the API tab of the admin app, "
             f"{url.removesuffix('/v1/mcp')}/. For a local engine, set {TOKEN_VAR} instead.")


def reason(response):
    """Why the server refused, from its reply: the detail or error message of a JSON body, or its text."""

    try:
        body = response.json()
    except ValueError:
        return response.text.strip()[:REASON_CHARS]
    if isinstance(body, dict):
        error = body.get("error")
        for value in (body.get("detail"), error.get("message") if isinstance(error, dict) else error):
            if isinstance(value, str) and value.strip():
                return value.strip()
    return json.dumps(body)[:REASON_CHARS]


def leaf(error):
    """The first error inside the task groups the MCP client raises through."""

    while isinstance(error, BaseExceptionGroup):
        error = error.exceptions[0]
    return error


async def ask(engine, arguments):
    """Call get_context once, in a session of its own, and return its body; EngineError when it can't."""

    refused = []

    async def note_refusal(response):
        # The MCP client reports a refused request only as "Server returned an error response", without
        # its status or reason, such as the daily limit's 429, so keep both.
        if response.status_code >= 400:
            await response.aread()
            refused.append((response.status_code, reason(response)))

    message = None
    try:
        async with httpx2.AsyncClient(headers=engine.headers, timeout=TIMEOUT,
                                      event_hooks={"response": [note_refusal]}) as http:
            async with streamable_http_client(engine.url, http_client=http) as (read, write):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    result = await session.call_tool(TOOL, arguments, read_timeout_seconds=TIMEOUT)
    except* (MCPError, httpx2.TransportError) as group:
        error = leaf(group)
        if isinstance(error, httpx2.TransportError):
            message = f"Can't reach {engine.url}: {error!r}. Is the engine running?"
        elif refused:
            status, why = refused[0]
            parts = [REFUSALS[status].format(credential=engine.credential)] if status in REFUSALS else []
            parts += [why] if why else []
            message = f"{engine.url} refused the request ({status})" + (": " + ". ".join(parts) if parts else ".")
        else:
            message = f"{engine.url} returned an error: {error}"
    if message:
        raise EngineError(message)
    if result.is_error:
        # An engine refusal, such as not_offered: its code, message and trace id.
        raise EngineError(result.content[0].text)
    return result.structured_content or json.loads(result.content[0].text)
