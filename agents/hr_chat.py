"""Chat with HHM Consulting's HR agent in a web portal.

The HR agent works for Anita Shah, HR Manager. Claude reads each message, asks the context engine through
its MCP endpoint as often as the message needs, and answers. With its own token, whose one group is `hr`,
the engine answers only from what HR may read: SAP SuccessFactors, Salesforce and PostgreSQL (see
AGENTS.md). The agent takes today as November 27, 2026, the records' date, so "this month" is November
2026 and "next Tuesday" is December 1.

    export HHM_HR_TOKEN=<the HR agent's token>                   # or CONTEXT_ENGINE_API_KEY, as for hr_agent.py
    export ANTHROPIC_API_KEY=<a Claude API key>                  # or run `ant auth login`
    python3 agents/hr_chat.py                                    # then open http://127.0.0.1:8080/
    python3 agents/hr_chat.py --port 8090 --search agentic
"""

from chat_agent import ChatAgent, main

# The HR questions in AGENTS.md as a person would ask them, with the dates left for the agent to work out.
SUGGESTIONS = (
    "Ahead of the monthly performance review, which consultant has had the strongest month?",
    "Daniel Okafor has asked for two weeks' leave from January 18. Which clients would need cover?",
    "Is the workload spread fairly across the consultants, or is anyone overloaded?",
    "Which clients does Sara Lindgren look after?",
)

if __name__ == "__main__":
    main(ChatAgent(
        name="HR agent",
        works_for="Anita Shah, HR Manager",
        token_var="HHM_HR_TOKEN",
        sources="SAP SuccessFactors (staff), Salesforce (clients, contacts and engagements) and PostgreSQL "
                "(client payments, and each consultant's clients)",
        role="You help with people matters: workload, leave cover, performance and who looks after which clients.",
        suggestions=SUGGESTIONS,
        doc=__doc__,
    ))
