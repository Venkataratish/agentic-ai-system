# Agentic AI System

![Project card](card.png)

[![CI](https://github.com/Venkataratish/agentic-ai-system/actions/workflows/tests.yml/badge.svg)](https://github.com/Venkataratish/agentic-ai-system/actions/workflows/tests.yml) [![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE) ![Python](https://img.shields.io/badge/language-Python-blue.svg)

## Evaluation / Proof

| Item | Result |
| --- | --- |
| Tests | 5 passing |
| Human approval | Required before send |
| Tools | Allowlisted tools + execution trace |
| Planning | Deterministic — no LLM yet |

A small, auditable agent workflow for employee support tickets. The agent
classifies a ticket, searches a local knowledge base, drafts a response, and
stops for human approval before anything is sent.

> **Current status:** Version 1 uses deterministic planning and transparent
> keyword rules, not an LLM. That makes every decision testable and shows the
> agent architecture clearly: a bounded plan, allowlisted tools, an execution
> trace, and a human-approval guardrail. LLM planning is a planned next step,
> not a feature claimed by this version.

## Agent workflow

```text
Support ticket
    -> classify_ticket        category, priority, queue
    -> search_knowledge_base  approved local guidance
    -> draft_response         response draft
    -> human_approval         stop and wait
```

## Safety design

- **Allowlisted tools:** the agent can call only registered tools.
- **Bounded execution:** the plan has a maximum step limit.
- **No external actions:** version 1 cannot send email or modify a ticket system.
- **Human approval:** every result is marked `requires_human_approval: true`
  and `sent: false`.
- **Audit trace:** each tool call is recorded in order with its purpose.

## Run it

Python 3.11 or newer is required. There are no third-party dependencies.

```bash
PYTHONPATH=src python -m agentic_system
```

Try another ticket:

```bash
PYTHONPATH=src python -m agentic_system \
  --title "Office Wi-Fi outage" \
  --description "Urgent network outage. The team cannot work." \
  --requester "team lead"
```

The output is JSON containing the classification, knowledge-base guidance,
draft response, approval state, and full trace.

## Run tests

```bash
python -m unittest discover -s tests -v
```

## Project structure

```text
data/sample_tickets.json   Example support tickets
src/agentic_system/        Agent, tools, guardrails, trace, and CLI
tests/                     Unit tests
```

## Limitations

- Keyword classification can miss wording that a trained model would catch.
- The knowledge base is small and stored in code.
- The planner follows a fixed workflow instead of choosing steps dynamically.
- No real ticketing, email, or identity system is connected.

## Roadmap

- [ ] Replace keyword classification with an evaluated ML or LLM classifier.
- [ ] Connect the knowledge-base tool to the Enterprise RAG Assistant.
- [ ] Add an LLM planner that can only choose allowlisted tools.
- [ ] Add evaluation cases for routing, priority, and unsafe requests.
- [ ] Add a review UI for approving, editing, or rejecting drafts.
- [ ] Integrate a real ticketing system behind explicit approval controls.
