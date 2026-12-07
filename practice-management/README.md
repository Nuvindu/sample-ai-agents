# hhm-practice: the Practice Management agent

`hhm-practice` is HHM Consulting's Practice Management agent as a command-line tool. It works for Helena Voss, the Managing Partner. It sends questions to the context engine's MCP endpoint and prints the engine's own answer, with the facts it was written from and the passages they stand on.

```
you ──question──▶ hhm-practice ──MCP: get_answer──▶ context engine
                        ◀──answer, facts, passages──
```

All it needs is the engine credential. The engine searches what the credential may read and writes the answer with its own model, so the tool needs no AI key of its own.

## How it works

Each command opens one MCP session with the engine, signs in with the credential, and reads the list of tools the engine offers. Every question then goes to the engine as one tool call in that session, so a chat signs in only once. The engine doesn't keep a conversation: it takes each question on its own.

The tool reads the engine's tool list to choose which tool to call. That way it works with engines on either MCP contract:

| Engine | Tool it calls | The question goes as | The result holds |
| --- | --- | --- | --- |
| Current | `get_answer` | `question` | The answer, `facts` (subject, relation, object) and `evidence` (passages, with record ids) |
| Earlier, with `get_context` alone | `get_context` | `query` | The answer, `statements` and numbered `evidence` |

`check` shows which one the engine uses: `questions go to get_answer as question`.

Every answer comes back as three parts:

- **The answer**: Markdown written by the engine. An `[n]` in it cites the nth fact.
- **Facts**: what the engine found, each as subject, relation and object.
- **Sources**: the passages the facts come from, each with its record id when the engine gives one.

### Code layout

| File | What it does |
| --- | --- |
| [`cli.py`](src/hhm_practice_agent/cli.py) | The command line and the three commands. `ask_engine` asks one question and shows the search on stderr; `show_answer` prints the answer and its facts and sources. |
| [`engine.py`](src/hhm_practice_agent/engine.py) | `Engine` is the MCP session: it signs in, lists the tools, picks the tool and its question argument, and calls it. `Answer` reads either contract's result into one shape. |
| [`config.py`](src/hhm_practice_agent/config.py) | `load` reads the profile, the endpoint and the credential from the config file and the environment. |
| [`render.py`](src/hhm_practice_agent/render.py) | `Output` renders the Markdown with rich in a terminal, and prints it plain when piped or with `--plain`. |

## Install

Python 3.11 or later. From this folder:

```bash
pip install -e .
hhm-practice --version
```

You can also run it as `python -m hhm_practice_agent`.

## Connect to the engine

The engine refuses an MCP call without a credential, and the credential decides what the answers may draw on. Set one of these, depending on the engine:

| Engine | Set | What the answers draw on |
| --- | --- | --- |
| A local engine | `HHM_PRACTICE_MANAGEMENT_TOKEN`: the agent's token from the engine's static token file, whose one group is `management` | The sources with `management` among their audiences: all five |
| An engine behind the API Platform gateway, such as the demo engine | `CONTEXT_ENGINE_API_KEY`: the engine's API key. The token isn't needed. | Every source the gateway's one read-only caller, `console-user`, may read |

The API key is sent as `X-API-Key`, and the token as `Authorization: Bearer`. When both are set, the API key wins.

For the demo engine:

```bash
export CONTEXT_ENGINE_MCP_URL=https://demo.apps.52-2-192-76.nip.io/v1/mcp
export CONTEXT_ENGINE_API_KEY=<the engine's API key>
hhm-practice check
```

### Environment variables

