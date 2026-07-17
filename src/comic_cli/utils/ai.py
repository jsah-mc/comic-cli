from __future__ import annotations

from collections.abc import Iterator
import shutil
import subprocess

from google import genai
from google.genai import types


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
            self.client = genai.Client(api_key=api_key or _get_api_key(provider))
        else:
            raise ValueError(f"Unsupported AI provider: {provider}")

    def stream(self, message: object) -> Iterator[str]:
        """Yield response text as Gemini produces it."""
        chunks = self.client.models.generate_content_stream(
            model=self.model,
            contents=str(message),
            config=types.GenerateContentConfig(system_instruction=self.system_prompt),
        )
        for chunk in chunks:
            if chunk.text:
                yield chunk.text

    def message(self, message: object) -> str:
        """Return a complete response for callers that do not need streaming."""
        return "".join(self.stream(message))
