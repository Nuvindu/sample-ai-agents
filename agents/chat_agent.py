"""The chat agent the HHM Consulting portals share, and the portal itself.

Each chat agent's script names the agent, whom it works for, its sources and the questions the portal
suggests. This serves a page to chat on. Claude reads each message, asks the context engine through its
get_context tool as often as the message needs, and answers from what comes back. Claude knows the day
and whom it works for, which the engine doesn't, so it turns "this month" or "next Tuesday" into dates
before it asks.
"""

import argparse
import asyncio
import json
import sys
from dataclasses import dataclass
from datetime import date
from pathlib import Path

try:
    import anthropic
    import uvicorn
    from starlette.applications import Starlette
    from starlette.responses import FileResponse, JSONResponse, StreamingResponse
    from starlette.routing import Route
except ImportError:
    sys.exit("Install the Anthropic and MCP Python SDKs first: pip install mcp==2.3.0 anthropic")

from mcp_agent import TOOL, EngineError, ask, endpoint

MODEL = "claude-opus-5-5"
# Long enough for a reply that asks the engine several times and then writes its answer.
MAX_TOKENS = 64000
# The day the sample's records are as of; --today names another.
RECORDS_DATE = date(2026, 11, 27)
PAGE = Path(__file__).with_name("chat.html")
# Server-side fallback re-runs a declined request on the model Anthropic picks for its refusal category.
FALLBACK_BETA = "server-side-fallback-2026-07-01"

TOOLS = [{
    "name": TOOL,
    "description": (
        "Ask HHM Consulting's context engine one question. It returns an answer with the statements and "
        "evidence behind it, or the state insufficient_evidence when nothing you may read answers it. The "
        "engine doesn't know today's date or who is asking, so name dates and people in full."
    ),
    "eager_input_streaming": True,
    "input_schema": {
        "type": "object",
        "properties": {"query": {"type": "string", "description": "The question, complete on its own."}},
        "required": ["query"],
        "additionalProperties": False,
    },
}]

NOTES = """\
The portal asks the engine the same way the agent's question script does: CONTEXT_ENGINE_MCP_URL names
the endpoint, and the agent's token, or CONTEXT_ENGINE_API_KEY for an engine behind the API Platform
gateway, signs in. Claude needs credentials too: ANTHROPIC_API_KEY, or a profile from `ant auth login`.

Needs Python 3.11 or later, and the MCP and Anthropic Python SDKs: pip install mcp==2.3.0 anthropic
"""


@dataclass(frozen=True)
class ChatAgent:
    """One of the agents in AGENTS.md, as a chat agent."""

    name: str
    works_for: str
    # The environment variable that holds the agent's token.
    token_var: str
    sources: str
    # What the agent helps with, a sentence for its instructions.
    role: str
    # Questions the portal offers before the first message.
    suggestions: tuple[str, ...]
    # The agent script's docstring, shown by --help.
    doc: str


class Stopped(Exception):
    """Claude stopped without an answer to give."""


def spelled(day):
    return f"{day:%A, %B} {day.day}, {day.year}"


def instructions(agent, today):
    """The system prompt: fixed for the life of the portal, so every request can reuse its cache."""

    return f"""You are HHM Consulting's {agent.name}, working for {agent.works_for}. {agent.role}

Today is {spelled(today)}. All times are UTC.

You answer from HHM's context engine, through the {TOOL} tool, which reads {agent.sources}. The engine \
doesn't know today's date or who is asking, so make every query complete on its own: write dates in \
full ("November 2026", "January 18 to 29, 2027", "Tuesday, December 1, 2026") rather than "this month" \
or "next Tuesday", and names in full rather than "I", "me" or "my".

Split a question that needs facts from several places into focused queries, such as each consultant's \
clients and then those clients' payments, and send queries that don't depend on each other together. Do \
the arithmetic yourself from the evidence, and keep only what falls within the dates asked about. When \
the engine finds nothing, rephrase once; if it still finds nothing, say what you couldn't find.

Lead with the answer, then the names, figures and dates behind it, briefly. Use only what the engine \
returned, and say which sources it came from."""


def explain(error):
    """What to tell the person chatting when the Claude API fails."""

    if isinstance(error, anthropic.AuthenticationError):
        return "Claude didn't accept the credentials. Set ANTHROPIC_API_KEY, or run `ant auth login`, and restart the portal."
    if isinstance(error, anthropic.RateLimitError):
        return "Claude is rate limited just now. Try again in a minute."
    if isinstance(error, anthropic.APIStatusError):
        return f"Claude returned an error ({error.status_code}): {error.message}"
    if isinstance(error, anthropic.APIConnectionError):
        return "Can't reach the Claude API. Check the network, and try again."
    return f"Claude couldn't answer: {error}"


