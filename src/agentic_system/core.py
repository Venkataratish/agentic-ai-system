"""A small, auditable agent workflow for support tickets.

Version 1 uses deterministic planning and allowlisted tools. It classifies a
ticket, searches a local knowledge base, drafts a response, and stops for
human approval. It never sends a message or performs an external action.
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from typing import Callable

CATEGORY_RULES: dict[str, tuple[str, ...]] = {
    "account_access": ("password", "locked", "login", "sign in", "mfa", "authentication"),
    "network": ("wi-fi", "wifi", "network", "internet", "vpn", "connection"),
    "hardware": ("laptop", "monitor", "keyboard", "mouse", "printer", "battery"),
    "software": ("install", "software", "license", "application", "update"),
    "billing": ("invoice", "billing", "payment", "charge", "refund"),
}

URGENT_TERMS = ("outage", "urgent", "cannot work", "can't work", "security incident", "breach")
HIGH_TERMS = ("locked", "deadline", "today", "blocked", "not working", "failed")

KNOWLEDGE_BASE: dict[str, str] = {
    "account_access": (
        "Ask the user to try the identity portal password reset with MFA. "
        "If the account remains locked, verify identity before unlocking it."
    ),
    "network": (
        "Ask the user to restart the device, forget the office network, and "
        "reconnect. Request the asset number, location, and exact error if it continues."
    ),
    "hardware": (
        "Collect the asset number, symptoms, and any error lights or messages. "
        "Arrange a replacement if basic checks do not restore the device."
    ),
    "software": (
        "Confirm the business reason, manager approval, license availability, "
        "and security review before installation."
    ),
    "billing": (
        "Verify the invoice number and amount, then route the case to billing "
        "for review before promising a refund or correction."
    ),
    "general": (
        "Ask for the affected system, exact error, business impact, and when "
        "the problem started so the ticket can be routed correctly."
    ),
}

QUEUE_BY_CATEGORY = {
    "account_access": "identity-support",
    "network": "network-support",
    "hardware": "device-support",
    "software": "application-support",
    "billing": "billing-support",
    "general": "service-desk",
}


@dataclass(frozen=True)
class Ticket:
    title: str
    description: str
    requester: str = "employee"

    @property
    def text(self) -> str:
        return f"{self.title} {self.description}".lower()


@dataclass(frozen=True)
class Classification:
    category: str
    priority: str
    queue: str
    matched_terms: list[str]


@dataclass
class TraceEvent:
    step: int
    tool: str
    status: str
    detail: str


@dataclass
class AgentResult:
    ticket: Ticket
    classification: Classification
    knowledge: str
    draft_response: str
    requires_human_approval: bool = True
    sent: bool = False
    trace: list[TraceEvent] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


class ToolRegistry:
    """An allowlist of tools the agent may call."""

    def __init__(self) -> None:
        self._tools: dict[str, Callable[..., object]] = {}

    def register(self, name: str, function: Callable[..., object]) -> None:
        if not re.fullmatch(r"[a-z][a-z0-9_]*", name):
            raise ValueError(f"Invalid tool name: {name}")
        self._tools[name] = function

    def call(self, name: str, *args: object, **kwargs: object) -> object:
        if name not in self._tools:
            raise PermissionError(f"Tool is not allowlisted: {name}")
        return self._tools[name](*args, **kwargs)

    @property
    def names(self) -> list[str]:
        return sorted(self._tools)


def classify_ticket(ticket: Ticket) -> Classification:
    """Classify a ticket with transparent keyword rules."""
    best_category = "general"
    best_matches: list[str] = []

    for category, terms in CATEGORY_RULES.items():
        matches = [term for term in terms if term in ticket.text]
        if len(matches) > len(best_matches):
            best_category = category
            best_matches = matches

    if any(term in ticket.text for term in URGENT_TERMS):
        priority = "urgent"
    elif any(term in ticket.text for term in HIGH_TERMS):
        priority = "high"
    else:
        priority = "normal"

    return Classification(
        category=best_category,
        priority=priority,
        queue=QUEUE_BY_CATEGORY[best_category],
        matched_terms=best_matches,
    )


def search_knowledge_base(category: str) -> str:
    return KNOWLEDGE_BASE.get(category, KNOWLEDGE_BASE["general"])


def draft_response(ticket: Ticket, classification: Classification, knowledge: str) -> str:
    return (
        f"Hi {ticket.requester}, thanks for reporting this. "
        f"We have routed your {classification.category.replace('_', ' ')} request "
        f"to {classification.queue} with {classification.priority} priority. "
        f"Next step: {knowledge} "
        "A support specialist will review this draft before anything is sent."
    )


class SupportAgent:
    """Runs a bounded plan and records every tool call in a trace."""

    PLAN = ("classify_ticket", "search_knowledge_base", "draft_response")

    def __init__(self, max_steps: int = 5) -> None:
        if max_steps < len(self.PLAN):
            raise ValueError("max_steps is smaller than the required plan")
        self.max_steps = max_steps
        self.tools = ToolRegistry()
        self.tools.register("classify_ticket", classify_ticket)
        self.tools.register("search_knowledge_base", search_knowledge_base)
        self.tools.register("draft_response", draft_response)

    def run(self, ticket: Ticket) -> AgentResult:
        trace: list[TraceEvent] = []

        def call(step: int, name: str, detail: str, *args: object) -> object:
            if step > self.max_steps:
                raise RuntimeError("Agent step limit exceeded")
            result = self.tools.call(name, *args)
            trace.append(TraceEvent(step=step, tool=name, status="ok", detail=detail))
            return result

        classification = call(
            1, "classify_ticket", "Determine category, priority, and queue", ticket
        )
        assert isinstance(classification, Classification)

        knowledge = call(
            2,
            "search_knowledge_base",
            f"Find guidance for {classification.category}",
            classification.category,
        )
        assert isinstance(knowledge, str)

        draft = call(
            3,
            "draft_response",
            "Draft a response for human review",
            ticket,
            classification,
            knowledge,
        )
        assert isinstance(draft, str)

        trace.append(
            TraceEvent(
                step=4,
                tool="human_approval",
                status="waiting",
                detail="Stop before sending or changing external systems",
            )
        )

        return AgentResult(
            ticket=ticket,
            classification=classification,
            knowledge=knowledge,
            draft_response=draft,
            requires_human_approval=True,
            sent=False,
            trace=trace,
        )
