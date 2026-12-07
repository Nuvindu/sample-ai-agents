# hhm-practice: the Practice Management agent

`hhm-practice` is HHM Consulting's Practice Management agent as a command-line tool. It works for Helena Voss, the Managing Partner. It calls the context engine's MCP endpoint and prints the engine's own answer, with the facts it was written from and the passages they stand on.

```
you ──question──▶ hhm-practice ──MCP: get_answer──▶ context engine
                        ◀──answer, facts, passages──
```

All it needs is the engine credential. The engine searches what the credential may read and writes the answer with its own model, so the tool needs no AI key of its own.

It works with engines on either MCP contract: the current one, with `get_context` and `get_answer`, which take `question`, and the earlier one, with `get_context` alone, which takes `query`. It reads which from the engine's tool list, and `check` shows it: `questions go as query`.

## Install

Python 3.11 or later. From this folder:

```bash
pip install -e .
hhm-practice --version
```

## Sign in to the engine

The engine refuses an MCP call without a credential, and the credential decides what the answers may draw on. Set one of these, depending on the engine:

| Engine | Set | What the answers draw on |
| --- | --- | --- |
| A local engine | `HHM_PRACTICE_MANAGEMENT_TOKEN`: the agent's token from the engine's static token file, whose one group is `management` | The sources with `management` among their audiences: all five |
| An engine behind the API Platform gateway, such as the demo engine | `CONTEXT_ENGINE_API_KEY`: the engine's API key. The token isn't needed. | Every source the gateway's one read-only caller, `console-user`, may read |

`CONTEXT_ENGINE_MCP_URL` names the endpoint; it is `http://127.0.0.1:8001/v1/mcp` when unset. For the demo engine:

```bash
export CONTEXT_ENGINE_MCP_URL=https://demo.apps.52-2-192-76.nip.io/v1/mcp
export CONTEXT_ENGINE_API_KEY=<the engine's API key>
hhm-practice check
```

To switch between engines without changing variables, copy [config.example.toml](config.example.toml) to `~/.config/hhm-agent/config.toml`. It has a `local` profile, with the agent's token, and a `cloud` profile for the demo engine, with its API key; pick one with `--profile cloud`. The file names the variables that hold the secrets, never the secrets themselves.

## Ask

| Command | What it does |
| --- | --- |
| `hhm-practice ask "QUESTION"` | Answers one question, with its facts and passages |
| `hhm-practice chat` | Asks one question after another; `/sources` shows the last answer's passages, `/exit` leaves |
| `hhm-practice brief` | The Managing Partner's briefing: cash received this month, milestones in the next 10 days, the pipeline, and the week's client meetings. `-o brief.md` writes it to a file |
| `hhm-practice check` | Checks the config and the engine sign-in |

```bash
hhm-practice ask "How much have clients paid HHM in November 2026?"
hhm-practice ask --search agentic "Which consultants look after the clients that paid in November 2026?"
hhm-practice brief --as-of 2026-11-27 -o brief.md
```

```
  ↳ searching (deterministic): How much have clients paid HHM in November 2026?
    4 facts, deterministic search, 2.1 s
Clients paid 30,500.00 in November 2026 [1][2][3][4].

Facts
  [1] T-501 paid_by Pellow Outdoor Gear
  ...

Sources
  [ev-1] {"transaction_id": "T-501", "amount": 2000.00, ...}  (record ...)
```

The engine writes its answers in Markdown. In a terminal they are rendered: bold is bold, tables are drawn with aligned columns, and the facts, sources and searches are dimmed beside the answer. Piped or redirected, or with `--plain`, the Markdown is printed as it is, and `brief -o` writes it to the file.

Each `[n]` in the answer cites the nth fact. The engine takes each question as it is, so name the dates you mean: "in November 2026" rather than "this month". `brief` writes its dates out from today, or from `--as-of`.

| Option | What it does |
| --- | --- |
| `--search agentic` | An agentic search, which follows links across records: 40–90 s, and only on an engine that offers it |
| `--as-of 2026-11-27` | The date `brief` takes as today. The questions in [../AGENTS.md](../AGENTS.md) are set on November 27, 2026. |
| `--profile`, `--config` | The config file's profile, and another config file |
| `-s`, `--short` | Prints the answer alone: no facts, sources, citation marks or searches |
| `--plain` | Prints the Markdown as the engine wrote it, without rendering it |
| `-q`, `--quiet` | Hides the searches |
| `ask --json` | Prints the engine's JSON as it is |

## Optional: an agent that plans its searches

With `--agent`, a model works between you and the engine: it splits a question into several searches, turns "next Tuesday" into a date, keeps a conversation in `chat`, and writes the answer citing passages as `[S1]`. It needs a model provider's API key, `OPENAI_API_KEY` (any OpenAI-compatible endpoint, with `OPENAI_BASE_URL`), and uses `gpt-5-mini` unless `--model` names another.

```bash
export OPENAI_API_KEY=<key>
hhm-practice ask --agent --as-of 2026-11-27 "I need a consultant on a client call next Tuesday at 11:15. Who's free?"
hhm-practice chat --agent
```

## Exit codes and errors

`hhm-practice` exits with 0 when done, 1 when something failed, 2 when a setting is missing or wrong, 3 when the engine or the model provider refused the credential, and 130 when interrupted. A failure prints one line saying what to fix:

| Message | Fix |
| --- | --- |
| `Set CONTEXT_ENGINE_API_KEY or HHM_PRACTICE_MANAGEMENT_TOKEN ...` | Set the engine credential. |
| `<url> refused the request (401): the engine doesn't accept ...` | The token or key is wrong, or belongs to another engine. |
| `<url> offers ... no tools: it may not read this engine` | The credential is valid but has no grant on this engine. |
| `Can't reach the engine at <url> ...` | The engine is down, or the URL is wrong; it ends in `/v1/mcp`. |
| `--agent needs OPENAI_API_KEY ...` | Set the model key, or leave out `--agent`. |