| Variable | What it holds | When left unset |
| --- | --- | --- |
| `CONTEXT_ENGINE_MCP_URL` | The engine's MCP endpoint. It overrides the profile's `mcp_url`. | The profile's `mcp_url`, or `http://127.0.0.1:8001/v1/mcp` |
| `CONTEXT_ENGINE_API_KEY` | The API key for an engine behind the API Platform gateway | The token is used |
| `HHM_PRACTICE_MANAGEMENT_TOKEN` | The agent's own token, for a local engine | Needed only without an API key |
| `HHM_AGENT_CONFIG` | The config file | `~/.config/hhm-agent/config.toml` |
| `HHM_AGENT_PROFILE` | The profile to use | The config file's `default_profile`, or `local` |
| `XDG_STATE_HOME` | Where `chat` keeps its history, under `hhm-agent/history` | `~/.local/state` |

### Config file and profiles

To switch between engines without changing variables, copy [config.example.toml](config.example.toml) to `~/.config/hhm-agent/config.toml`. It has a `local` profile, which uses the agent's token, and a `cloud` profile for the demo engine, which uses its API key. Pick one with `--profile cloud`.

```toml
default_profile = "local"

[profiles.local]
mcp_url = "http://127.0.0.1:8001/v1/mcp"
token_env = "HHM_PRACTICE_MANAGEMENT_TOKEN"

[profiles.cloud]
mcp_url = "https://demo.apps.52-2-192-76.nip.io/v1/mcp"
api_key_env = "CONTEXT_ENGINE_API_KEY"
```

The file names the variables that hold the secrets, never the secrets themselves. A profile can name `api_key_env`, `token_env` or both; with both, the API key is tried first. A profile that names neither reads `CONTEXT_ENGINE_API_KEY`, then `HHM_PRACTICE_MANAGEMENT_TOKEN`. Without a config file, the tool behaves as the `local` profile with those two variables.

Settings are chosen in this order, the first that is set winning:

- **Profile**: `--profile`, `HHM_AGENT_PROFILE`, the file's `default_profile`, then `local`.
- **Endpoint**: `CONTEXT_ENGINE_MCP_URL`, the profile's `mcp_url`, then `http://127.0.0.1:8001/v1/mcp`.
- **Config file**: `--config`, `HHM_AGENT_CONFIG`, then `~/.config/hhm-agent/config.toml`.

## Commands

| Command | What it does |
| --- | --- |
| `hhm-practice ask "QUESTION"` | Answers one question, with its facts and passages |
| `hhm-practice chat` | Asks one question after another in one session |
| `hhm-practice check` | Checks the config and the engine sign-in |

### ask

```
hhm-practice ask [--search {deterministic,agentic}] [-q] [-s] [--json] QUESTION...
```

Asks one question and prints the answer, then its facts and sources. The search is shown on stderr as it runs, so stdout holds only the result. The words after `ask` make up the question, so quotes are optional.

```bash
hhm-practice ask "How much did clients pay us in November 2026?"
hhm-practice ask --search agentic "Which consultants look after the clients that paid in November 2026?"
hhm-practice ask -s "Who looks after Juniper Bakery?"          # the answer alone
hhm-practice ask --json "Who looks after Juniper Bakery?" | jq .facts
```

```
  ↳ searching (deterministic): How much did clients pay us in November 2026?
    4 facts, deterministic search, 2.1 s
Clients paid 30,500.00 in November 2026 [1][2][3][4].

Facts
  [1] T-501 paid_by Pellow Outdoor Gear
  ...

Sources
  [ev-1] {"transaction_id": "T-501", "amount": 2000.00, ...}  (record ...)
```

`--json` prints the engine's result exactly as it came back, in either contract's shape. It can't be combined with `--short`. When nothing the agent may read answers the question, `ask` prints `Nothing the Practice Management agent may read answers this.` When the engine refuses the question, for example for an agentic search it doesn't offer, `ask` exits with 1.

### chat

```
hhm-practice chat [--search {deterministic,agentic}] [-q] [-s]
```

Asks one question after another in one session. Every question is sent on its own, so each one has to name its dates and people in full. Lines starting with `/` are commands:

