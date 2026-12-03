"""The MCP client the HHM Consulting agents share.

Each agent's script names the agent, the variable that holds its token, and its questions in AGENTS.md.
This signs in, calls the engine's one tool, get_context, once a question, and prints the engine's
answer, the statements the caller may read, and the evidence they stand on. The chat agent in
chat_agent.py signs in the same way and asks through ask().
"""

import argparse
import asyncio
import json
import os
import sys
from dataclasses import dataclass

try:
    import httpx2
    from mcp.client.session import ClientSession
    from mcp.client.streamable_http import streamable_http_client
    from mcp.shared.exceptions import MCPError
except ImportError:
    sys.exit("Install the MCP Python SDK first: pip install mcp==2.3.0")

DEFAULT_URL = "http://127.0.0.1:8001/v1/mcp"
TOOL = "get_context"
# Long enough for an agentic search, which takes 40-90 s.
TIMEOUT = 180
EVIDENCE_CHARS = 240
REFUSALS = {401: "it doesn't accept {credential}", 403: "{credential} may not read this engine"}

# Shown under every agent's --help.
NOTES = """\
Agents use the engine's public port, 8001, which serves MCP at /v1/mcp; CONTEXT_ENGINE_MCP_URL names
another endpoint. Each agent's token is the one the engine's static token file gives it, with the
agent's one group, so the engine answers only from the sources with that group among their audiences.
Agentic search takes 40-90 s a question, and only on an engine that offers it.

An engine behind the API Platform gateway, such as one in WSO2 Cloud, takes an API key instead, sent as
X-API-Key. The gateway checks the key, and the engine answers every key holder as its one read-only API
caller, whose group is console-user rather than the agent's: it reads the sources with console-user
among their audiences.

    export CONTEXT_ENGINE_API_KEY=<the engine's API key>
    export CONTEXT_ENGINE_MCP_URL=https://<engine host>/v1/mcp

Needs Python 3.11 or later and the MCP Python SDK: pip install mcp==2.3.0, or run it with the engine's
own environment, engine/.venv/bin/python.
"""


@dataclass(frozen=True)
class Agent:
    """One of the agents in AGENTS.md."""

    name: str
    # The environment variable that holds the agent's token.
    token_var: str
    questions: tuple[str, ...]
    # The agent script's docstring, shown by --help.
    doc: str


def limit(value):
    n = int(value)
    if not 1 <= n <= 100:
        raise argparse.ArgumentTypeError("must be from 1 to 100")
    return n


def leaf(error):
    """The first error inside the task groups the MCP client raises through."""

    while isinstance(error, BaseExceptionGroup):
        error = error.exceptions[0]
    return error


def show(agent, question, body, details):
    """Print the engine's answer, and the statements and evidence it stands on when asked."""

    print(f"Q: {question}\n")
    if body["state"] == "insufficient_evidence":
        print(f"Nothing the {agent.name} may read answers this.")
        return
    if body["answer"]:
        print(body["answer"])
    else:
        print("The engine returned statements without an answer:")
    if details or not body["answer"]:
        print(f"\nStatements ({body['search']} search):")
        for s in body["statements"]:
            evidence = ", ".join(str(n) for n in s["evidence"])
            print(f"  {s['n']}. {s['subject']} -[{s['relation']}]-> {s['object']}  (evidence {evidence})")
        print("\nEvidence:")
        for e in body["evidence"]:
            text = " ".join(e["text"].split())
            if len(text) > EVIDENCE_CHARS:
                text = text[:EVIDENCE_CHARS - 1] + "…"
            print(f"  [{e['n']}] {text}")
    if body.get("agent", {}).get("outcome") == "exhausted":
        print("\nThe search agent ran out of steps, so the deterministic search's statements stand in.")


@dataclass(frozen=True)
class Engine:
    """Where the engine's MCP endpoint is, and how to sign in to it."""

    url: str
    headers: dict[str, str]
    # The environment variable the credential came from, named when the engine refuses it.
    credential: str


class EngineError(Exception):
    """The engine didn't answer: it couldn't be reached, refused the sign-in, or refused the call."""