class Chat:
    """The portal's conversations, and the loop that answers each message."""

    def __init__(self, agent, engine, today, search):
        try:
            self.claude = anthropic.AsyncAnthropic()
        except anthropic.AnthropicError as error:
            sys.exit(f"Claude needs credentials: set ANTHROPIC_API_KEY, or run `ant auth login`. ({error})")
        self.system = instructions(agent, today)
        self.engine = engine
        self.search = search
        # Each conversation's messages, as the Claude API takes them; kept in memory only.
        self.conversations: dict[str, list] = {}
        self.locks: dict[str, asyncio.Lock] = {}

    async def reply(self, conversation, message):
        """Answer one message, yielding each step for the page as it happens."""

        history = self.conversations.setdefault(conversation, [])
        async with self.locks.setdefault(conversation, asyncio.Lock()):
            start = len(history)
            history.append({"role": "user", "content": message})
            try:
                async for step in self.turn(history):
                    yield step
            except (anthropic.AnthropicError, Stopped) as error:
                # Drop the unfinished turn, so the next message continues from a whole conversation.
                del history[start:]
                yield {"type": "error", "message": str(error) if isinstance(error, Stopped) else explain(error)}
            except BaseException:
                del history[start:]
                raise
            yield {"type": "done"}

    async def turn(self, history):
        """Run Claude until it answers, asking the engine each time it calls get_context."""

        retries = 0
        while True:
            try:
                async with self.claude.beta.messages.stream(
                    model=MODEL,
                    max_tokens=MAX_TOKENS,
                    system=self.system,
                    tools=TOOLS,
                    messages=history,
                    thinking={"type": "adaptive"},
                    output_config={"effort": "medium"},
                    cache_control={"type": "ephemeral"},
                    betas=[FALLBACK_BETA],
                    fallbacks="default",
                ) as stream:
                    async for event in stream:
                        if event.type == "text":
                            yield {"type": "text", "text": event.text}
                    response = await stream.get_final_message()
            except ValueError:
                # A tool input the SDK couldn't parse at all. It raised before the tool call was whole,
                # so there's no call to answer: ask again, twice at most.
                retries += 1
                if retries > 2:
                    raise Stopped("Claude's request to the engine came out garbled. Try asking again.")
                continue
            retries = 0
            if response.stop_reason == "refusal":
                raise Stopped("Claude declined to answer this.")
            calls = [block for block in response.content if block.type == "tool_use"]
            if calls and response.stop_reason == "max_tokens":
                raise Stopped("Claude ran out of room before it finished asking the engine. Try a narrower question.")
            history.append({"role": "assistant", "content": response.content})
            if not calls:
                return
            for call in calls:
                yield {"type": "query", "id": call.id, "query": query_of(call) or ""}
            tasks = [asyncio.create_task(self.call(call)) for call in calls]
            results = []
            try:
                for task in asyncio.as_completed(tasks):
                    result, step = await task
                    results.append(result)
                    yield step
            finally:
                for task in tasks:
                    task.cancel()
            # Every result in one message, so Claude keeps asking in parallel.
            history.append({"role": "user", "content": results})

    async def call(self, call):
        """Ask the engine one call's query: the tool_result for Claude, and the step for the page."""

        query = query_of(call)
        if query is None:
            content = json.dumps({"INVALID_JSON": json.dumps(call.input)})
            return ({"type": "tool_result", "tool_use_id": call.id, "is_error": True, "content": content},
                    {"type": "result", "id": call.id, "error": "Claude's query came out garbled, so it wasn't sent."})
        arguments = {"query": query}
        if self.search:
            arguments["search"] = self.search
        try:
            body = await ask(self.engine, arguments)
        except EngineError as error:
            return ({"type": "tool_result", "tool_use_id": call.id, "is_error": True, "content": str(error)},
                    {"type": "result", "id": call.id, "error": str(error)})
        return ({"type": "tool_result", "tool_use_id": call.id, "content": json.dumps(body)},
                {"type": "result", "id": call.id, "state": body["state"], "answer": body.get("answer") or "",
                 "search": body.get("search")})


def query_of(call):
    """The call's query, or None when its input isn't the shape the tool takes."""

    query = call.input.get("query") if isinstance(call.input, dict) else None
    return query.strip() if isinstance(query, str) and query.strip() else None


def portal(agent, chat, today):
    """The web app: the chat page, the agent's details, and the chat endpoint, which streams JSON lines."""

    async def page(request):
        return FileResponse(PAGE)

    async def about(request):
        return JSONResponse({
            "name": agent.name, "works_for": agent.works_for, "sources": agent.sources,
            "today": spelled(today), "suggestions": list(agent.suggestions), "engine": chat.engine.url,
        })

    async def message(request):
        body = await request.json()
        conversation, text = body.get("conversation"), body.get("message")
        if not (isinstance(conversation, str) and conversation and isinstance(text, str) and text.strip()):
            return JSONResponse({"error": "Send a conversation id and a message."}, status_code=400)

        async def lines():
            async for step in chat.reply(conversation, text.strip()):
                yield json.dumps(step) + "\n"

        return StreamingResponse(lines(), media_type="application/x-ndjson")

    return Starlette(routes=[
        Route("/", page),
        Route("/api/agent", about),
        Route("/api/chat", message, methods=["POST"]),
    ])


def main(agent):
    parser = argparse.ArgumentParser(description=agent.doc, epilog=NOTES,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--today", type=date.fromisoformat, default=RECORDS_DATE, metavar="YYYY-MM-DD",
                        help=f"the day the agent takes as today; {RECORDS_DATE}, the records' date, when left out")
    parser.add_argument("--search", choices=["deterministic", "agentic"],
                        help="the search every engine call runs; the engine's default when left out")
    parser.add_argument("--host", default="127.0.0.1", help="the address to serve the portal on")
    parser.add_argument("--port", type=int, default=8080, help="the port to serve the portal on")
    args = parser.parse_args()

    engine = endpoint(agent.token_var)
    chat = Chat(agent, engine, args.today, args.search)
    print(f"The {agent.name}'s portal: http://{args.host}:{args.port}/", flush=True)
    print(f"It asks {engine.url}, and takes today as {spelled(args.today)}. Ctrl+C stops it.", flush=True)
    uvicorn.run(portal(agent, chat, args.today), host=args.host, port=args.port, log_level="warning")
