"""hhm-practice: HHM Consulting's Practice Management agent on the command line.

    hhm-practice check                                   # the config and the engine sign-in
    hhm-practice ask "How much have clients paid us in November 2026?"
    hhm-practice chat                                    # one question after another
    hhm-practice brief --output brief.md                 # the Managing Partner's practice briefing

Each command calls the engine's MCP endpoint and prints the engine's own answer, with the facts and
passages it stands on: only the engine credential is needed. With --agent, a model plans the searches
instead, turns relative dates into real ones, keeps a conversation and cites its sources; that needs
OPENAI_API_KEY too.

Each command takes --profile, --config and --as-of; ask, chat and brief take --search, --quiet,
--short, for the answer alone, and --agent. Exit codes: 0 done, 1 failed, 2 a setting is missing or wrong, 3 the engine or the model
provider refused the credential, 130 interrupted.
"""

import argparse
import asyncio
import json
import os
import re
import sys
import time
from datetime import date, timedelta
from pathlib import Path

import httpx2
import openai
from mcp.shared.exceptions import MCPError

from . import __version__
from .agent import Agent, Search, clip
from .config import ConfigError, load
from .engine import ANSWER_TOOL, TOOL, Engine, EngineError, normalize
from .render import Output

BRIEF = """\
Prepare my practice briefing for today. Cover each of these under its own heading:
1. Cash: what clients have paid us so far this month, and who paid.
2. Milestones: client deliverables, proposals and signings due in the next 10 days, with the consultant on each.
3. Pipeline: open opportunities expected to close by the end of next month, with their value.
4. Diary: client meetings in the next 7 days, and who from HHM is in each.
Keep each section short, and say plainly where the records hold nothing."""

CHAT_HELP = """\
  /sources   show the passages behind the last answer
  /new       start a new conversation (with --agent)
  /exit      leave (or Ctrl-D)"""

NOTHING = "Nothing the Practice Management agent may read answers this."
NO_ANSWER = "The engine found facts but wrote no answer; leave out --short to see them."
# A citation: [1], [1][2], [S1] or [S1, S2]. --short drops them, since it shows nothing they point to.
CITATION = re.compile(r"\s*\[S?\d+(?:,\s*S?\d+)*\]")


# Where answers go: replaced in main once the command line says whether to render them.
out = Output(plain=True)


def fail(message, code):
    print(f"hhm-practice: {message}", file=sys.stderr)
    raise SystemExit(code)


def long_date(day):
    return f"{day:%A, %B} {day.day}, {day.year}"


def progress(quiet):
    """Show each search on stderr as it runs, unless quiet."""
    def show(search, done):
        if quiet:
            return
        if not done:
            out.status(f"  ↳ searching{f' ({search.mode})' if search.mode else ''}: {search.question}")
        elif search.refusal:
            out.status(f"    refused: {search.refusal}")
        elif search.state == "insufficient_evidence":
            out.status(f"    nothing found ({search.seconds:.1f} s)")
        else:
            facts = f"{search.facts} fact" + ("" if search.facts == 1 else "s")
            out.status(f"    {facts}, {search.mode} search, {search.seconds:.1f} s")
    return show


def print_sources(sources):
    """Passages as (number, passage, record id)."""
    if sources:
        out.label("Sources")
        for n, text, record in sources:
            out.detail(f"  [{n}] {clip(text, 200)}" + (f"  (record {record})" if record else ""))


# ---- The engine's own answer -----------------------------------------------------------------------------

async def engine_answer(engine, settings, question, show):
    """Ask the engine as it is: get_answer, or get_context from an engine without it, which answers too
    on an earlier engine. Returns the engine's JSON, or its refusal as text."""
    tool = ANSWER_TOOL if engine.offers(ANSWER_TOOL) else TOOL
    search = Search(question=question, mode=settings.search or "deterministic", seconds=0)
    show(search, False)
    started = time.monotonic()
    body, refusal = await engine.call(tool, engine.arguments(tool, question, settings.search))
    search.seconds = time.monotonic() - started
    if refusal:
        search.state, search.refusal = "refused", refusal
    else:
        search.state, search.facts = body["state"], len(normalize(body)["facts"])
    show(search, True)
    return body, refusal


