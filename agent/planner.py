"""Planners decide the NEXT step. Two implementations share one interface:
   - RuleBasedPlanner: works offline (keyword intent detection)
   - LLMPlanner: a real LLM chooses tools (function calling)
Decision format:
   {"action": "tool", "name": str, "args": dict, "id": str|None}
   {"action": "final", "answer": str}
"""
import json
import re

import config
from tools import get_tool_specs, to_json


def _tool(name, args, tid=None):
    return {"action": "tool", "name": name, "args": args, "id": tid}


def _final(text):
    return {"action": "final", "answer": text}


class RuleBasedPlanner:
    INTENTS = {
        "usage": ["usage", "data", "consum", "quota"],
        "bill": ["bill", "due", "payment", "invoice"],
        "network": ["network", "outage", "signal", "coverage", "down"],
        "sms": ["sms", "alert", "notify", "text", "message"],
    }

    def reset(self, query: str):
        self.query = query.lower()
        self.intents = {k for k, words in self.INTENTS.items()
                        if any(w in self.query for w in words)}
        m = re.search(r"\bC\d{3}\b", query, re.IGNORECASE)
        self.cid = m.group(0).upper() if m else None
        # default behaviour when no clear intent
        if not (self.intents - {"sms"}):
            self.intents.add("usage")

    def observe(self, decision, result):
        pass

    def next_step(self, memory):
        if not self.cid:
            return _final("Please include a customer ID, e.g. C001.")

        if not memory.has("get_customer_profile"):
            return _tool("get_customer_profile", {"customer_id": self.cid})
        profile = memory.get("get_customer_profile")
        if "error" in profile:
            return _final(profile["error"])

        if "usage" in self.intents and not memory.has("get_usage_summary"):
            return _tool("get_usage_summary", {"customer_id": self.cid})
        if "bill" in self.intents and not memory.has("get_bill_summary"):
            return _tool("get_bill_summary", {"customer_id": self.cid})
        if "network" in self.intents and not memory.has("check_network_status"):
            return _tool("check_network_status", {"region": profile["region"]})

        if "sms" in self.intents and not memory.has("send_sms_alert"):
            alert_type, msg = self._build_sms(profile, memory)
            if msg:
                return _tool("send_sms_alert", {
                    "phone": profile["phone"], "message": msg,
                    "alert_type": alert_type})

        return _final(self._summary(profile, memory))

    # ---- helpers ----
    def _build_sms(self, profile, memory):
        name = profile["name"].split()[0]
        usage, bill, net = (memory.get("get_usage_summary"),
                            memory.get("get_bill_summary"),
                            memory.get("check_network_status"))
        if net.get("status") == "DEGRADED":
            return "OUTAGE", f"Hi {name}, network issue in {net['region']}: {net['details']}. Sorry for the inconvenience."[:160]
        if usage.get("near_limit"):
            return "USAGE", f"Hi {name}, you have used {usage['usage_percent']}% of your data. Consider a top-up."[:160]
        if bill.get("status") == "UNPAID":
            return "BILL", f"Hi {name}, your bill of Rs.{bill['amount']} is due on {bill['due_date']}."[:160]
        return None, None

    def _summary(self, profile, memory):
        lines = [f"Customer: {profile['name']} | Plan: {profile['plan']} | Region: {profile['region']}"]
        u, b, n = (memory.get("get_usage_summary"), memory.get("get_bill_summary"),
                   memory.get("check_network_status"))
        if u:
            lines.append(f"Usage: {u['data_used_gb']}/{u['data_limit_gb']} GB ({u['usage_percent']}%)"
                         + (" - NEAR LIMIT" if u["near_limit"] else ""))
        if b:
            lines.append(f"Bill: Rs.{b['amount']} due {b['due_date']} [{b['status']}]")
        if n:
            lines.append(f"Network: {n['status']} - {n['details']}")
        s = memory.get("send_sms_alert")
        if s:
            lines.append(f"SMS: {s.get('status')} ({s.get('alert_type', s.get('reason', ''))})")
        elif "sms" in self.intents:
            lines.append("SMS: not sent (nothing alert-worthy found, or declined)")
        return "\n".join(lines)


class LLMPlanner:
    SYSTEM = (
        "You are a telecom customer-care agent. Use the tools to answer. "
        "Always fetch the customer profile first. Check usage, bill or network only "
        "when relevant. Send an SMS only if the user asks for it, keep it under 160 "
        "characters, and pick a matching alert_type. If a tool result says the user "
        "declined, do not retry. Finish with a short, clear summary."
    )

    def __init__(self):
        import openai  # imported here so offline mode needs no package
        self.client = openai.OpenAI(api_key=config.OPENAI_API_KEY)
        self.messages = []

    def reset(self, query: str):
        self.messages = [
            {"role": "system", "content": self.SYSTEM},
            {"role": "user", "content": query},
        ]

    def observe(self, decision, result):
        self.messages.append({
            "role": "tool",
            "tool_call_id": decision["id"],
            "content": to_json(result),
        })

    def next_step(self, memory):
        resp = self.client.chat.completions.create(
            model=config.LLM_MODEL, max_tokens=1000,
            tools=get_tool_specs(), messages=self.messages,
            tool_choice="auto", parallel_tool_calls=False)
        message = resp.choices[0].message

        if message.tool_calls:
            call = message.tool_calls[0]
            self.messages.append({
                "role": "assistant",
                "content": message.content,
                "tool_calls": [{
                    "id": call.id,
                    "type": "function",
                    "function": {
                        "name": call.function.name,
                        "arguments": call.function.arguments,
                    },
                }],
            })
            args = json.loads(call.function.arguments)
            if not isinstance(args, dict):
                raise ValueError("OpenAI returned tool arguments that were not an object.")
            return _tool(call.function.name, args, call.id)

        self.messages.append({"role": "assistant", "content": message.content})
        return _final(message.content or "Done.")