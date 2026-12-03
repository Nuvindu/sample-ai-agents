"""Ask HHM Consulting's context engine questions as the HR agent, through the engine's MCP endpoint.

The HR agent works for Anita Shah, HR Manager. It signs in with a token whose one group is `hr`, so the
engine answers only from what HR may read: SAP SuccessFactors, Salesforce and PostgreSQL, never Google
Drive or Google Calendar (see AGENTS.md).

    export HHM_HR_TOKEN=<the HR agent's token>
    python3 agents/hr_agent.py                                       # ask the HR questions in AGENTS.md
    python3 agents/hr_agent.py "Which clients does Sara Lindgren look after?"
    python3 agents/hr_agent.py --search agentic --details            # follow links; show the statements
    python3 agents/hr_agent.py --json "..."                          # print the tool's JSON as it is
    python3 agents/hr_agent.py --list-tools                          # show what the endpoint offers
"""

from mcp_agent import Agent, main

# The HR agent's questions in AGENTS.md.
QUESTIONS = (
    "Ahead of the monthly performance review, which consultant had the strongest month in November 2026?",
    "Daniel Okafor has asked for two weeks' leave from January 18, 2027. Which clients would need cover?",
    "Is the workload spread fairly across the consultants, or is anyone overloaded?",
)

if __name__ == "__main__":
    main(Agent("HR agent", "HHM_HR_TOKEN", QUESTIONS, __doc__))
