"""Local web interface for trying the telecom agent."""
import json
import threading
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from agent.orchestrator import Orchestrator
from main import build_planner


HOST = "127.0.0.1"
PORT = 8000
MAX_PROMPT_LENGTH = 2000
jobs = {}
jobs_lock = threading.Lock()


def _request_approval(job, name, args):
    with jobs_lock:
        job["status"] = "awaiting_approval"
        job["approval"] = {"name": name, "args": args}
        job["approval_event"].clear()

    approved = job["approval_event"].wait(timeout=300)
    with jobs_lock:
        job["approval"] = None
        job["status"] = "running"
    return approved and job["approved"]


def _run_job(job):
    try:
        result = Orchestrator(
            build_planner("llm"),
            approval_handler=lambda name, args: _request_approval(job, name, args),
            verbose=False,
        ).run(job["prompt"])
        with jobs_lock:
            job["output"] = result
            job["status"] = "completed"
    except Exception as error:
        with jobs_lock:
            job["error"] = str(error)
            job["status"] = "failed"


class RequestHandler(BaseHTTPRequestHandler):
    def _send_json(self, status, data):
        body = json.dumps(data).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self):
        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0 or length > 16384:
            raise ValueError("Request body must be between 1 and 16384 bytes.")
        return json.loads(self.rfile.read(length).decode("utf-8"))

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/":
            page = (Path(__file__).parent / "web" / "index.html").read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(page)))
            self.end_headers()
            self.wfile.write(page)
            return

        if parsed.path == "/api/status":
            job_id = parse_qs(parsed.query).get("job_id", [""])[0]
            with jobs_lock:
                job = jobs.get(job_id)
                if job is None:
                    self._send_json(404, {"error": "Job not found."})
                    return
                response = {
                    "status": job["status"],
                    "approval": job["approval"],
                    "output": job["output"],
                    "error": job["error"],
                }
            self._send_json(200, response)
            return

        self._send_json(404, {"error": "Not found."})

    def do_POST(self):
        try:
            payload = self._read_json()
        except (ValueError, json.JSONDecodeError, UnicodeDecodeError) as error:
            self._send_json(400, {"error": str(error)})
            return

        if self.path == "/api/run":
            prompt = payload.get("prompt") if isinstance(payload, dict) else None
            if not isinstance(prompt, str) or not prompt.strip():
                self._send_json(400, {"error": "Enter a prompt to run."})
                return
            if len(prompt) > MAX_PROMPT_LENGTH:
                self._send_json(400, {"error": "Prompt is too long (2000 characters max)."})
                return

            job_id = str(uuid.uuid4())
            job = {
                "prompt": prompt.strip(),
                "status": "running",
                "approval": None,
                "approval_event": threading.Event(),
                "approved": False,
                "output": None,
                "error": None,
            }
            with jobs_lock:
                jobs[job_id] = job
            threading.Thread(target=_run_job, args=(job,), daemon=True).start()
            self._send_json(202, {"job_id": job_id})
            return

        if self.path == "/api/approve":
            job_id = payload.get("job_id") if isinstance(payload, dict) else None
            approved = payload.get("approved") if isinstance(payload, dict) else None
            with jobs_lock:
                job = jobs.get(job_id)
                if job is None or job["status"] != "awaiting_approval":
                    self._send_json(409, {"error": "No approval is currently pending."})
                    return
                if not isinstance(approved, bool):
                    self._send_json(400, {"error": "Approval must be true or false."})
                    return
                job["approved"] = approved
                job["approval_event"].set()
            self._send_json(200, {"ok": True})
            return

        self._send_json(404, {"error": "Not found."})

    def log_message(self, format_string, *args):
        print("%s - %s" % (self.address_string(), format_string % args))


if __name__ == "__main__":
    server = ThreadingHTTPServer((HOST, PORT), RequestHandler)
    print("Telecom agent demo is running at http://%s:%s" % (HOST, PORT))
    print("Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping server.")
    finally:
        server.server_close()
