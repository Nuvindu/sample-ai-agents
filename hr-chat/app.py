"""Ask HHM Consulting's context engine questions in a web page, as the HR agent.

Each question goes straight to the engine's get_context tool, through its MCP endpoint, and the page shows
the engine's answer. The engine doesn't know today's date, so name dates in full: "November 2026" rather
than "this month". See README.md.

    hr-chat/run.sh                                  # then open http://127.0.0.1:8090/
    hr-chat/run.sh --search agentic --port 8091
"""

import argparse
import socket
import sys
from pathlib import Path

try:
    import uvicorn
    from starlette.applications import Starlette
    from starlette.responses import FileResponse, JSONResponse
    from starlette.routing import Route

    from engine import EngineError, ask, endpoint
except ModuleNotFoundError as error:
    sys.exit(f"Install the requirements first: pip install -r hr-chat/requirements.txt ({error.name} is missing)")

NAME = "HR agent"
WORKS_FOR = "Anita Shah, HR Manager"
SOURCES = "SAP SuccessFactors, Salesforce and PostgreSQL"
# Offered before the first question: the HR questions in ../AGENTS.md, and one more.
SUGGESTIONS = (
    "Ahead of the monthly performance review, which consultant had the strongest month in November 2026?",
    "Daniel Okafor has asked for two weeks' leave from January 18, 2027. Which clients would need cover?",
    "Is the workload spread fairly across the consultants, or is anyone overloaded?",
    "Which clients does Sara Lindgren look after?",
)

PAGE = Path(__file__).with_name("index.html")
# 8080 is often taken already, by Docker or Rancher Desktop port forwards among others.
PORT = 8090

NOTES = """\
CONTEXT_ENGINE_MCP_URL names the engine's MCP endpoint; the admin app's when unset. CONTEXT_ENGINE_API_KEY
signs in to it, and HHM_HR_TOKEN to a local engine. run.sh reads both from hr-chat/.env.
"""


def taken(host, port):
    """Whether something already answers on the port. macOS lets a second program listen on a port another
    holds on all addresses, and then the browser can reach either, so check before listening."""

    with socket.socket() as probe:
        probe.settimeout(0.5)
        return probe.connect_ex(("127.0.0.1" if host in ("", "0.0.0.0") else host, port)) == 0


def portal(engine, search):
    """The web app: the page, the agent's details, and the endpoint that asks the engine one question."""

    async def page(request):
        return FileResponse(PAGE)

    async def about(request):
        return JSONResponse({"name": NAME, "works_for": WORKS_FOR, "sources": SOURCES,
                             "suggestions": list(SUGGESTIONS), "engine": engine.url})

    async def question(request):
        body = await request.json()
        text = body.get("question")
        if not isinstance(text, str) or not text.strip():
            return JSONResponse({"error": "Send a question."}, status_code=400)
        arguments = {"query": text.strip()}
        if search:
            arguments["search"] = search
        try:
            answer = await ask(engine, arguments)
        except EngineError as error:
            return JSONResponse({"error": str(error)})
        return JSONResponse({"state": answer["state"], "answer": answer.get("answer") or ""})

    return Starlette(routes=[
        Route("/", page),
        Route("/api/agent", about),
        Route("/api/ask", question, methods=["POST"]),
    ])


def main():
    parser = argparse.ArgumentParser(description=__doc__, epilog=NOTES,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--search", choices=["deterministic", "agentic"],
                        help="the search the engine runs; its default when left out")
    parser.add_argument("--host", default="127.0.0.1", help="the address to serve the page on")
    parser.add_argument("--port", type=int, default=PORT, help=f"the port to serve the page on; {PORT} when left out")
    args = parser.parse_args()

    if taken(args.host, args.port):
        sys.exit(f"Another program already answers on port {args.port}. Pick a free one: hr-chat/run.sh --port {args.port + 1}")
    engine = endpoint()
    print(f"The {NAME}'s chat: http://{args.host}:{args.port}/", flush=True)
    print(f"It asks {engine.url}. Ctrl+C stops it.", flush=True)
    uvicorn.run(portal(engine, args.search), host=args.host, port=args.port, log_level="warning")


if __name__ == "__main__":
    main()
