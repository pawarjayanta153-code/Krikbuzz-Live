"""Regression tests for M6 and G2. Always run with local data."""
import asyncio
import json
import os
from unittest.mock import AsyncMock, patch

for key in ("GROQ_API_KEY", "OLLAMA_URL", "DATABASE_URL", "REDIS_URL"):
    os.environ.pop(key, None)
os.environ.update(DB=":memory:", MATCH_ROLE="primary")
import server as s


async def run():
    with patch.object(s.random, "choice", return_value="4"):
        s.deliver(True)
        first = s.deepcopy(s.state)
        plan = dict(order="ABC", phrase="Four runs", context="detail")
        with patch.object(s, "model", AsyncMock(return_value=json.dumps(plan))):
            await s.comment(first)
        assert s.deliver()
        assert s.state["commentarySource"] == "groq-cached-style"
        assert s.state["line"] == s.compose(s.state, "ABC", "Four runs")
        assert s.state["line"] != first["line"]
    with patch.object(s.random, "choice", return_value="W"):
        for _ in range(10):
            s.deliver(True)
    end = s.deepcopy(s.state)
    assert end["done"]
    for value in ["011", "999", "fake 012", "", "420"]:
        with patch.object(s.match_ai, "URL", "mock"), patch.object(
            s.match_ai, "generate", AsyncMock(return_value=None)
        ), patch.object(s, "model", AsyncMock(return_value=value)):
            await s.recap(end)
        record = json.loads(s.q("SELECT data FROM recaps WHERE seq=?", (end["seq"],)).fetchone()[0])
        assert len(set(record["lines"])) == 3
        assert str(end["total"]+1) in record["headline"]
        assert ("Groq" in record["source"]) == (value == "420")
        assert "fake" not in str(record)
    with patch.object(s.random, "choice", return_value="6"):
        while s.state["innings"] == 1 or not s.state["done"]:
            s.deliver(True)
    await s.recap(s.state)
    latest = json.loads(s.q("SELECT data FROM recaps ORDER BY seq DESC").fetchone()[0])
    assert latest["headline"] == "Australia won the chase."
    with patch.object(s,"WINDOWS",[(60,8,2)]):
        assert not s.reserve_call(True)
        assert s.reserve_call(True)
        assert not s.reserve_call("recap")
        assert s.reserve_call("recap")
    print("PASS fresh commentary facts, both recaps, invalid AI selection and quota reservation")


asyncio.run(run())
