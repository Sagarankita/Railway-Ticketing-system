class BookingAgent:
    """Entity object representing the agent making the booking."""

    def __init__(self, agent_id="AGT001", agent_name="Railway Booking Agent"):
        self.agent_id   = agent_id
        self.agent_name = agent_name

    def get_agent_details(self):
        """Return agent ID and name as a dict."""
        return {"agent_id": self.agent_id, "agent_name": self.agent_name}
