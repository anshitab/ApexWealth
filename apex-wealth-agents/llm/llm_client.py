# llm/llm_client.py
import requests
from typing import Optional
import time

class LLMClient:
    def __init__(self, base_url: str = "https://apifreellm.com/api/chat", timeout: int = 60, retries: int = 2, backoff_seconds: float = 1.5):
        self.base_url = base_url
        self.timeout = timeout
        self.retries = retries
        self.backoff_seconds = backoff_seconds
        self.headers = {"Content-Type": "application/json"}  # add auth header here if needed

    def complete(self, prompt: str, system: Optional[str] = None) -> str:
        # API expects a single "message" field; prepend system text yourself if you need it
        msg = f"{system.strip()}\n\n{prompt}" if system else prompt
        data = {"message": msg}
        last_err = None
        for attempt in range(self.retries + 1):
            try:
                resp = requests.post(self.base_url, headers=self.headers, json=data, timeout=self.timeout)
                break
            except requests.RequestException as e:
                last_err = e
                if attempt < self.retries:
                    time.sleep(self.backoff_seconds * (attempt + 1))
                    continue
                raise RuntimeError(f"LLM request failed: {e}") from e

        try:
            js = resp.json()
        except ValueError:
            raise RuntimeError(f"Non-JSON response from LLM: {resp.text[:200]}")

        if js.get("status") == "success" and "response" in js:
            return js["response"]
        raise RuntimeError(f"LLM error: status={js.get('status')} error={js.get('error')}")

