# HHM Consulting: HR chat

Ask HHM Consulting's context engine questions in your browser, as the HR agent. Each question goes straight to the engine's MCP endpoint, and the page shows the engine's answer.

![The HR chat's start page, with the questions it suggests](images/start-page.png)

## Run it

Needs Python 3.11 or later. From the `hhm-consulting` folder, put the engine's API key in `hr-chat/.env` once. Make the key on the API tab of the admin app, https://admin.apps.52-2-192-76.nip.io/.

```bash
cp hr-chat/.env.example hr-chat/.env     # then fill in CONTEXT_ENGINE_API_KEY
```

Then start it, and open http://127.0.0.1:8090/:

```bash
hr-chat/run.sh
```

The first run installs the packages, so it takes a minute.

## Questions to ask

The engine doesn't know today's date, so name dates in full: "November 2026" rather than "this month". The records are as of November 27, 2026, and the answers below are for the story dataset.

| Question | Sources | Answer |
| --- | --- | --- |
| Ahead of the monthly performance review, which consultant had the strongest month in November 2026? | SAP SuccessFactors, Salesforce, PostgreSQL | Daniel Okafor: 2 engagements won (Mosswood Hotels and Tallow Print Co.) and 16,500.00 received from Daniel's clients. Sara Lindgren won 1 and received 12,000.00; Mateo Silva won none and received 2,000.00. |
| Daniel Okafor has asked for two weeks' leave from January 18, 2027. Which clients would need cover? | SAP SuccessFactors, PostgreSQL, Salesforce | Brightline Couriers, Mosswood Hotels and Tallow Print Co. Two of Daniel's open opportunities also close during the leave: Northlight Signs on January 22 and Ardent Logistics on January 29. |
| Is the workload spread fairly across the consultants, or is anyone overloaded? | SAP SuccessFactors, PostgreSQL, Salesforce | Daniel Okafor carries the most: 3 current clients and 6 open opportunities worth 69,500.00. Sara Lindgren has 2 clients and 4 open opportunities (40,500.00); Mateo Silva has 1 client and 4 open opportunities (44,500.00). |
| Which clients does Sara Lindgren look after? | PostgreSQL, Salesforce | Juniper Bakery and Corbel Furniture. |
| Who joined HHM most recently, and which clients do they look after? | SAP SuccessFactors, PostgreSQL, Salesforce | Mateo Silva, who joined on November 8, 2021, and looks after Pellow Outdoor Gear. |
| How much did Daniel Okafor's clients pay us in November 2026? | PostgreSQL, Salesforce | 16,500.00: Mosswood Hotels 9,000.00 (November 12) and Tallow Print Co. 7,500.00 (November 24). |

Click a suggested question, or type your own, and the engine's answer appears under it:

![The engine's answer to the strongest-month question](images/answer.png)

For a question that links records across sources, `hr-chat/run.sh --search agentic` has the engine follow the links, in 40–90 s a question.
