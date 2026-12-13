import argparse

import config
from agent.orchestrator import Orchestrator
from agent.planner import LLMPlanner, RuleBasedPlanner


def build_planner(mode: str):
    if mode == "llm":
        if not config.OPENAI_API_KEY:
            print("No OPENAI_API_KEY found, falling back to offline mode.")
            return RuleBasedPlanner()
        return LLMPlanner()
    return RuleBasedPlanner()


def main():
    parser = argparse.ArgumentParser(description="Telecom Agentic AI demo")
    parser.add_argument("--mode", choices=["rule", "llm"], default="rule")
    parser.add_argument("--auto-approve", action="store_true",
                        help="Skip approval prompt for SMS")
    args = parser.parse_args()

    agent = Orchestrator(build_planner(args.mode), auto_approve=args.auto_approve)
    print("Telecom Agent ready. Type 'exit' to quit.")
    print("Try: Check usage for C001 and send an SMS alert")

    while True:
        query = input("\nYou> ").strip()
        if query.lower() in ("exit", "quit"):
            break
        if query:
            agent.run(query)


if __name__ == "__main__":
    main()