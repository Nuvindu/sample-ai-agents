"""Chat with HHM Consulting's HR agent in a web portal.

The HR agent works for Anita Shah, HR Manager. An OpenAI model reads each message, asks the context engine
through its MCP endpoint as often as the message needs, and answers. It takes today as November 27, 2026, the
records' date, so "this month" is November 2026 and "next Tuesday" is December 1. See README.md.

    export CONTEXT_ENGINE_MCP_URL=<the engine's MCP endpoint>
    export CONTEXT_ENGINE_API_KEY=<the engine's API key>        # or HHM_HR_TOKEN, for a local engine
    export OPENAI_API_KEY=<an OpenAI API key>
    python3 hr-chat/app.py                                       # then open http://127.0.0.1:8090/
    python3 hr-chat/app.py --port 8091 --model gpt-5
"""

import argparse
import json
import socket
import sys
from datetime import date
from pathlib import Path

try:
    import uvicorn
    from starlette.applications import Starlette
    from starlette.responses import FileResponse, JSONResponse, StreamingResponse
    from starlette.routing import Route

    import agent
    from chat import MODEL, Chat
    from engine import endpoint
except ModuleNotFoundError as error:
    sys.exit(f"Install the requirements first: pip install -r hr-chat/requirements.txt ({error.name} is missing)")

PAGE = Path(__file__).with_name("index.html")
# 8080 is often taken already, by Docker or Rancher Desktop port forwards among others.
PORT = 8090

NOTES = """\
CONTEXT_ENGINE_MCP_URL names the engine's MCP endpoint; http://127.0.0.1:8001/v1/mcp when unset.
CONTEXT_ENGINE_API_KEY signs in to an engine behind the API Platform gateway, and HHM_HR_TOKEN to one
without it. OPENAI_API_KEY lets the model answer.
"""


def taken(host, port):
    """Whether something already answers on the port. macOS lets a second program listen on a port another
    holds on all addresses, and then the browser can reach either, so check before listening."""

    with socket.socket() as probe:
        probe.settimeout(0.5)
        return probe.connect_ex(("127.0.0.1" if host in ("", "0.0.0.0") else host, port)) == 0


def portal(chat, engine, today):
    """The web app: the chat page, the agent's details, and the chat endpoint, which streams JSON lines."""

    async def page(request):
        return FileResponse(PAGE)

    async def about(request):
        return JSONResponse({
            "name": agent.NAME, "works_for": agent.WORKS_FOR, "sources": agent.SOURCES,
            "today": agent.spelled(today), "suggestions": list(agent.SUGGESTIONS), "engine": engine.url,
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


def main():
    parser = argparse.ArgumentParser(description=__doc__, epilog=NOTES,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--today", type=date.fromisoformat, default=agent.RECORDS_DATE, metavar="YYYY-MM-DD",
                        help=f"the day the agent takes as today; {agent.RECORDS_DATE}, the records' date, when left out")
    parser.add_argument("--model", default=MODEL, help=f"the OpenAI model that answers; {MODEL} when left out")
    parser.add_argument("--search", choices=["deterministic", "agentic"],
                        help="the search every engine call runs; the engine's default when left out")
    parser.add_argument("--host", default="127.0.0.1", help="the address to serve the portal on")
    parser.add_argument("--port", type=int, default=PORT, help=f"the port to serve the portal on; {PORT} when left out")
    args = parser.parse_args()

    if taken(args.host, args.port):
        sys.exit(f"Another program already answers on port {args.port}. Pick a free one: hr-chat/run.sh --port {args.port + 1}")
    engine = endpoint()
    chat = Chat(engine, args.today, args.search, args.model)
    print(f"The {agent.NAME}'s portal: http://{args.host}:{args.port}/", flush=True)
    print(f"{args.model} answers, asking {engine.url}, and takes today as {agent.spelled(args.today)}. "
          "Ctrl+C stops it.", flush=True)
    uvicorn.run(portal(chat, engine, args.today), host=args.host, port=args.port, log_level="warning")


if __name__ == "__main__":
    main()
