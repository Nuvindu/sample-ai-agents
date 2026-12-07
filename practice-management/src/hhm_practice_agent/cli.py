"""hhm-practice: HHM Consulting's Practice Management agent on the command line.

    hhm-practice check                                   # the config and the engine sign-in
    hhm-practice ask "How much have clients paid us in November 2026?"
    hhm-practice chat                                    # one question after another

Each command calls the engine's MCP endpoint and prints the engine's own answer, with the facts and
passages it stands on: only the engine credential is needed. The engine isn't told today's date, so
each question has to name its dates in full, such as "in November 2026".

Exit codes: 0 done, 1 failed, 2 a setting is missing or wrong, 3 the engine refused the credential,
130 interrupted.
"""

import argparse
import asyncio
import atexit
import contextlib
import json
import os
import re
import sys
import time
from pathlib import Path

import httpx2
from mcp.shared.exceptions import MCPError

from . import __version__
from .config import ConfigError, load
from .engine import Engine, EngineError
from .render import Output

CHAT_HELP = """\
  /sources   show the passages behind the last answer
  /exit      leave (or Ctrl-D)"""

NOTHING = "Nothing the Practice Management agent may read answers this."
NO_ANSWER = "The engine found facts but wrote no answer; leave out --short to see them."
# A citation: [1], [1][2] or [1, 2]. --short drops them, since it shows nothing they point to.
CITATION = re.compile(r"\s*\[\d+(?:,\s*\d+)*\]")


# Where answers go: replaced in main once the command line says whether to render them.
out = Output(plain=True)


def fail(message, code):
    print(f"hhm-practice: {message}", file=sys.stderr)
    raise SystemExit(code)


def clip(text, limit):
    text = " ".join(text.split())
    return text if len(text) <= limit else text[:limit - 1] + "…"


# ---- The engine's answer ---------------------------------------------------------------------------------

async def ask_engine(engine, question, args):
    """Engine.ask, with the search shown on stderr as it runs, unless --quiet, --short or --json."""
    quiet = args.quiet or args.short or getattr(args, "json", False)
    show = (lambda text: None) if quiet else out.status
    mode = args.search or "deterministic"
    show(f"  ↳ searching ({mode}): {question}")
    started = time.monotonic()
    answer, refusal = await engine.ask(question, args.search)
    seconds = time.monotonic() - started
    if refusal:
        show(f"    refused: {refusal}")
    elif not answer.found:
        show(f"    nothing found ({seconds:.1f} s)")
    else:
        facts = len(answer.facts)
        show(f"    {facts} fact{'' if facts == 1 else 's'}, {mode} search, {seconds:.1f} s")
    return answer, refusal


def answer_text(answer, short):
    """The engine's answer, as Markdown; short, without its citations."""
    if not answer.found:
        return NOTHING
    if not answer.text:
        return NO_ANSWER if short else ""
    return CITATION.sub("", answer.text).strip() if short else answer.text


def show_answer(answer, short):
    """The engine's answer, then the facts it stands on, as an [n] in the answer cites the nth, and their
    passages. Short, the answer alone."""
    if text := answer_text(answer, short):
        out.markdown(text)
    if short or not answer.found:
        return
    out.label("Facts")
    for n, fact in enumerate(answer.facts, 1):
        out.detail(f"  [{n}] {fact}")
    show_passages(answer.passages)


def show_passages(passages):
    if passages:
        out.label("Sources")
        for n, passage, record in passages:
            out.detail(f"  [{n}] {clip(passage, 200)}" + (f"  (record {record})" if record else ""))


# ---- Commands --------------------------------------------------------------------------------------------

async def ask(args, engine):
    question = " ".join(args.question).strip()
    if not question:
        fail("Give a question to ask.", 2)
    if args.short and args.json:
        fail("Choose --short or --json, not both.", 2)
    async with engine:
        answer, refusal = await ask_engine(engine, question, args)
    # Out of the session before failing: an exit inside it would come out wrapped in its task groups.
    if refusal:
        fail(f"The engine refused the question: {refusal}", 1)
    if args.json:
        print(json.dumps(answer.body, indent=2))
    else:
        show_answer(answer, args.short)