def uncited(text):
    return CITATION.sub("", text).strip()


def answer_text(body, short=False):
    """The engine's answer, as Markdown; short, without its citations."""
    if body["state"] == "insufficient_evidence":
        return NOTHING
    if not body["answer"]:
        return NO_ANSWER if short else ""
    return uncited(body["answer"]) if short else body["answer"]


def facts_of(body):
    return [f"{f['subject']} {f['relation']} {f['object']}" for f in body["facts"]]


def print_answer(body, short=False):
    """The engine's answer, then the facts it stands on, as an [n] in a current engine's answer cites the
    nth, and their passages. Short, the answer alone."""
    body = normalize(body)
    if text := answer_text(body, short):
        out.markdown(text)
    if short or body["state"] == "insufficient_evidence":
        return
    out.label("Facts")
    for n, fact in enumerate(facts_of(body), 1):
        out.detail(f"  [{n}] {fact}")
    print_sources([(e["id"], e["passage"], e["record"]) for e in body["evidence"]])


def answer_markdown(body, short=False):
    """The engine's answer and its facts as Markdown, for a briefing."""
    body = normalize(body)
    lines = [text] if (text := answer_text(body, short)) else []
    if not short and body["state"] != "insufficient_evidence" and body["facts"]:
        lines += ["", "**Facts**", ""] + [f"{n}. {fact}" for n, fact in enumerate(facts_of(body), 1)]
    return lines


def evidence(body):
    return [(e["id"], e["passage"], e["record"]) for e in normalize(body)["evidence"]]


