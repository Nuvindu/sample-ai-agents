# HHM Consulting: the agents

These scripts ask HHM Consulting's context engine questions as one of the three agents in [../AGENTS.md](../AGENTS.md). Each opens an MCP session with the engine, calls its one tool, `get_context`, once a question, and prints the engine's answer. With no question given, a script asks its agent's questions in AGENTS.md.

| Agent | Works for | Script | Token variable | Token group | Reads |
| --- | --- | --- | --- | --- | --- |
| Client Delivery agent | Daniel Okafor, Operations Consultant | `client_delivery_agent.py` | `HHM_CLIENT_DELIVERY_TOKEN` | `consultant` | Salesforce, Google Drive, Google Calendar |
| HR agent | Anita Shah, HR Manager | `hr_agent.py` | `HHM_HR_TOKEN` | `hr` | SAP SuccessFactors, Salesforce, PostgreSQL |
| Practice Management agent | Helena Voss, Managing Partner | `practice_management_agent.py` | `HHM_PRACTICE_MANAGEMENT_TOKEN` | `management` | All five |

`mcp_agent.py` is the client the three share: it signs in, calls the tool, and prints the result. The agent scripts only name the agent, its token variable and its questions.

`hr_chat.py` makes the HR agent a chat agent, with a web portal to ask in: see [Chat with the HR agent](#chat-with-the-hr-agent). It runs on `chat_agent.py` and `chat.html`, which a chat script for another agent can share.

## Requirements

- Python 3.11 or later.
- The MCP Python SDK: `pip install mcp==2.3.0`. Or run the scripts with the engine's own environment, `engine/.venv/bin/python` in the context engine repository, which has it already.
- An engine with the HHM Consulting data loaded, as [../LOAD.md](../LOAD.md) sets up.
- For the chat portal, the Anthropic Python SDK too, `pip install anthropic`, and Claude credentials: `ANTHROPIC_API_KEY`, or a profile from `ant auth login`.

## Connect to the engine

The scripts read where to connect and how to sign in from environment variables.

| Variable | What it holds | When left unset |
| --- | --- | --- |
| `CONTEXT_ENGINE_MCP_URL` | The engine's MCP endpoint | `http://127.0.0.1:8001/v1/mcp`, a local engine's public port |
| `CONTEXT_ENGINE_API_KEY` | The API key for an engine behind the API Platform gateway, sent as `X-API-Key` | The agent's token is sent instead |
| `HHM_CLIENT_DELIVERY_TOKEN`, `HHM_HR_TOKEN`, `HHM_PRACTICE_MANAGEMENT_TOKEN` | Each agent's token, sent as `Authorization: Bearer` | Needed only without an API key |

When `CONTEXT_ENGINE_API_KEY` is set, it is used and the agent's token is ignored.

### A local engine, with the agents' tokens

Each agent's token is the one the engine's static token file gives it, with the agent's one group. The engine then answers only from the sources with that group among their audiences, so each agent reads only what the table above lists.

```bash
export HHM_HR_TOKEN=<the HR agent's token>
python3 agents/hr_agent.py
```

### An engine behind the API Platform gateway, with an API key

An engine in WSO2 Cloud, such as the demo engine, sits behind the API Platform gateway and takes the engine's API key instead of a token.

```bash
export CONTEXT_ENGINE_MCP_URL=https://demo.apps.52-2-192-76.nip.io/v1/mcp
export CONTEXT_ENGINE_API_KEY=<the engine's API key>
python3 agents/hr_agent.py
```

Ask the engine's owner for the key, and keep it out of this repository. To set both variables in every new terminal, add the two `export` lines to your shell profile, such as `~/.zshrc`.

The gateway checks the key, and the engine answers every key holder as its one read-only API caller, whose group is `console-user` rather than the agent's. So through the gateway every script reads every source with `console-user` among its audiences: the HR agent's answers can draw on Google Calendar and Google Drive, which it can't read with its own token. Keeping each agent to its own sources needs its token, on an engine that isn't behind the gateway.

The same configuration in an MCP client, such as Claude Code or Claude Desktop:

```json
{
  "mcpServers": {
    "context-engine": {
      "url": "https://demo.apps.52-2-192-76.nip.io/v1/mcp",
      "headers": {
        "X-API-Key": "<the engine's API key>"
      }
    }
  }
}
```

## Ask questions

Run the scripts from the `hhm-consulting` folder:

```bash
python3 agents/hr_agent.py                                       # the HR questions in AGENTS.md
python3 agents/hr_agent.py "Which clients does Sara Lindgren look after?"
python3 agents/hr_agent.py "First question?" "Second question?"  # several, in one session
python3 agents/hr_agent.py --search agentic --details            # follow links; show the statements
python3 agents/hr_agent.py --json "..."                          # print the tool's JSON as it is
python3 agents/hr_agent.py --list-tools                          # show what the endpoint offers
```

The other agents run the same way: `agents/client_delivery_agent.py` and `agents/practice_management_agent.py`.

| Option | What it does |
| --- | --- |
| `--search deterministic` or `--search agentic` | The search to run; the engine's default when left out. An agentic search follows links across records, takes 40–90 s a question, and runs only on an engine that offers it. |
| `--limit 1-100` | How many statements a deterministic search returns. |
| `--details` | Also prints the statements the answer stands on, and their evidence. |
| `--json` | Prints the tool's JSON as it is. |
| `--list-tools` | Prints the endpoint's tools and their input schema, then stops. |
| `--help` | Lists every option. |

## What a script prints

For each question, the script prints the question and the engine's answer. With `--details`, or when the engine returns statements without an answer, it also prints:

- **Statements:** each as subject, relation and object, with the numbers of the evidence it stands on, and which search found them.
- **Evidence:** the source text behind the statements, cut to 240 characters.

When nothing the caller may read answers the question, the script says so, such as `Nothing the HR agent may read answers this.` When an agentic search runs out of steps, the script notes that the deterministic search's statements stand in.

Answers depend on the dataset the engine has loaded. The answers in [../AGENTS.md](../AGENTS.md) hold only for the story dataset, not for [../full-scale/](../full-scale/README.md).

The script exits with 0 when every question is answered, and with 1 when the engine refuses a question, such as one asking for a search it doesn't offer, or when the script can't connect or sign in.

## Chat with the HR agent

`hr_chat.py` makes the HR agent a chat agent. It serves a page where you ask as you would ask a colleague, follow up on the answers, and see what the agent asked the engine along the way.

```bash
pip install mcp==2.3.0 anthropic
export CONTEXT_ENGINE_MCP_URL=https://demo.apps.52-2-192-76.nip.io/v1/mcp
export CONTEXT_ENGINE_API_KEY=<the engine's API key>    # or HHM_HR_TOKEN, for a local engine
export ANTHROPIC_API_KEY=<a Claude API key>             # or run `ant auth login` once
python3 agents/hr_chat.py
```

Then open http://127.0.0.1:8080/. Each message is answered in three steps:

1. Claude, as Claude Opus 5.5, reads the message and the conversation so far. It knows it works for Anita Shah, and takes today as Friday, November 27, 2026, the records' date.
2. It asks the engine through `get_context`, as often as the message needs. It splits a question into focused queries, sends the ones that don't depend on each other together, and writes each with its dates and names in full, so "this month" reaches the engine as "November 2026".
3. It reads the engine's answers and evidence, does the arithmetic, and answers, naming the sources.

The page lists each query as it goes out: a tick when the engine answers, a dash when it finds nothing, and a cross when it can't be reached or refuses the credential. Click a query to see the engine's own answer.

| Option | What it does |
| --- | --- |
| `--today YYYY-MM-DD` | The day the agent takes as today; `2026-11-27`, the records' date, when left out. |
| `--search deterministic` or `--search agentic` | The search every engine call runs; the engine's default when left out. |
| `--host`, `--port` | Where the portal listens; `127.0.0.1` and `8080` when left out. |

- **The engine:** the portal connects as the question scripts do, with the same variables, and through the gateway with the same `console-user` caveat.
- **Conversations:** kept in memory, so restarting the portal clears them. New chat starts another.
- **Cost:** each message calls the Claude API a few times, once for each round of queries and once to answer. Requests opt into server-side fallback, so a request Claude declines is retried on another Claude model.
- **Access:** the portal has no sign-in, and anyone who can reach it asks with the agent's credentials, so keep it on `127.0.0.1`.

## Sample questions

Each agent can ask about anything in the sources it reads. The questions below show what those sources answer together, and what each source gives the answer. The first questions under each agent are its questions in [../AGENTS.md](../AGENTS.md), which the script asks when given none; AGENTS.md has their answers.

The engine isn't told today's date, and the records are as of Friday, November 27, 2026, not today. So the questions name their dates, such as "Tuesday, December 1, 2026" or "November 2026", rather than "next Tuesday" or "this month". Where it matters they name the person too, such as "Daniel Okafor" rather than "I", since the engine knows the caller's group, not who they are. Ask your own questions the same way. The HR agent's chat portal does this for you: ask it about "this month", and it asks the engine about November 2026.

The sources are the ones the agent reads with its own token. Through the API Platform gateway, every script reads every source with `console-user` among its audiences, so an answer there may draw on more.

### Client Delivery agent

Reads Salesforce, Google Drive and Google Calendar.

| Question | Sources | What each source gives |
| --- | --- | --- |
| What client meetings does Daniel Okafor have on Tuesday, December 1, 2026? | Google Calendar | Google Calendar: Daniel Okafor's appointments on Tuesday, December 1. |
| What should I know before the 09:30 steering call with Brightline Couriers on Tuesday, December 1, 2026? | Salesforce, Google Drive | Salesforce: the engagement's next step, the phase 1 report on December 4. Google Drive: the statement of work's 10% target, and the interim findings' 7% so far. |
| What was agreed at the last meeting with Corbel Furniture? | Google Calendar, Google Drive | Google Calendar: the last meeting, the growth strategy workshop on November 26. Google Drive: its notes, a long list of new markets and a shortlist to draft next. |
| Who is the contact at Mosswood Hotels, and how do I reach them? | Salesforce | Salesforce: the Contact on the Mosswood Hotels Account, Lena Brooks, Chief Operating Officer, with an email and phone. |
| What does the Juniper Bakery proposal cover, and when is it presented? | Google Drive, Google Calendar, Salesforce | Google Drive: the proposal's market check, site shortlist, opening budget and 9,000.00 fee. Google Calendar: the presentation on Thursday, December 3, at 10:00. Salesforce: the opportunity, at Proposal/Price Quote. |

### HR agent

Reads SAP SuccessFactors, Salesforce and PostgreSQL.

| Question | Sources | What each source gives |
| --- | --- | --- |
| Ahead of the monthly performance review, which consultant had the strongest month in November 2026? | SAP SuccessFactors, Salesforce, PostgreSQL | SAP SuccessFactors: the consultants and their employee ids. PostgreSQL: each consultant's clients, and the payments received in November. Salesforce: the engagements won in November. |
| Daniel Okafor has asked for two weeks' leave from January 18, 2027. Which clients would need cover? | SAP SuccessFactors, PostgreSQL, Salesforce | SAP SuccessFactors: Daniel's employee record. PostgreSQL: Daniel's current clients, and each consultant's load. Salesforce: Daniel's open opportunities that close during the leave. |
| Is the workload spread fairly across the consultants, or is anyone overloaded? | SAP SuccessFactors, PostgreSQL, Salesforce | SAP SuccessFactors: the consultants. PostgreSQL: each one's current clients. Salesforce: each one's open opportunities and their value. |
| Which clients does Sara Lindgren look after? | PostgreSQL, Salesforce | PostgreSQL: Sara's client ids in `consultants`. Salesforce: the Accounts they name, Juniper Bakery and Corbel Furniture. |
| Who joined HHM most recently, and which clients do they look after? | SAP SuccessFactors, PostgreSQL, Salesforce | SAP SuccessFactors: each employee's start date, the latest being Mateo Silva's, November 8, 2021. PostgreSQL: Mateo's client ids. Salesforce: the Account they name, Pellow Outdoor Gear. |

### Practice Management agent

Reads all five: Salesforce, PostgreSQL, Google Drive, Google Calendar and SAP SuccessFactors.

| Question | Sources | What each source gives |
| --- | --- | --- |
| I need a consultant on a client call on Tuesday, December 1, 2026, at 11:15. Who's free? | Google Calendar, PostgreSQL, SAP SuccessFactors | Google Calendar: each consultant's Tuesday appointments. PostgreSQL: which staff are consultants. SAP SuccessFactors: the staff, linked to the calendar by email. |
| How much did clients pay us in November 2026? | PostgreSQL, Salesforce | PostgreSQL: November's payments, with their amounts, dates and methods. Salesforce: the clients who made them. |
| What client milestones do we have between November 28 and December 7, 2026? | Salesforce, Google Drive, PostgreSQL | Salesforce: the engagements' next steps. Google Drive: the documents that set the dates, the statements of work and the Juniper Bakery proposal. PostgreSQL: the consultant on each client. |
| A new prospect wants an operations intro call on the afternoon of Tuesday, December 1, 2026. Who can take it, and when? | PostgreSQL, Google Calendar | PostgreSQL: the operations consultant, Daniel Okafor. Google Calendar: Daniel's Tuesday afternoon. |
| Who looks after Juniper Bakery? | PostgreSQL, Salesforce | PostgreSQL: the consultant whose client ids include Juniper Bakery, Sara Lindgren. Salesforce: Juniper Bakery's Account. |
| What's on the calendar with Pellow Outdoor Gear after November 27, 2026, and what are they signing? | Google Calendar, Google Drive, Salesforce | Google Calendar: the contract signing on November 30 and the call on December 1. Google Drive: the statement of work, a 12,000.00 team structure review paid in two parts after signing. Salesforce: the opportunity, at Negotiation/Review. |
