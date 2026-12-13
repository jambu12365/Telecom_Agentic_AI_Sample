"""SMS alert tool (mock gateway: writes to a log file instead of sending)."""
import json
import re
from datetime import datetime

from config import SMS_LOG_FILE


def send_sms_alert(phone: str, message: str, alert_type: str = "GENERAL") -> dict:
    if not re.fullmatch(r"\+?\d{10,15}", phone or ""):
        return {"status": "failed", "reason": "Invalid phone number"}
    if not message or len(message) > 160:
        return {"status": "failed", "reason": "Message empty or longer than 160 chars"}

    record = {
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "phone": phone, "alert_type": alert_type, "message": message,
    }
    with open(SMS_LOG_FILE, "a", encoding="utf-8") as f:
        f.write(json.dumps(record) + "\n")
    return {"status": "sent", "phone": phone, "alert_type": alert_type}