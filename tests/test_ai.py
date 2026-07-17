import unittest
from unittest.mock import patch

from comic_cli.utils.ai import AI


class _StreamingResponse:
    def __init__(self, lines: tuple[str, ...]) -> None:
        self.lines = lines
        self.raise_called = False

    def __enter__(self):
        return self

    def __exit__(self, *_args) -> None:
        return None

    def raise_for_status(self) -> None:
        self.raise_called = True

    def iter_lines(self, decode_unicode: bool = False):
        assert decode_unicode
        return iter(self.lines)


class AITests(unittest.TestCase):
    @patch("comic_cli.utils.ai.requests.post")
    def test_stream_reads_text_from_gemini_sse_events(self, post_mock) -> None:
        response = _StreamingResponse(
            (
                "",
                'data: {"candidates":[{"content":{"parts":[{"text":"Hello"}]}}]}',
                'data: {"candidates":[{"content":{"parts":[{"text":" world"}]}}]}',
            )
        )
        post_mock.return_value = response
        ai = AI(api_key="test-key", system_prompt="Be concise.")

        self.assertEqual(list(ai.stream("Hi")), ["Hello", " world"])
        self.assertTrue(response.raise_called)
        _, kwargs = post_mock.call_args
        self.assertEqual(kwargs["headers"]["x-goog-api-key"], "test-key")
        self.assertEqual(
            kwargs["json"]["systemInstruction"]["parts"][0]["text"],
            "Be concise.",
        )
        self.assertTrue(kwargs["stream"])


if __name__ == "__main__":
    unittest.main()
