"""The context engine, reached over MCP: one session, the tools it offers, and calls to them.

The session is opened once and kept for every question, so a chat signs in once. The engine is
stateless and checks the credential on every request, so a revoked token stops the next call.

Engines speak one of two MCP contracts. The current one has get_context and get_answer, which take
`question` and return facts with the passages they come from. Engines from before it have get_context
alone, which takes `query` and returns statements, numbered evidence and the engine's answer. The
tool's own input schema says which question argument to send, and `normalize` reads either result.
"""

import contextlib
import json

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


class Engine:
    """An open MCP session with the engine: `async with Engine(settings) as engine`."""

    def __init__(self, settings):
        self.settings = settings
        # Statuses of refused requests: the MCP client reports a refused sign-in without its status.
        self.refused = []
        self.tools, self.instructions, self.server = [], "", ""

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
            self.instructions = init.instructions or ""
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

    def offers(self, name):
        return any(t.name == name for t in self.tools)

    def question_argument(self, name):
        """The argument a tool takes the question in: `question`, or `query` on an earlier engine."""
        tool = next((t for t in self.tools if t.name == name), None)
        properties = (tool.input_schema or {}).get("properties", {}) if tool else {}
        return "query" if "query" in properties and "question" not in properties else "question"

    def arguments(self, name, question, search=None):
        return {self.question_argument(name): question, **({"search": search} if search else {})}

    async def call(self, name, arguments):
        """Call a tool: its result, or the engine's refusal as text, such as a search it doesn't offer or
        arguments outside the tool's schema, which the caller can correct and send again."""
        try:
            result = await self.session.call_tool(name, arguments, read_timeout_seconds=TIMEOUT)
        except MCPError as e:
            # A tool the engine doesn't offer.
            return None, f"{e}"
        if result.is_error:
            return None, result.content[0].text if result.content else "the tool failed"
        return result.structured_content or json.loads(result.content[0].text), None


def normalize(body):
    """A get_context or get_answer result in one shape, whichever contract the engine speaks:
    {"state", "answer", "facts", "evidence"}, each fact a subject, relation and object with the ids of its
    evidence, how the engine reached it and its description, and each piece of evidence an id, a passage
    and its record."""
    if "statements" in body:
        facts = [{"subject": s["subject"], "relation": s["relation"], "object": s["object"],
                  "evidence": [str(n) for n in s.get("evidence", [])], "via": None, "description": s.get("description")}
                 for s in body["statements"]]
        evidence = [{"id": str(e["n"]), "passage": e["text"], "record": ""} for e in body.get("evidence", [])]
    else:
        facts = [{"subject": f["subject"], "relation": f["relation"], "object": f["object"],
                  "evidence": list(f.get("evidenceIds", [])), "via": f.get("linkedThrough"), "description": f.get("description")}
                 for f in body.get("facts", [])]
        evidence = [{"id": e["id"], "passage": e["passage"], "record": e.get("recordId", "")} for e in body.get("evidence", [])]
    return {"state": body["state"], "answer": body.get("answer"), "facts": facts, "evidence": evidence}
