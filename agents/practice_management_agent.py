"""Ask HHM Consulting's context engine questions as the Practice Management agent, through the engine's
MCP endpoint.

The Practice Management agent works for Helena Voss, Managing Partner. It signs in with a token whose one
group is `management`, so the engine answers from all five sources: Salesforce, PostgreSQL, Google
Drive, Google Calendar and SAP SuccessFactors (see AGENTS.md).

    export HHM_PRACTICE_MANAGEMENT_TOKEN=<the Practice Management agent's token>
    python3 agents/practice_management_agent.py                      # ask its questions in AGENTS.md
    python3 agents/practice_management_agent.py "Who looks after Juniper Bakery?"
    python3 agents/practice_management_agent.py --search agentic --details
    python3 agents/practice_management_agent.py --json "..."
"""

from mcp_agent import Agent, main

# The Practice Management agent's questions in AGENTS.md.
QUESTIONS = (
    "I need a consultant on a client call on Tuesday, December 1, 2026, at 11:15. Who's free?",
    "How much did clients pay us in November 2026?",
    "What client milestones do we have between November 28 and December 7, 2026?",
    "A new prospect wants an operations intro call on the afternoon of Tuesday, December 1, 2026. Who can take it, and when?",
)

if __name__ == "__main__":
    main(Agent("Practice Management agent", "HHM_PRACTICE_MANAGEMENT_TOKEN", QUESTIONS, __doc__))
