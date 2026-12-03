# HHM Consulting: HR chat

A chat portal for HHM Consulting's HR agent. You ask in plain words, as you would ask a colleague. The agent asks the context engine what it needs, and answers with the names, figures and dates behind it.

The HR agent works for Anita Shah, HR Manager, and reads SAP SuccessFactors, Salesforce and PostgreSQL: see [../AGENTS.md](../AGENTS.md).

## Run it

Needs Python 3.11 or later. From the `hhm-consulting` folder, install the packages once:

```bash
python3 -m venv .venv
.venv/bin/pip install -r hr-chat/requirements.txt
```

Then point the portal at an engine, and start it:

```bash
export CONTEXT_ENGINE_MCP_URL=https://demo.apps.52-2-192-76.nip.io/v1/mcp
export CONTEXT_ENGINE_API_KEY=<the engine's API key>     # make one on the demo's API tab
export ANTHROPIC_API_KEY=<a Claude API key>              # or run `ant auth login` once instead
.venv/bin/python hr-chat/app.py
```

Open http://127.0.0.1:8080/, and pick a suggested question or type your own. New chat starts over.

| Variable | What it holds |
| --- | --- |
| `CONTEXT_ENGINE_MCP_URL` | The engine's MCP endpoint; `http://127.0.0.1:8001/v1/mcp`, a local engine, when unset. |
| `CONTEXT_ENGINE_API_KEY` | The API key for an engine behind the API Platform gateway, such as the demo engine, sent as `X-API-Key`. |
| `HHM_HR_TOKEN` | The HR agent's own token, for a local engine; used only when no API key is set. |
| `ANTHROPIC_API_KEY` | A Claude API key; not needed after `ant auth login`. |

| Option | What it does |
| --- | --- |
| `--today YYYY-MM-DD` | The day the agent takes as today; `2026-11-27`, the records' date, when left out. |
| `--search deterministic` or `--search agentic` | The search every engine call runs; the engine's default when left out. An agentic search follows links across records, and takes 40–90 s a query. |
| `--host`, `--port` | Where the portal listens; `127.0.0.1` and `8080` when left out. |

Through the gateway, the engine answers every key holder as one read-only caller in the `console-user` group, not as HR, so answers can draw on Google Calendar and Google Drive too. With `HHM_HR_TOKEN` on a local engine, it reads only HR's three sources.

## How it answers

1. Claude, as Claude Opus 5.5, reads the message and the conversation so far. It knows it works for Anita Shah, and takes today as Friday, November 27, 2026.
2. It asks the engine through the `get_context` tool, as often as the message needs. It splits a question into focused queries, and sends the ones that don't depend on each other together.
3. It reads the engine's answers and evidence, does the arithmetic, and answers, naming the sources.

