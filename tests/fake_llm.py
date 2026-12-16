"""A fake Groq client that replays scripted replies, so tests need no API key."""
from types import SimpleNamespace as NS


def text_reply(text):
    return NS(choices=[NS(message=NS(content=text))], usage=NS(prompt_tokens=10, completion_tokens=5))


class FakeClient:
    def __init__(self, replies):
        self.replies = list(replies)
        self.requests = []
        self.chat = NS(completions=NS(create=self._create))

    def _create(self, **kwargs):
        self.requests.append(kwargs)
        return self.replies.pop(0)
