import json

from .base import Tool
from .customer_hub import get_bill_summary, get_customer_profile, get_usage_summary
from .network_status import check_network_status
from .sms_alert import send_sms_alert

_cid = {"customer_id": {"type": "string", "description": "e.g. C001"}}

TOOLS = {t.name: t for t in [
    Tool("get_customer_profile",
         "Get customer name, phone, plan and region. Call this first.",
         {"type": "object", "properties": _cid, "required": ["customer_id"]},
         get_customer_profile),
    Tool("get_usage_summary",
         "Get data usage and whether the customer is near their limit.",
         {"type": "object", "properties": _cid, "required": ["customer_id"]},
         get_usage_summary),
    Tool("get_bill_summary",
         "Get current bill amount, due date and payment status.",
         {"type": "object", "properties": _cid, "required": ["customer_id"]},
         get_bill_summary),
    Tool("check_network_status",
         "Check network outage status for a region.",
         {"type": "object",
          "properties": {"region": {"type": "string", "description": "e.g. Chennai"}},
          "required": ["region"]},
         check_network_status),
    Tool("send_sms_alert",
         "Send an SMS alert (max 160 chars) to a customer phone number.",
         {"type": "object",
          "properties": {
              "phone": {"type": "string"},
              "message": {"type": "string"},
              "alert_type": {"type": "string",
                             "enum": ["USAGE", "BILL", "OUTAGE", "GENERAL"]}},
          "required": ["phone", "message"]},
         send_sms_alert, sensitive=True),
]}


def get_tool_specs() -> list:
    return [t.spec() for t in TOOLS.values()]


def run_tool(name: str, args: dict) -> dict:
    tool = TOOLS.get(name)
    if not tool:
        return {"error": f"Unknown tool {name}"}
    try:
        return tool.func(**args)
    except Exception as e:  # never let a tool crash the agent
        return {"error": f"Tool failed: {e}"}


def to_json(result: dict) -> str:
    return json.dumps(result)