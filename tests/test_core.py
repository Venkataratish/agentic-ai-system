import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))

from agentic_system.core import SupportAgent, Ticket, ToolRegistry  # noqa: E402


class SupportAgentTests(unittest.TestCase):
    def test_locked_account_routes_to_identity_support(self) -> None:
        result = SupportAgent().run(
            Ticket(
                title="Account locked",
                description="I cannot sign in after resetting my password.",
            )
        )
        self.assertEqual(result.classification.category, "account_access")
        self.assertEqual(result.classification.queue, "identity-support")
        self.assertEqual(result.classification.priority, "high")

    def test_outage_is_urgent(self) -> None:
        result = SupportAgent().run(
            Ticket(title="Network outage", description="Urgent: the team cannot work.")
        )
        self.assertEqual(result.classification.priority, "urgent")

    def test_agent_stops_for_human_approval(self) -> None:
        result = SupportAgent().run(
            Ticket(title="Laptop battery", description="The laptop battery failed.")
        )
        self.assertTrue(result.requires_human_approval)
        self.assertFalse(result.sent)
        self.assertEqual(result.trace[-1].tool, "human_approval")
        self.assertEqual(result.trace[-1].status, "waiting")

    def test_trace_records_plan_in_order(self) -> None:
        result = SupportAgent().run(
            Ticket(title="Invoice question", description="This invoice charge looks wrong.")
        )
        self.assertEqual(
            [event.tool for event in result.trace],
            [
                "classify_ticket",
                "search_knowledge_base",
                "draft_response",
                "human_approval",
            ],
        )

    def test_unknown_tool_is_blocked(self) -> None:
        registry = ToolRegistry()
        with self.assertRaises(PermissionError):
            registry.call("send_email")


if __name__ == "__main__":
    unittest.main()