def brief_questions(today):
    """The briefing's questions, with the dates they mean written out, so the engine needs no reckoning."""
    first_of_next = date(today.year + today.month // 12, today.month % 12 + 1, 1)
    end_of_next = date(first_of_next.year + first_of_next.month // 12, first_of_next.month % 12 + 1, 1) - timedelta(days=1)
    return [
        ("Cash", f"How much have clients paid HHM so far in {today:%B} {today.year}, and which clients paid?"),
        ("Milestones", f"What client deliverables, proposals and contract signings are due between {long_date(today)} "
                       f"and {long_date(today + timedelta(days=10))}, and which consultant is on each?"),
        ("Pipeline", f"Which open opportunities are expected to close by {long_date(end_of_next)}, and what is each worth?"),
        ("Diary", f"What client meetings are there between {long_date(today)} and {long_date(today + timedelta(days=7))}, "
                  "and who from HHM attends each?"),
    ]


# ---- Commands --------------------------------------------------------------------------------------------

async def ask(args, settings, engine):
    question = " ".join(args.question).strip()
    if not question:
        fail("Give a question to ask.", 2)
    if args.short and args.json:
        fail("Choose --short or --json, not both.", 2)
    show = progress(args.quiet or args.short or args.json)
    async with engine:
        if not args.agent:
            body, refusal = await engine_answer(engine, settings, question, show)
        else:
            reply = await Agent(engine, settings, show).ask(question)
    # Out of the session before failing: an exit inside it would come out wrapped in its task groups.
    if not args.agent:
        if refusal:
            fail(f"The engine refused the question: {refusal}", 1)
        if args.json:
            print(json.dumps(body, indent=2))
        else:
            print_answer(body, args.short)
        return
    if args.json:
        print(json.dumps({"question": question, "asOf": settings.today.isoformat(), "answer": reply.text,
                          "sources": [{"id": n, "passage": t, "recordId": r} for n, t, r in reply.sources],
                          "searches": [vars(s) for s in reply.searches]}, indent=2))
    else:
        out.markdown(uncited(reply.text) if args.short else reply.text)
        if not args.short:
            print_sources(reply.sources)


async def chat(args, settings, engine):
    history = _readline_history()
    show = progress(args.quiet or args.short)
    async with engine:
        agent = Agent(engine, settings, show) if args.agent else None
        mode = f"agent with {settings.model}" if agent else "the engine's own answers"
        print(f"Practice Management agent · {engine.server} at {settings.mcp_url} · {mode}")
        if agent:
            print(f"Today is {long_date(settings.today)}. ", end="")
        else:
            print("Each question is asked on its own, so name the dates you mean. ", end="")
        print("Ask a question, or /help.\n")
        sources = []
        while True:
            try:
                line = (await asyncio.to_thread(input, "you › ")).strip()
            except EOFError:
                print()
                break
            if not line:
                continue
            if line in ("/exit", "/quit"):
                break
            if line == "/help":
                print(CHAT_HELP)
            elif line == "/new":
                if agent:
                    agent.reset()
                    sources = []
                    print("  Started a new conversation.")
                else:
                    print("  Each question is asked on its own already; /new resets a conversation with --agent.")
            elif line == "/sources":
                print_sources(sources) if sources else print("  The last answer has no passages to show.")
            elif line.startswith("/"):
                print(f"  No command {line}.\n{CHAT_HELP}")
            elif agent:
                try:
                    reply = await agent.ask(line)
                except openai.APIError as e:
                    # A failed turn leaves the conversation as it was; the next question can go on.
                    agent.messages.pop() if agent.messages[-1]["role"] == "user" else None
                    print(f"  The model provider failed: {e}")
                    continue
                sources = reply.sources
                out.speaker("agent")
                out.markdown(uncited(reply.text) if args.short else reply.text)
                print()
            else:
                body, refusal = await engine_answer(engine, settings, line, show)
                if refusal:
                    print(f"  The engine refused it: {refusal}\n")
                    continue
                sources = evidence(body)
                out.speaker("engine")
                print_answer(body, args.short)
                print()
    if history:
        history()


async def brief(args, settings, engine):
    today = settings.today
    lines = [f"# Practice briefing, {long_date(today)}", ""]
    show = progress(args.quiet or args.short)
    async with engine:
        if args.agent:
            reply = await Agent(engine, settings, show).ask(BRIEF)
            lines.append(uncited(reply.text) if args.short else reply.text)
            if reply.sources and not args.short:
                lines += ["", "## Sources", ""] + [f"- [{n}] {clip(t, 300)}" + (f" (record {r})" if r else "")
                                                   for n, t, r in reply.sources]
        else:
            for heading, question in brief_questions(today):
                body, refusal = await engine_answer(engine, settings, question, show)
                lines += [f"## {heading}", ""] + ([] if args.short else [f"*{question}*", ""])
                lines += [f"The engine refused it: {refusal}"] if refusal else answer_markdown(body, args.short)
                lines.append("")
    text = "\n".join(lines).rstrip() + "\n"
    if args.output:
        Path(args.output).write_text(text)
        print(f"Wrote the briefing to {args.output}.", file=sys.stderr)
    else:
        out.markdown(text)


async def check(args, settings, engine):
    config = f"{settings.path}" if settings.path.exists() else f"{settings.path} (none; using the defaults)"
    print(f"Config   {config}, profile {settings.profile}")
    print(f"Engine   {settings.mcp_url}, signing in with {settings.credential}")
    async with engine:
        print(f"         ✓ signed in to {engine.server}; tools: {', '.join(t.name for t in engine.tools)}; "
              f"questions go as `{engine.question_argument(TOOL)}`")
    where = f" at {settings.model_base_url}" if settings.model_base_url else ""
    print(f"Model    {settings.model}{where}, with {settings.model_key_env}; only --agent uses it")
    if not settings.model_api_key:
        print(f"         – {settings.model_key_env} isn't set, so --agent won't run; everything else does")
        return
    try:
        await openai.AsyncOpenAI(api_key=settings.model_api_key, base_url=settings.model_base_url).models.retrieve(settings.model)
        print("         ✓ available")
    except openai.APIError as e:
        print(f"         ✗ {e}")
        return 3 if isinstance(e, openai.AuthenticationError) else 1


def _readline_history():
    """Line editing and a history kept between chats, where the platform has readline."""
    try:
        import readline
    except ImportError:
        return None
    path = Path(os.environ.get("XDG_STATE_HOME", "~/.local/state")).expanduser() / "hhm-agent" / "history"
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        readline.read_history_file(path)
    except OSError:
        pass
    return lambda: readline.write_history_file(path)


# ---- Entry point -----------------------------------------------------------------------------------------

def parser():
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--profile", help="the config file's profile to use; its default_profile, or local")
    common.add_argument("--config", metavar="PATH", help="the config file; ~/.config/hhm-agent/config.toml by default")
    common.add_argument("--plain", action="store_true",
                        help="print the engine's Markdown as it is; it is rendered in a terminal by default")
    common.add_argument("--as-of", type=date.fromisoformat, metavar="YYYY-MM-DD",
                        help="the date taken as today, such as 2026-11-27; today by default")
    asking = argparse.ArgumentParser(add_help=False)
    asking.add_argument("--search", choices=["deterministic", "agentic"],
                        help="run every search this way; deterministic by default, or the agent's pick with --agent")
    asking.add_argument("-q", "--quiet", action="store_true", help="don't show the searches as they run")
    asking.add_argument("-s", "--short", action="store_true",
                        help="print only the answer: no facts, sources, citations or searches")
    asking.add_argument("--agent", action="store_true",
                        help="have a model plan the searches and write the answer; needs OPENAI_API_KEY")
    asking.add_argument("--model", help="the model --agent uses; the config file's, or gpt-5-mini")

    top = argparse.ArgumentParser(prog="hhm-practice", description=__doc__,
                                  formatter_class=argparse.RawDescriptionHelpFormatter)
    top.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    commands = top.add_subparsers(dest="command", required=True, metavar="command")
    a = commands.add_parser("ask", parents=[common, asking], help="ask one question")
    a.add_argument("question", nargs="+", help="the question, in plain language")
    a.add_argument("--json", action="store_true", help="print the result as JSON")
    commands.add_parser("chat", parents=[common, asking], help="ask one question after another")
    b = commands.add_parser("brief", parents=[common, asking], help="write the Managing Partner's practice briefing")
    b.add_argument("-o", "--output", metavar="FILE", help="write the briefing to a Markdown file")
    commands.add_parser("check", parents=[common], help="check the config and the engine sign-in")
    return top


COMMANDS = {"ask": ask, "chat": chat, "brief": brief, "check": check}


def main(argv=None):
    global out
    args = parser().parse_args(argv)
    out = Output(plain=args.plain)
    try:
        settings = load(args.config, args.profile, args.as_of, getattr(args, "search", None), getattr(args, "model", None))
        if getattr(args, "agent", False):
            settings.require_model()
    except ConfigError as e:
        fail(str(e), 2)
    engine = Engine(settings)
    try:
        return _run(COMMANDS[args.command](args, settings, engine), settings, engine) or 0
    except KeyboardInterrupt:
        print(file=sys.stderr)
        return 130


def _run(command, settings, engine):
    """Run a command, turning a failure from the engine or the model into one line and an exit code.
    The MCP client raises from inside its task groups, so failures arrive in exception groups."""
    try:
        return asyncio.run(command)
    except* SystemExit as group:
        # An exit inside the MCP session comes out of its task groups wrapped; it is still an exit.
        raise SystemExit(_leaf(group).code)
    except* EngineError as group:
        fail(str(_leaf(group)), 3)
    except* MCPError as group:
        refusal = engine.refusal()
        fail(refusal or f"The engine returned an error: {_leaf(group)}", 3 if refusal else 1)
    except* httpx2.TransportError as group:
        fail(f"Can't reach the engine at {settings.mcp_url}: {_leaf(group)!r}. Is it running, and is the URL right?", 1)
    except* openai.AuthenticationError:
        fail(f"The model provider refused {settings.model_key_env}.", 3)
    except* openai.NotFoundError:
        fail(f"The model provider has no model '{settings.model}'; set it with --model, HHM_AGENT_MODEL or the config file.", 2)
    except* openai.APIConnectionError as group:
        fail(f"Can't reach the model provider{f' at {settings.model_base_url}' if settings.model_base_url else ''}: {_leaf(group)}", 1)
    except* openai.APIError as group:
        fail(f"The model provider failed: {_leaf(group)}", 1)


def _leaf(error):
    while isinstance(error, BaseExceptionGroup):
        error = error.exceptions[0]
    return error