The engine doesn't know today's date or who is asking, but the agent does, so it writes each query with its dates and names in full: "this month" reaches the engine as "November 2026". The page shows only the answer, with a short status line while the agent works. To see the queries it sent and what the engine said to each, read the chat endpoint's `query` and `result` steps (see [The page's API](#the-pages-api)), or watch the fake engine's output.

## Questions to ask

Ask the way you'd say it: "this month", "next Tuesday" and "from January 18" all work, since the agent takes today as November 27, 2026. The answers below hold for the story dataset, as [../LOAD.md](../LOAD.md) loads it. An engine with the [full-scale dataset](../full-scale/README.md) answers from its own records instead.

| Question | Sources | What the answer says |
| --- | --- | --- |
| Ahead of the monthly performance review, which consultant has had the strongest month? | SAP SuccessFactors, Salesforce, PostgreSQL | Daniel Okafor: 2 engagements won (Mosswood Hotels and Tallow Print Co.) and 16,500.00 received from Daniel's clients in November 2026. Sara Lindgren won 1 and received 12,000.00; Mateo Silva won none and received 2,000.00. Brightline Couriers' 7,500.00 came in October, so it isn't counted. |
| Daniel Okafor has asked for two weeks' leave from January 18. Which clients would need cover? | SAP SuccessFactors, PostgreSQL, Salesforce | Daniel's three current clients: Brightline Couriers, Mosswood Hotels and Tallow Print Co. Two of Daniel's open opportunities also close during the leave: Northlight Signs on January 22 and Ardent Logistics on January 29, 2027. Mateo Silva has the lightest load, with one current client. |
| Is the workload spread fairly across the consultants, or is anyone overloaded? | SAP SuccessFactors, PostgreSQL, Salesforce | Daniel Okafor carries the most: 3 current clients and 6 open opportunities worth 69,500.00. Sara Lindgren has 2 clients and 4 open opportunities (40,500.00); Mateo Silva has 1 client and 4 open opportunities (44,500.00). |
| Which clients does Sara Lindgren look after? | PostgreSQL, Salesforce | Juniper Bakery and Corbel Furniture. |
| Who joined HHM most recently, and which clients do they look after? | SAP SuccessFactors, PostgreSQL, Salesforce | Mateo Silva, who joined on November 8, 2021, and looks after Pellow Outdoor Gear. |
| How much have Daniel Okafor's clients paid us this month? | PostgreSQL, Salesforce | 16,500.00: Mosswood Hotels 9,000.00 (November 12) and Tallow Print Co. 7,500.00 (November 24). |

The first three are the HR questions in [../AGENTS.md](../AGENTS.md), and the portal suggests them.

### Follow-ups

The agent keeps the conversation, so you can build on an answer:

- After the leave question, ask "Who could cover them?": Mateo Silva, who has the lightest load.
- After the strongest month, ask "And how many engagements did each of them win?": Daniel 2, Sara 1, Mateo none.
- After Sara Lindgren's clients, ask "How much have they paid us this month?": Corbel Furniture 12,000.00 on November 9, and nothing from Juniper Bakery.

### Outside HR's sources

Meetings and documents are in Google Calendar and Google Drive, which aren't HR's. With the HR agent's own token, the engine finds nothing for a question such as "What client meetings does Daniel Okafor have next Tuesday?", and the agent says so. Through the gateway's API key, the engine may answer it anyway, as the `console-user` caller.

## Work on it

| File | What it does |
| --- | --- |
| `agent.py` | Who the agent is: whom it works for, its sources, its instructions (Claude's system prompt), the records' date, and the suggested questions. Most changes start here. |
| `chat.py` | How a message is answered: the Claude loop, the `get_context` tool, the model and effort, and the steps sent to the page. |
| `engine.py` | The connection to the engine: the endpoint and credential from the environment, and one `get_context` call over MCP. |
| `app.py` | The web server, and the command's options. |
| `index.html` | The chat page, one file with its styles and script. |
| `fake_engine.py` | A stand-in engine, for working without a real one. |
| `requirements.txt` | The packages, at the versions tested. |

- **How the agent answers, or what it's for:** edit `instructions()` in `agent.py`, and restart the portal. The prompt is fixed for the portal's life, so Claude can reuse it from cache.
- **The suggested questions:** `SUGGESTIONS` in `agent.py`.
- **The model, or how hard it thinks:** `MODEL` and `EFFORT` in `chat.py`.
- **The page:** edit `index.html` and reload the browser; the portal reads it on every load.
- **A chat for another agent:** copy this folder, then change `agent.py`, and `TOKEN_VAR` in `engine.py`.

### Without a real engine

`fake_engine.py` answers from a few facts of the story dataset: each consultant's clients, November's payments, the engagements won in November, and when each person joined. Anything else finds nothing. It prints every query it receives, which shows whether the agent writes its dates in full.

```bash
.venv/bin/python hr-chat/fake_engine.py              # in one terminal: listens on 127.0.0.1:8765

export CONTEXT_ENGINE_MCP_URL=http://127.0.0.1:8765/v1/mcp
export CONTEXT_ENGINE_API_KEY=dev-key
.venv/bin/python hr-chat/app.py                      # in another
```

Claude is still the real one, so each message still uses Claude tokens.

### The page's API

- `GET /api/agent` returns the agent's name, whom it works for, its sources, today, the suggestions and the engine's URL.
- `POST /api/chat`, with `{"conversation": "<any id>", "message": "..."}`, streams the reply as JSON lines, one step a line:

| Step | Fields | When |
| --- | --- | --- |
| `query` | `id`, `query` | A query goes to the engine. |
| `result` | `id`, then `state`, `answer` and `search`, or `error` | The engine answers that query, or can't. |
| `text` | `text` | The next piece of the answer. |
| `error` | `message` | The message couldn't be answered. |
| `done` | | The reply is over. |

The page uses only `text`, `error` and `done`, and shows a status line for the others. `query` and `result` are there to check what the agent asked.

```bash
curl -N -X POST http://127.0.0.1:8080/api/chat -H 'Content-Type: application/json' \
  -d '{"conversation": "test", "message": "Which clients does Sara Lindgren look after?"}'
```

## Limits

- **Conversations:** kept in memory, so restarting the portal clears them.
- **Cost:** each message calls the Claude API a few times, once for each round of queries and once to answer. Requests opt into server-side fallback, so a request Claude declines is retried on another Claude model.
- **Access:** the portal has no sign-in, and anyone who can reach it asks with the engine credential you set, so keep it on `127.0.0.1`.
