# Asking the AI. Every answer gets saved in cache/answers.db, so asking the same thing twice is free.

import asyncio
import hashlib
import json
import sqlite3
from pathlib import Path

from dotenv import find_dotenv, load_dotenv

ROOT = Path(__file__).resolve().parent.parent
MODEL = "claude-opus-5-5"
EFFORT = "low"
# dollars per million tokens: input, output, reading the cached news, writing it to the cache.
# used to keep a running bill so a step can stop at its limit
PRICE = {"input": 4.0, "output": 20.0, "cache_read": 0.20, "cache_write": 5.0}

class OverBudget(RuntimeError):
    pass


class Asker:
    def __init__(self, budget: float, store: Path = ROOT / "cache" / "answers.db"):
        store.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(store, check_same_thread=False)
        self.db.execute("CREATE TABLE IF NOT EXISTS answers (key TEXT PRIMARY KEY, tag TEXT, answer TEXT, made TEXT DEFAULT CURRENT_TIMESTAMP)")
        self.db.commit()
        self.budget = budget
        self.usage = {"calls": 0, "input": 0, "output": 0, "cache_read": 0, "cache_write": 0}
        self._client = None

    def cost(self) -> float:
        u = self.usage
        return (u["input"] * PRICE["input"] + u["output"] * PRICE["output"] + u["cache_read"] * PRICE["cache_read"]
                + u["cache_write"] * PRICE["cache_write"]) / 1e6

    def _api(self):
        if self._client is None:
            from anthropic import AsyncAnthropic
            load_dotenv(find_dotenv(usecwd=False))
            self._client = AsyncAnthropic(max_retries=6)
        return self._client

    async def ask(self, question: str, news: str | None = None, tag: str = "", effort: str = EFFORT, max_tokens: int = 2000) -> str:
        # the tag is part of the key, so the same question under a new tag gets asked again
        key = hashlib.sha256(json.dumps([MODEL, effort, news, question, tag]).encode()).hexdigest()
        hit = self.db.execute("SELECT answer FROM answers WHERE key = ?", (key,)).fetchone()
        if hit:
            return hit[0]
        if self.cost() > self.budget:
            raise OverBudget(f"spent ${self.cost():.2f}, over the ${self.budget:.2f} limit for this step")
        extra = {}
        if news:
            # every voter reads the same news, so it goes in the system prompt and gets cached
            extra["system"] = [{"type": "text", "text": news, "cache_control": {"type": "ephemeral"}}]
        msg = await self._api().messages.create(model=MODEL, max_tokens=max_tokens, output_config={"effort": effort},
                                                messages=[{"role": "user", "content": question}], **extra)
        u = msg.usage
        self.usage["calls"] += 1
        self.usage["input"] += u.input_tokens or 0
        self.usage["output"] += u.output_tokens or 0
        self.usage["cache_read"] += getattr(u, "cache_read_input_tokens", 0) or 0
        self.usage["cache_write"] += getattr(u, "cache_creation_input_tokens", 0) or 0
        if msg.stop_reason == "refusal":
            # not saved. counts as no answer
            return "<REFUSED>"
        text = "".join(b.text for b in msg.content if b.type == "text").strip()
        if not text:
            return "<EMPTY>"
        self.db.execute("INSERT OR REPLACE INTO answers (key, tag, answer) VALUES (?, ?, ?)", (key, tag, text))
        self.db.commit()
        return text

    async def ask_many(self, questions: list[str], news: str | None, tag: str, at_once: int = 16, **kw) -> list[str]:
        gate = asyncio.Semaphore(at_once)

        async def one(q):
            async with gate:
                return await self.ask(q, news, tag, **kw)
        # first call goes alone so the news is cached before the rest start
        first = await one(questions[0])
        rest = await asyncio.gather(*(one(q) for q in questions[1:]), return_exceptions=True)
        for r in rest:
            if isinstance(r, BaseException):
                raise r
        return [first, *rest]
