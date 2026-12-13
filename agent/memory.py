class Memory:
    """Short-term memory: records every tool call and its result."""

    def __init__(self):
        self.steps = []  # [{"tool":..., "args":..., "result":...}]

    def add(self, tool: str, args: dict, result: dict):
        self.steps.append({"tool": tool, "args": args, "result": result})

    def has(self, tool: str) -> bool:
        return any(s["tool"] == tool for s in self.steps)

    def get(self, tool: str) -> dict:
        for s in reversed(self.steps):
            if s["tool"] == tool:
                return s["result"]
        return {}