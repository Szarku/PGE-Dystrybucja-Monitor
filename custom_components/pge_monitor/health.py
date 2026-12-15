"""Per-entry API health metrics, reset on reload."""
from datetime import datetime

class Health:
    def __init__(self):
        self.ok = None
        self.response_ms = None
        self.last_attempt = None
        self.last_success = None
        self.consecutive_errors = 0
        self.last_error = None

    def record(self, now: datetime, elapsed: float, error: Exception | None = None):
        self.last_attempt = now
        self.ok = error is None
        if error is None:
            self.response_ms = round(max(0, elapsed) * 1000)
            self.last_success = now
            self.consecutive_errors = 0
            self.last_error = None
        else:
            self.response_ms = None
            self.consecutive_errors += 1
            self.last_error = type(error).__name__

    def snapshot(self):
        return {"api_available": self.ok, "api_response_ms": self.response_ms,
                "api_consecutive_errors": self.consecutive_errors,
                "api_last_success": self.last_success, "api_last_attempt": self.last_attempt,
                "api_last_error": self.last_error}
