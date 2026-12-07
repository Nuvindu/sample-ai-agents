"""The context engine, reached over MCP: one session, the tools it offers, and questions to it.

The session is opened once and kept for every question, so a chat signs in once. The engine is
stateless and checks the credential on every request, so a revoked token stops the next call.

Engines speak one of two MCP contracts. The current one has get_context and get_answer, which take
`question` and return facts with the passages they come from. Engines from before it have get_context
alone, which takes `query`, answers too, and returns statements with numbered evidence. Questions go to
get_answer where the engine offers it, in the argument the tool's input schema names, and `Answer.read`
reads either result.
"""

import contextlib
import json
from dataclasses import dataclass

import httpx2
from mcp.client.session import ClientSession
from mcp.client.streamable_http import streamable_http_client
from mcp.shared.exceptions import MCPError

TOOL, ANSWER_TOOL = "get_context", "get_answer"
# Long enough for an agentic search, which takes 40-90 s.
TIMEOUT = 180
REFUSALS = {401: "the engine doesn't accept {credential}", 403: "{credential} may not read this engine"}


class EngineError(Exception):
    """The engine can't serve the agent; the message says why."""


@dataclass
class Answer:
    """The engine's answer in one shape, whichever contract it speaks."""

    state: str
    # Markdown; an [n] in it cites the nth fact. Empty when the engine wrote none.
    text: str
    # Each as "subject relation object".
    facts: list[str]
    # The passages the facts stand on, as (id, passage, record id).
    passages: list[tuple[str, str, str]]
    # The result as the engine sent it, for --json.
    body: dict

    @property
    def found(self):
        return self.state != "insufficient_evidence"

    @classmethod
    def read(cls, body):
        if "statements" in body:
            facts = body["statements"]
            passages = [(str(e["n"]), e["text"], "") for e in body.get("evidence", [])]
        else:
            facts = body.get("facts", [])
            passages = [(e["id"], e["passage"], e.get("recordId", "")) for e in body.get("evidence", [])]
        return cls(state=body["state"], text=body.get("answer") or "",
                   facts=[f"{f['subject']} {f['relation']} {f['object']}" for f in facts],
                   passages=passages, body=body)


class Engine:
    """An open MCP session with the engine: `async with Engine(settings) as engine`."""

    def __init__(self, settings):
        self.settings = settings
        # Statuses of refused requests: the MCP client reports a refused sign-in without its status.
        self.refused = []
        self.tools, self.server = [], ""

    async def __aenter__(self):
        self._stack = contextlib.AsyncExitStack()

        async def note_refusal(response):
            if response.status_code in REFUSALS:
                self.refused.append(response.status_code)

        try:
            http = await self._stack.enter_async_context(httpx2.AsyncClient(
                headers=self.settings.headers, timeout=TIMEOUT, event_hooks={"response": [note_refusal]}))
            read, write = await self._stack.enter_async_context(
                streamable_http_client(self.settings.mcp_url, http_client=http))
            self.session = await self._stack.enter_async_context(ClientSession(read, write))
            init = await self.session.initialize()
            self.server = f"{init.server_info.name} {init.server_info.version}".strip()
            self.tools = (await self.session.list_tools()).tools
            # The engine lists no tools to a caller who may not read it, rather than refusing the sign-in.
            if not self.tools:
                raise EngineError(f"{self.settings.mcp_url} offers {self.settings.credential} no tools: "
                                  "it may not read this engine.")
        except BaseException:
            # `async with` doesn't exit what a failed entry opened.
            await self._stack.aclose()
            raise
        return self

    async def __aexit__(self, *exc):
        return await self._stack.__aexit__(*exc)

    def refusal(self):
        """Why the engine refused the sign-in, when it did."""
        if self.refused:
            status = self.refused[0]
            return f"{self.settings.mcp_url} refused the request ({status}): " \
                   + REFUSALS[status].format(credential=self.settings.credential) + "."
        return None

    @property
    def tool(self):
        """The tool questions go to: get_answer, or get_context on an engine without it."""
        return ANSWER_TOOL if any(t.name == ANSWER_TOOL for t in self.tools) else TOOL

    @property
    def question_argument(self):
        """The argument the tool takes the question in: `question`, or `query` on an earlier engine."""
        tool = next((t for t in self.tools if t.name == self.tool), None)
        properties = (tool.input_schema or {}).get("properties", {}) if tool else {}
        return "query" if "query" in properties and "question" not in properties else "question"

    async def ask(self, question, search=None):
        """The engine's Answer and None, or None and the engine's refusal as text, such as a search it
        doesn't offer."""
        arguments = {self.question_argument: question, **({"search": search} if search else {})}
        try:
            result = await self.session.call_tool(self.tool, arguments, read_timeout_seconds=TIMEOUT)
        except MCPError as e:
            return None, f"{e}"
        if result.is_error:
            return None, result.content[0].text if result.content else "the tool failed"
        return Answer.read(result.structured_content or json.loads(result.content[0].text)), None