| Command | What it does |
| --- | --- |
| `/sources` | Shows the passages behind the last answer |
| `/help` | Lists the commands |
| `/exit`, `/quit` or Ctrl-D | Leaves |

```
Practice Management agent · context-engine at http://127.0.0.1:8001/v1/mcp
Each question is asked on its own, so name the dates you mean. Ask a question, or /help.

you › Who looks after Juniper Bakery?
  ↳ searching (deterministic): Who looks after Juniper Bakery?
    2 facts, deterministic search, 1.8 s

engine › Sara Lindgren looks after Juniper Bakery [1][2].
...
```

When the engine refuses a question, the chat says so and waits for the next one. Where Python has readline, you get line editing, and the history is kept between chats in `~/.local/state/hhm-agent/history`. If that folder can't be created, the chat runs without history.

### check

```
hhm-practice check [--profile PROFILE] [--config PATH]
```

Shows the config file, the profile, the endpoint and the credential variable in use. It then signs in and lists the engine's tools, along with the tool questions go to and the argument they go in:

```
Config   /Users/you/.config/hhm-agent/config.toml, profile cloud
Engine   https://demo.apps.52-2-192-76.nip.io/v1/mcp, signing in with CONTEXT_ENGINE_API_KEY
         ✓ signed in to context-engine; tools: get_context; questions go to get_context as `query`
```

## Options

Every command takes these:

| Option | What it does |
| --- | --- |
| `--profile NAME` | The config file's profile to use |
| `--config PATH` | Another config file |
| `--plain` | Prints the Markdown as the engine wrote it, without rendering it |

`ask` and `chat` also take these:

| Option | What it does |
| --- | --- |
| `--search deterministic` | A deterministic search, the default |
| `--search agentic` | An agentic search, which follows links across records: 40–90 s, and only on an engine that offers it |
| `-q`, `--quiet` | Hides the searches |
| `-s`, `--short` | Prints only the answer: no facts, sources, citation marks or searches |

The engine writes its answers in Markdown. In a terminal they are rendered: bold is bold, tables are drawn with aligned columns, and the facts, sources and searches are dimmed beside the answer. When the output is piped or redirected, or with `--plain`, the Markdown is printed as it is.

## Writing questions

The engine isn't told today's date, so it can't answer a question whose meaning depends on it. Every question has to name its dates in full, such as "in November 2026" or "on Tuesday, December 1, 2026". The same goes for people: name them, such as "Daniel Okafor", since the engine doesn't know who is asking. The Practice Management agent's questions in [../AGENTS.md](../AGENTS.md), with their answers, are good ones to start with:

```bash
hhm-practice ask "I need a consultant on a client call on Tuesday, December 1, 2026, at 11:15. Who's free?"
hhm-practice ask "What client milestones do we have between November 28 and December 7, 2026?"
```

## Exit codes and errors

| Code | When |
| --- | --- |
| 0 | Done |
| 1 | Something failed: the engine refused the question, couldn't be reached or returned an error |
| 2 | A setting is missing or wrong: no credential, a missing config file or profile, or a bad option |
| 3 | The engine refused the credential |
| 130 | Interrupted with Ctrl-C |

A failure prints one line on stderr saying what to fix:

| Message | Fix |
| --- | --- |
| `Set CONTEXT_ENGINE_API_KEY or HHM_PRACTICE_MANAGEMENT_TOKEN ...` | Set the engine credential. |
| `<url> refused the request (401): the engine doesn't accept ...` | The token or key is wrong, or belongs to another engine. |
| `<url> offers ... no tools: it may not read this engine` | The credential is valid but has no grant on this engine. |
| `Can't reach the engine at <url> ...` | The engine is down, or the URL is wrong; it ends in `/v1/mcp`. |
| `The engine refused the question: ...` | Usually a search the engine doesn't offer; leave out `--search agentic`. |
| `There is no profile '<name>' in <file>; its profiles: ...` | Pick one of the profiles listed. |
