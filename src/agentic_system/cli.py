"""Command-line interface for the support agent."""

from __future__ import annotations

import argparse
import json

from .core import SupportAgent, Ticket


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run the support-ticket agent.")
    parser.add_argument("--title", default="Account locked")
    parser.add_argument(
        "--description",
        default="I cannot sign in because my account is locked after a password reset.",
    )
    parser.add_argument("--requester", default="employee")
    return parser


def main() -> None:
    args = build_parser().parse_args()
    result = SupportAgent().run(
        Ticket(title=args.title, description=args.description, requester=args.requester)
    )
    print(json.dumps(result.to_dict(), indent=2))


if __name__ == "__main__":
    main()
