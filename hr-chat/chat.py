"""How the HR agent answers a message: an OpenAI model, with the context engine's get_context as its one tool.

The model reads the conversation, asks the engine as often as the message needs, and answers. Each step is
yielded as it happens, so the page can show a status while the agent works and the answer as it's written:

    {"type": "query", "id": ..., "query": ...}       a query sent to the engine
    {"type": "result", "id": ..., "state": ..., "answer": ..., "search": ...}  or with "error" instead
    {"type": "text", "text": ...}                    a piece of the answer
    {"type": "error", "message": ...}                the message couldn't be answered
    {"type": "done"}                                 the end of the reply
"""

import asyncio
import json
import sys

import openai

import agent
from engine import TOOL, EngineError, ask

# The model that reads each message and answers; --model names another.
MODEL = "gpt-5-mini"
# The events that carry the answer's text: the answer itself, or the model's refusal to give one.
TEXT_EVENTS = ("response.output_text.delta", "response.refusal.delta")
# The events that end a response, whether it finished or not.
END_EVENTS = ("response.completed", "response.incomplete", "response.failed")

TOOLS = [{
    "type": "function",
    "name": TOOL,
    "description": (
        "Ask HHM Consulting's context engine one question. It returns an answer with the statements and "
        "evidence behind it, or the state insufficient_evidence when nothing you may read answers it. The "
        "engine doesn't know today's date or who is asking, so name dates and people in full."
    ),
    "parameters": {
        "type": "object",
        "properties": {"query": {"type": "string", "description": "The question, complete on its own."}},
        "required": ["query"],
        "additionalProperties": False,
    },
    "strict": True,
}]


class Stopped(Exception):
    """The model stopped without an answer to give."""


def explain(error):
    """What to tell the person chatting when the OpenAI API fails."""

    if isinstance(error, openai.AuthenticationError):
        return "OpenAI didn't accept the API key. Check OPENAI_API_KEY, and restart the portal."
    if isinstance(error, openai.RateLimitError):
        return f"OpenAI is limiting requests just now: {error.message}"
    if isinstance(error, openai.APIStatusError):
        return f"OpenAI returned an error ({error.status_code}): {error.message}"
    if isinstance(error, openai.APIConnectionError):
        return "Can't reach the OpenAI API. Check the network, and try again."
    return f"The model couldn't answer: {error}"


def query_of(call):
    """The call's query, or None when its arguments aren't the shape the tool takes."""

    try:
        arguments = json.loads(call.arguments)
    except ValueError:
        return None
    query = arguments.get("query") if isinstance(arguments, dict) else None
    return query.strip() if isinstance(query, str) and query.strip() else None


class Chat:
    """The portal's conversations, and the loop that answers each message."""

    def __init__(self, engine, today, search, model):
        try:
            self.client = openai.AsyncOpenAI()
        except openai.OpenAIError as error:
            sys.exit(f"The chat needs an OpenAI API key: set OPENAI_API_KEY. ({error})")
        self.instructions = agent.instructions(today, TOOL)
        self.engine = engine
        self.search = search
        self.model = model
        # Each conversation's last finished response. OpenAI keeps the conversation, and each message
        # continues from that response, so a message that fails leaves the conversation where it was.
        self.last: dict[str, str] = {}
        self.locks: dict[str, asyncio.Lock] = {}

    async def reply(self, conversation, message):
        """Answer one message, yielding each step for the page as it happens."""

        async with self.locks.setdefault(conversation, asyncio.Lock()):
            try:
                async for step in self.turn(conversation, message):
                    yield step
            except (openai.OpenAIError, Stopped) as error:
                yield {"type": "error", "message": str(error) if isinstance(error, Stopped) else explain(error)}
            yield {"type": "done"}

    async def turn(self, conversation, message):
        """Run the model until it answers, asking the engine each time it calls get_context."""

        previous = self.last.get(conversation)
        items = [{"role": "user", "content": message}]
        while True:
            response = None
            async with self.client.responses.stream(
                model=self.model,
                instructions=self.instructions,
                input=items,
                tools=TOOLS,
                **({"previous_response_id": previous} if previous else {}),
            ) as stream:
                async for event in stream:
                    if event.type in TEXT_EVENTS:
                        yield {"type": "text", "text": event.delta}
                    elif event.type in END_EVENTS:
                        response = event.response
            if response is None:
                raise Stopped("The model's reply ended early. Try asking again.")
            if response.status != "completed":
                reason = (response.incomplete_details and response.incomplete_details.reason) or \
                         (response.error and response.error.message) or response.status
                raise Stopped(f"The model stopped before it finished ({reason}). Try a narrower question.")
            previous = response.id
            calls = [item for item in response.output if item.type == "function_call"]
            if not calls:
                self.last[conversation] = previous
                return
            for call in calls:
                yield {"type": "query", "id": call.call_id, "query": query_of(call) or ""}
            tasks = [asyncio.create_task(self.call(call)) for call in calls]
            items = []
            try:
                for task in asyncio.as_completed(tasks):
                    output, step = await task
                    items.append(output)
                    yield step
            finally:
                for task in tasks:
                    task.cancel()

    async def call(self, call):
        """Ask the engine one call's query: the output for the model, and the step for the page."""

        query = query_of(call)
        if query is None:
            return ({"type": "function_call_output", "call_id": call.call_id,
                     "output": json.dumps({"error": "The arguments weren't JSON with a query; send the call again."})},
                    {"type": "result", "id": call.call_id, "error": "The model's query came out garbled, so it wasn't sent."})
        arguments = {"query": query}
        if self.search:
            arguments["search"] = self.search
        try:
            body = await ask(self.engine, arguments)
        except EngineError as error:
            return ({"type": "function_call_output", "call_id": call.call_id, "output": json.dumps({"error": str(error)})},
                    {"type": "result", "id": call.call_id, "error": str(error)})
        return ({"type": "function_call_output", "call_id": call.call_id, "output": json.dumps(body)},
                {"type": "result", "id": call.call_id, "state": body["state"], "answer": body.get("answer") or "",
                 "search": body.get("search")})