async def chat(args, engine):
    keep_history()
    async with engine:
        print(f"Practice Management agent · {engine.server} at {engine.settings.mcp_url}")
        print("Each question is asked on its own, so name the dates you mean. Ask a question, or /help.\n")
        passages = []
        while True:
            try:
                line = (await asyncio.to_thread(input, "you › ")).strip()
            except EOFError:
                print()
                break
            if line in ("/exit", "/quit"):
                break
            if line == "/help":
                print(CHAT_HELP)
            elif line == "/sources":
                if passages:
                    show_passages(passages)
                else:
                    print("  The last answer has no passages to show.")
            elif line.startswith("/"):
                print(f"  No command {line}.\n{CHAT_HELP}")
            elif line:
                answer, refusal = await ask_engine(engine, line, args)
                if refusal:
                    print(f"  The engine refused it: {refusal}\n")
                    continue
                passages = answer.passages
                out.speaker("engine")
                show_answer(answer, args.short)
                print()


async def check(args, engine):
    settings = engine.settings
    config = f"{settings.path}" if settings.path.exists() else f"{settings.path} (none; using the defaults)"
    print(f"Config   {config}, profile {settings.profile}")
    print(f"Engine   {settings.mcp_url}, signing in with {settings.credential}")
    async with engine:
        print(f"         ✓ signed in to {engine.server}; tools: {', '.join(t.name for t in engine.tools)}; "
              f"questions go to {engine.tool} as `{engine.question_argument}`")


def keep_history():
    """Line editing, and a history kept between chats, where the platform has readline and there is
    somewhere to keep it."""
    try:
        import readline
    except ImportError:
        return
    path = Path(os.environ.get("XDG_STATE_HOME", "~/.local/state")).expanduser() / "hhm-agent" / "history"
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
    except OSError:
        return
    with contextlib.suppress(OSError):
        readline.read_history_file(path)

    def save():
        with contextlib.suppress(OSError):
            readline.write_history_file(path)
    atexit.register(save)


# ---- Entry point -----------------------------------------------------------------------------------------

def parser():
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--profile", help="the config file's profile to use; its default_profile, or local")
    common.add_argument("--config", metavar="PATH", help="the config file; ~/.config/hhm-agent/config.toml by default")
    common.add_argument("--plain", action="store_true",
                        help="print the engine's Markdown as it is; it is rendered in a terminal by default")
    asking = argparse.ArgumentParser(add_help=False, parents=[common])
    asking.add_argument("--search", choices=["deterministic", "agentic"],
                        help="the search the engine runs; deterministic by default")
    asking.add_argument("-q", "--quiet", action="store_true", help="don't show the searches as they run")
    asking.add_argument("-s", "--short", action="store_true",
                        help="print only the answer: no facts, sources, citations or searches")

    top = argparse.ArgumentParser(prog="hhm-practice", description=__doc__,
                                  formatter_class=argparse.RawDescriptionHelpFormatter)
    top.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    commands = top.add_subparsers(dest="command", required=True, metavar="command")
    a = commands.add_parser("ask", parents=[asking], help="ask one question")
    a.add_argument("question", nargs="+", help="the question, in plain language")
    a.add_argument("--json", action="store_true", help="print the engine's JSON as it is")
    commands.add_parser("chat", parents=[asking], help="ask one question after another")
    commands.add_parser("check", parents=[common], help="check the config and the engine sign-in")
    return top


COMMANDS = {"ask": ask, "chat": chat, "check": check}


def main(argv=None):
    global out
    args = parser().parse_args(argv)
    out = Output(plain=args.plain)
    try:
        engine = Engine(load(args.config, args.profile))
    except ConfigError as e:
        fail(str(e), 2)
    try:
        return _run(COMMANDS[args.command](args, engine), engine) or 0
    except KeyboardInterrupt:
        print(file=sys.stderr)
        return 130


def _run(command, engine):
    """Run a command, turning a failure from the engine into one line and an exit code. The MCP client
    raises from inside its task groups, so failures arrive in exception groups."""
    try:
        return asyncio.run(command)
    except* EngineError as group:
        fail(str(_leaf(group)), 3)
    except* MCPError as group:
        refusal = engine.refusal()
        fail(refusal or f"The engine returned an error: {_leaf(group)}", 3 if refusal else 1)
    except* httpx2.TransportError as group:
        fail(f"Can't reach the engine at {engine.settings.mcp_url}: {_leaf(group)!r}. "
             "Is it running, and is the URL right?", 1)


def _leaf(error):
    while isinstance(error, BaseExceptionGroup):
        error = error.exceptions[0]
    return error
