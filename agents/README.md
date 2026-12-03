# HHM Consulting: the agents

These scripts ask HHM Consulting's context engine questions as one of the three agents in [../AGENTS.md](../AGENTS.md). Each opens an MCP session with the engine, calls its one tool, `get_context`, once a question, and prints the engine's answer. With no question given, a script asks its agent's questions in AGENTS.md.

| Agent | Works for | Script | Token variable | Token group | Reads |
| --- | --- | --- | --- | --- | --- |
| Client Delivery agent | Daniel Okafor, Operations Consultant | `client_delivery_agent.py` | `HHM_CLIENT_DELIVERY_TOKEN` | `consultant` | Salesforce, Google Drive, Google Calendar |
| HR agent | Anita Shah, HR Manager | `hr_agent.py` | `HHM_HR_TOKEN` | `hr` | SAP SuccessFactors, Salesforce, PostgreSQL |
| Practice Management agent | Helena Voss, Managing Partner | `practice_management_agent.py` | `HHM_PRACTICE_MANAGEMENT_TOKEN` | `management` | All five |

`mcp_agent.py` is the client the three share: it signs in, calls the tool, and prints the result. The agent scripts only name the agent, its token variable and its questions.

## Requirements

- Python 3.11 or later.
- The MCP Python SDK: `pip install mcp==2.3.0`. Or run the scripts with the engine's own environment, `engine/.venv/bin/python` in the context engine repository, which has it already.
- An engine with the HHM Consulting data loaded, as [../LOAD.md](../LOAD.md) sets up.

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

Answers depend on the dataset the engine has loaded. The answers in [../AGENTS.md](../AGENTS.md) hold only for the story dataset, not for [../large/](../large/README.md).

The script exits with 0 when every question is answered, and with 1 when the engine refuses a question, such as one asking for a search it doesn't offer, or when the script can't connect or sign in.

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| `Can't reach http://127.0.0.1:8001/v1/mcp: ConnectError(...). Is the engine running?` | `CONTEXT_ENGINE_MCP_URL` isn't set, so the script tries a local engine, and none is running. | Start the local engine, or set `CONTEXT_ENGINE_MCP_URL` to the engine you mean, with `CONTEXT_ENGINE_API_KEY` for one behind the gateway. |
| `Can't reach <url>: ...` | The endpoint is down, or the URL is wrong. | Check the URL ends in `/v1/mcp`, and that the engine is up. |
| `<url> returned an error: Server returned an error response` | The endpoint answered with an error status the script doesn't name, such as 502 when the gateway's proxy can't reach the engine behind it. | Check the status with `curl -s -o /dev/null -w '%{http_code}\n' -X POST <url>`. A 502 means the engine is down: wait for it, or ask its owner. |
| `Set HHM_HR_TOKEN, or CONTEXT_ENGINE_API_KEY ...` | Neither the agent's token nor an API key is set. | Set one of them. |
| `<url> refused the request (401): it doesn't accept ...` | The engine or gateway doesn't accept that token or key. | Check the value, and that it belongs to this engine. |
| `<url> refused the request (403): ... may not read this engine` | The token or key is valid but can't read this engine. | Use a token or key that this engine allows. |
| `Install the MCP Python SDK first: pip install mcp==2.3.0` | The Python running the script doesn't have the MCP SDK. | Install it, or run the script with the context engine repository's `engine/.venv/bin/python`. |
