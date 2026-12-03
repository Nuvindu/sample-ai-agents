"""How the HR agent answers a message: Claude, with the context engine's get_context as its one tool.

Claude reads the conversation, asks the engine as often as the message needs, and answers. Each step is
yielded as it happens, so the page can show the queries going out and the answer as it's written:

    {"type": "query", "id": ..., "query": ...}       a query sent to the engine
    {"type": "result", "id": ..., "state": ..., "answer": ..., "search": ...}  or with "error" instead
    {"type": "text", "text": ...}                    a piece of the answer
    {"type": "error", "message": ...}                the message couldn't be answered
    {"type": "done"}                                 the end of the reply
"""

import asyncio
import json
import sys

import anthropic

import agent
from engine import TOOL, EngineError, ask

MODEL = "claude-opus-5-5"
# How hard Claude thinks before each step: low, medium, high, xhigh or max.
EFFORT = "medium"
# Long enough for a reply that asks the engine several times and then writes its answer.
MAX_TOKENS = 64000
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


class Stopped(Exception):
    """Claude stopped without an answer to give."""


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


def query_of(call):
    """The call's query, or None when its input isn't the shape the tool takes."""

    query = call.input.get("query") if isinstance(call.input, dict) else None
    return query.strip() if isinstance(query, str) and query.strip() else None


class Chat:
    """The portal's conversations, and the loop that answers each message."""

    def __init__(self, engine, today, search):
        try:
            self.claude = anthropic.AsyncAnthropic()
        except anthropic.AnthropicError as error:
            sys.exit(f"Claude needs credentials: set ANTHROPIC_API_KEY, or run `ant auth login`. ({error})")
        self.system = agent.instructions(today, TOOL)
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
                    output_config={"effort": EFFORT},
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
