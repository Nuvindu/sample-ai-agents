"""Ask HHM Consulting's context engine questions as the Client Delivery agent, through the engine's MCP
endpoint.

The Client Delivery agent works for Daniel Okafor, Operations Consultant. It signs in with a token whose
one group is `consultant`, so the engine answers only from what client work needs: Salesforce, Google
Drive and Google Calendar, never PostgreSQL or SAP SuccessFactors (see AGENTS.md).

    export HHM_CLIENT_DELIVERY_TOKEN=<the Client Delivery agent's token>
    python3 agents/client_delivery_agent.py                          # ask its questions in AGENTS.md
    python3 agents/client_delivery_agent.py "What was agreed at the last meeting with Corbel Furniture?"
    python3 agents/client_delivery_agent.py --search agentic --details
    python3 agents/client_delivery_agent.py --json "..."
"""

from mcp_agent import Agent, main

# The Client Delivery agent's questions in AGENTS.md.
QUESTIONS = (
    "What client meetings does Daniel Okafor have on Tuesday, December 1, 2026?",
    "What should I know before the 09:30 steering call with Brightline Couriers on Tuesday, December 1, 2026?",
)

if __name__ == "__main__":
    main(Agent("Client Delivery agent", "HHM_CLIENT_DELIVERY_TOKEN", QUESTIONS, __doc__))
