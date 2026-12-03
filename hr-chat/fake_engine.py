"""A stand-in context engine for working on the HR chat without a real one.

It serves get_context over MCP at /v1/mcp, behind an X-API-Key check like the API Platform gateway's, and
answers from a few facts of the story dataset: each consultant's clients, November's payments, the
engagements won in November, and when each person joined. Anything else finds nothing. It prints every
query it receives, so you can see what the agent asks.

    python3 hr-chat/fake_engine.py                               # listens on 127.0.0.1:8765
    export CONTEXT_ENGINE_MCP_URL=http://127.0.0.1:8765/v1/mcp
    export CONTEXT_ENGINE_API_KEY=dev-key
    python3 hr-chat/app.py
"""

import argparse

import uvicorn
from mcp.server.mcpserver import MCPServer
from mcp.server.transport_security import TransportSecuritySettings

KEY = "dev-key"

# Each topic: the words that find it, the engine's answer, and the evidence behind it.
TOPICS = [
    (("client", "consultant", "look after", "looks after"),
     "Daniel Okafor (employee 1002) looks after Brightline Couriers, Mosswood Hotels and Tallow Print Co. Sara "
     "Lindgren (1003) looks after Juniper Bakery and Corbel Furniture. Mateo Silva (1004) looks after Pellow "
     "Outdoor Gear.",
     ["consultants: 1002, Daniel Okafor, Operations, clients 001A01 Brightline Couriers, 001A02 Mosswood Hotels, 001A06 Tallow Print Co.",
      "consultants: 1003, Sara Lindgren, Strategy, clients 001A03 Juniper Bakery, 001A04 Corbel Furniture",
      "consultants: 1004, Mateo Silva, People and organisation, clients 001A05 Pellow Outdoor Gear"]),
    (("paid", "pay", "received", "transaction", "revenue"),
     "Payments in November 2026: Pellow Outdoor Gear 2,000.00 (November 2), Corbel Furniture 12,000.00 (November "
     "9), Mosswood Hotels 9,000.00 (November 12, card) and Tallow Print Co. 7,500.00 (November 24). Brightline "
     "Couriers paid 7,500.00 on October 27, 2026.",
     ["transactions: T-498, Brightline Couriers, 7,500.00, 2026-10-27, bank transfer",
      "transactions: T-501, Pellow Outdoor Gear, 2,000.00, 2026-11-02, bank transfer",
      "transactions: T-502, Corbel Furniture, 12,000.00, 2026-11-09, bank transfer",
      "transactions: T-503, Mosswood Hotels, 9,000.00, 2026-11-12, card",
      "transactions: T-504, Tallow Print Co., 7,500.00, 2026-11-24, bank transfer"]),
    (("won", "win", "engagement", "opportunit"),
     "Engagements won in November 2026: Corbel Furniture growth strategy (November 6, 24,000.00), Mosswood Hotels "
     "staffing model review (November 10, 18,000.00) and Tallow Print Co. print floor efficiency (November 19, "
     "15,000.00).",
     ["Opportunity: Corbel Furniture: growth strategy, Closed Won, 2026-11-06, 24,000.00",
      "Opportunity: Mosswood Hotels: staffing model review, Closed Won, 2026-11-10, 18,000.00",
      "Opportunity: Tallow Print Co.: print floor efficiency, Closed Won, 2026-11-19, 15,000.00"]),
    (("join", "start", "hired", "employee", "staff"),
     "Start dates: Helena Voss, March 2, 2015; Anita Shah, October 1, 2018; Daniel Okafor, June 3, 2019; Sara "
     "Lindgren, January 13, 2020; Mateo Silva, November 8, 2021.",
     ["SAP SuccessFactors: 1001 Helena Voss, Managing Partner, start 2015-03-02",
      "SAP SuccessFactors: 1005 Anita Shah, HR Manager, start 2018-10-01",
      "SAP SuccessFactors: 1002 Daniel Okafor, start 2019-06-03",
      "SAP SuccessFactors: 1003 Sara Lindgren, start 2020-01-13",
      "SAP SuccessFactors: 1004 Mateo Silva, start 2021-11-08"]),
]

# WARNING keeps the MCP SDK's session messages out of the queries this prints.
server = MCPServer("fake-engine", log_level="WARNING")


@server.tool()
def get_context(query: str, search: str | None = None, limit: int | None = None) -> dict:
    """Answer from HHM Consulting's sources."""

    print(f"query: {query}", flush=True)
    lowered = query.lower()
    found = [(answer, evidence) for words, answer, evidence in TOPICS if any(w in lowered for w in words)]
    if not found:
        return {"state": "insufficient_evidence", "answer": "", "statements": [], "evidence": [], "search": "deterministic"}
    evidence = [text for _, texts in found for text in texts]
    return {
        "state": "answered",
        "answer": " ".join(answer for answer, _ in found),
        "search": "deterministic",
        "statements": [{"n": 1, "subject": "HHM Consulting", "relation": "has records", "object": "the answer",
                        "evidence": list(range(1, len(evidence) + 1))}],
        "evidence": [{"n": i + 1, "text": text} for i, text in enumerate(evidence)],
    }


mcp_app = server.streamable_http_app(streamable_http_path="/v1/mcp", stateless_http=True,
                                     transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=False))


async def gateway(scope, receive, send):
    """Refuse a request without the key, as the gateway does."""

    if scope["type"] == "http" and dict(scope["headers"]).get(b"x-api-key") != KEY.encode():
        await send({"type": "http.response.start", "status": 401, "headers": [(b"content-type", b"application/json")]})
        await send({"type": "http.response.body", "body": b'{"detail": "Send a valid key in the X-API-Key header."}'})
        return
    await mcp_app(scope, receive, send)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--port", type=int, default=8765, help="the port to listen on")
    args = parser.parse_args()
    print(f"Fake engine: http://127.0.0.1:{args.port}/v1/mcp, key {KEY}", flush=True)
    uvicorn.run(gateway, host="127.0.0.1", port=args.port, log_level="warning")
