import os

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # dotenv is optional for offline mode

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
LLM_MODEL = os.getenv("LLM_MODEL", "gpt-4o-mini")
MAX_STEPS = 8                      # safety limit for the agent loop
SMS_LOG_FILE = "sms_outbox.jsonl"  # mock SMS gateway output