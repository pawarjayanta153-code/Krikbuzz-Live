"""Simulate an overlapping deployment with a stale simulator."""
import os
from copy import deepcopy
from unittest.mock import patch

os.environ["DB"] = ":memory:"
os.environ.pop("GROQ_API_KEY", None)
import server as s

def test_collision():
    with patch.object(s.random, "choice", return_value="1"):
        for _ in range(5):
            s.deliver(True)
        old = deepcopy(s.state)
        s.deliver(True)
        s.deliver(True)
        saved = s.history(5)
        assert len(saved) == 2
        s.state = old
        with patch.object(s, "broadcast") as sent, patch.object(s.random, "choice", return_value="6"):
            assert s.deliver() is False
            assert [item.args[0] for item in sent.call_args_list] == saved
            assert old["total"] == 5 and s.state == saved[-1]
            assert s.history(5) == saved
            assert s.deliver() is True
            assert s.state["seq"] == 8 and s.state["total"] == 13
            assert sent.call_count == 3
        s.state = old
        with patch.object(s, "broadcast") as sent:
            assert s.deliver(True) is False
            assert s.state["seq"] == 8
            sent.assert_not_called()
    print("PASS collision, ordered replay, score continuity and startup")

if __name__ == "__main__":
    test_collision()
