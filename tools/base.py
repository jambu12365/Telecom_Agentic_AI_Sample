from dataclasses import dataclass
from typing import Callable


@dataclass
class Tool:
    name: str
    description: str
    input_schema: dict
    func: Callable
    sensitive: bool = False  # sensitive tools need human approval

    def spec(self) -> dict:
        """Tool definition in the format LLM APIs expect."""
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.input_schema,
            },
        }