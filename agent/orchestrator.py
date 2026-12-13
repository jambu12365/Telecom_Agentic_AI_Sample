"""Orchestrator: runs the agent loop  PLAN -> (approve) -> ACT -> OBSERVE -> repeat."""
from typing import Callable, Optional

import config
from tools import TOOLS, run_tool

from .memory import Memory


class Orchestrator:
    def __init__(self, planner, auto_approve: bool = False,
                 approval_handler: Optional[Callable[[str, dict], bool]] = None,
                 verbose: bool = True):
        self.planner = planner
        self.auto_approve = auto_approve
        self.approval_handler = approval_handler
        self.verbose = verbose

    def _approved(self, name, args) -> bool:
        """Human-in-the-loop guardrail for sensitive actions (e.g. SMS)."""
        if self.auto_approve:
            return True
        if self.approval_handler:
            return self.approval_handler(name, args)
        if self.verbose:
            print(f"   ⚠  Approval needed for '{name}': {args}")
        return input("   Approve? (y/n): ").strip().lower() == "y"

    def run(self, query: str) -> str:
        memory = Memory()
        self.planner.reset(query)
        if self.verbose:
            print(f"\n🧑 User: {query}\n")

        for step in range(1, config.MAX_STEPS + 1):
            decision = self.planner.next_step(memory)

            if decision["action"] == "final":
                if self.verbose:
                    print(f"\n🤖 Agent:\n{decision['answer']}\n")
                return decision["answer"]

            name, args = decision["name"], decision["args"]
            if self.verbose:
                print(f"[Step {step}] 🔧 {name}({args})")

            if TOOLS[name].sensitive and not self._approved(name, args):
                result = {"status": "cancelled", "reason": "user declined"}
            else:
                result = run_tool(name, args)

            if self.verbose:
                print(f"          ↳ {result}")
            memory.add(name, args, result)
            self.planner.observe(decision, result)

        msg = "Stopped: reached maximum steps."
        if self.verbose:
            print(f"\n🤖 Agent: {msg}\n")
        return msg