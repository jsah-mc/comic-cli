from __future__ import annotations

from collections.abc import Iterator
import json
import shutil
import subprocess
from urllib.parse import quote

import requests


DEFAULT_SYSTEM_PROMPT = (
    "You are Comic, a concise assistant for Linux desktop theming, color schemes, "
    "and configuration. Give practical answers and preserve valid code and config syntax."
    "But you in the hood right now you talk in slang and shiz."
    "Dont Hesitate be as unhinged as possible"
)


def _get_api_key(provider: str) -> str:
    """Read a provider API key from the desktop Secret Service."""
    secret_tool = shutil.which("secret-tool")
    if secret_tool is None:
        raise RuntimeError(
            "secret-tool is not installed; install libsecret and store the API key first"
        )

    result = subprocess.run(
        [secret_tool, "lookup", "application", "comic-cli", "provider", provider],
        capture_output=True,
        text=True,
        check=False,
    )
    api_key = result.stdout.strip()
    if result.returncode != 0:
        detail = result.stderr.strip() or "secret-tool lookup failed"
        raise RuntimeError(f"Could not read the {provider} API key: {detail}")
    if not api_key:
        raise RuntimeError(
            f"No {provider} API key found in Secret Service for application comic-cli"
        )
    return api_key


class AI:
    def __init__(
        self,
        provider: str = "gemini",
        model_name: str = "gemini-2.5-flash",
        api_key: str | None = None,
        system_prompt: str = DEFAULT_SYSTEM_PROMPT,
    ) -> None:
        self.provider = provider
        self.model = model_name
        self.system_prompt = system_prompt

        if provider == "gemini":
            self.api_key = api_key or _get_api_key(provider)
        else:
            raise ValueError(f"Unsupported AI provider: {provider}")

    def stream(self, message: object) -> Iterator[str]:
        """Yield response text as Gemini produces it."""
        model = quote(self.model, safe="")
        url = (
            "https://generativelanguage.googleapis.com/v1beta/models/"
            f"{model}:streamGenerateContent?alt=sse"
        )
        payload = {
            "systemInstruction": {"parts": [{"text": self.system_prompt}]},
            "contents": [
                {"role": "user", "parts": [{"text": str(message)}]},
            ],
        }

        with requests.post(
            url,
            headers={
                "Content-Type": "application/json",
                "x-goog-api-key": self.api_key,
            },
            json=payload,
            stream=True,
            timeout=(10, 300),
        ) as response:
            response.raise_for_status()
            for line in response.iter_lines(decode_unicode=True):
                if not line or not line.startswith("data:"):
                    continue
                event = line.removeprefix("data:").strip()
                if not event or event == "[DONE]":
                    continue
                data = json.loads(event)
                for candidate in data.get("candidates", ()):
                    for part in candidate.get("content", {}).get("parts", ()):
                        text = part.get("text")
                        if text:
                            yield text

    def message(self, message: object) -> str:
        """Return a complete response for callers that do not need streaming."""
        return "".join(self.stream(message))
