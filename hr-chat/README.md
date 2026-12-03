# HHM Consulting: HR chat

Chat with HHM Consulting's HR agent in your browser. It works for Anita Shah, HR Manager, and answers from SAP SuccessFactors, Salesforce and PostgreSQL.

## Run it

Needs Python 3.11 or later. From the `hhm-consulting` folder:

```bash
python3 -m venv .venv
.venv/bin/pip install -r hr-chat/requirements.txt

export CONTEXT_ENGINE_MCP_URL=https://demo.apps.52-2-192-76.nip.io/v1/mcp
export CONTEXT_ENGINE_API_KEY=<the engine's API key>     # make one on the demo's API tab
export OPENAI_API_KEY=<an OpenAI API key>
.venv/bin/python hr-chat/app.py
```

Then open http://127.0.0.1:8080/. The model is `gpt-5-mini`; to use another, add `--model gpt-5`. To use another port, add `--port 8090`.

## Questions to ask

Ask the way you'd say it: "this month" and "from January 18" both work, because the agent takes today as Friday, November 27, 2026, the records' date. The answers below are for the story dataset.

| Question | Sources | Answer |
| --- | --- | --- |
| Ahead of the monthly performance review, which consultant has had the strongest month? | SAP SuccessFactors, Salesforce, PostgreSQL | Daniel Okafor: 2 engagements won (Mosswood Hotels and Tallow Print Co.) and 16,500.00 received from Daniel's clients in November 2026. Sara Lindgren won 1 and received 12,000.00; Mateo Silva won none and received 2,000.00. |
| Daniel Okafor has asked for two weeks' leave from January 18. Which clients would need cover? | SAP SuccessFactors, PostgreSQL, Salesforce | Brightline Couriers, Mosswood Hotels and Tallow Print Co. Two of Daniel's open opportunities also close during the leave: Northlight Signs on January 22 and Ardent Logistics on January 29, 2027. |
| Is the workload spread fairly across the consultants, or is anyone overloaded? | SAP SuccessFactors, PostgreSQL, Salesforce | Daniel Okafor carries the most: 3 current clients and 6 open opportunities worth 69,500.00. Sara Lindgren has 2 clients and 4 open opportunities (40,500.00); Mateo Silva has 1 client and 4 open opportunities (44,500.00). |
| Which clients does Sara Lindgren look after? | PostgreSQL, Salesforce | Juniper Bakery and Corbel Furniture. |
| Who joined HHM most recently, and which clients do they look after? | SAP SuccessFactors, PostgreSQL, Salesforce | Mateo Silva, who joined on November 8, 2021, and looks after Pellow Outdoor Gear. |
| How much have Daniel Okafor's clients paid us this month? | PostgreSQL, Salesforce | 16,500.00: Mosswood Hotels 9,000.00 (November 12) and Tallow Print Co. 7,500.00 (November 24). |

You can follow up in the same chat, such as "Who could cover them?" after the leave question, or "How much have they paid us this month?" after Sara Lindgren's clients.