def endpoint(token_var):
    """The engine to ask, from the environment; exits when no credential is set."""

    url = os.environ.get("CONTEXT_ENGINE_MCP_URL", "").strip() or DEFAULT_URL
    # The API key for an engine behind the gateway, or the agent's own token for one without it.
    key, token = (os.environ.get(name, "").strip() for name in ("CONTEXT_ENGINE_API_KEY", token_var))
    if key:
        return Engine(url, {"X-API-Key": key}, "CONTEXT_ENGINE_API_KEY")
    if token:
        return Engine(url, {"Authorization": "Bearer " + token}, token_var)
    sys.exit(f"Set {token_var}, or CONTEXT_ENGINE_API_KEY for an engine behind the API Platform gateway.")


def client(engine, refused):
    """An HTTP client that signs in to the engine, and adds the status of a refused sign-in to refused."""

    async def note_refusal(response):
        # The MCP client reports a refused sign-in only as an error response, without its status.
        if response.status_code in REFUSALS:
            refused.append(response.status_code)

    return httpx2.AsyncClient(headers=engine.headers, timeout=TIMEOUT, event_hooks={"response": [note_refusal]})


def failure(engine, error, refused):
    """What went wrong, from the first error the MCP client raised."""

    if isinstance(error, httpx2.TransportError):
        return f"Can't reach {engine.url}: {error!r}. Is the engine running?"
    if refused:
        reason = REFUSALS[refused[0]].format(credential=engine.credential)
        return f"{engine.url} refused the request ({refused[0]}): {reason}."
    return f"{engine.url} returned an error: {error}"


async def ask(engine, arguments):
    """Call get_context once, in a session of its own, and return its body; EngineError when it can't."""

    refused, message = [], None
    try:
        async with client(engine, refused) as http:
            async with streamable_http_client(engine.url, http_client=http) as (read, write):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    result = await session.call_tool(TOOL, arguments, read_timeout_seconds=TIMEOUT)
    except* (MCPError, httpx2.TransportError) as group:
        message = failure(engine, leaf(group), refused)
    if message:
        raise EngineError(message)
    if result.is_error:
        # An engine refusal, such as not_offered: its code, message and trace id.
        raise EngineError(result.content[0].text)
    return result.structured_content or json.loads(result.content[0].text)


async def run(agent, args, engine, refused):
    """Open one MCP session as the agent, then call get_context once a question."""

    failed = False
    async with client(engine, refused) as http:
        async with streamable_http_client(engine.url, http_client=http) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                if args.list_tools:
                    for tool in (await session.list_tools()).tools:
                        print(f"{tool.name}: {tool.description}\n")
                        print(json.dumps(tool.input_schema, indent=2))
                    return False
                for i, question in enumerate(args.questions or agent.questions):
                    arguments = {"query": question}
                    if args.search:
                        arguments["search"] = args.search
                    if args.limit:
                        arguments["limit"] = args.limit
                    result = await session.call_tool(TOOL, arguments, read_timeout_seconds=TIMEOUT)
                    if i:
                        print("\n" + "-" * 80 + "\n")
                    if result.is_error:
                        # An engine refusal, such as not_offered: its code, message and trace id.
                        print(f"Q: {question}\n\n{result.content[0].text}", file=sys.stderr)
                        failed = True
                        continue
                    body = result.structured_content or json.loads(result.content[0].text)
                    if args.json:
                        print(json.dumps(body, indent=2))
                    else:
                        show(agent, question, body, args.details)
    return failed


def main(agent):
    parser = argparse.ArgumentParser(description=agent.doc, epilog=NOTES,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("questions", nargs="*", help=f"questions to ask; the {agent.name}'s questions in AGENTS.md when left out")
    parser.add_argument("--search", choices=["deterministic", "agentic"], help="the search to run; the engine's default when left out")
    parser.add_argument("--limit", type=limit, metavar="1-100", help="statements a deterministic search returns")
    parser.add_argument("--details", action="store_true", help="also show the statements and evidence")
    parser.add_argument("--json", action="store_true", help="print the tool's JSON as it is")
    parser.add_argument("--list-tools", action="store_true", help="show the endpoint's tools and stop")
    args = parser.parse_args()

    engine = endpoint(agent.token_var)
    refused = []
    try:
        failed = asyncio.run(run(agent, args, engine, refused))
    except* (MCPError, httpx2.TransportError) as group:
        sys.exit(failure(engine, leaf(group), refused))
    sys.exit(1 if failed else 0)
