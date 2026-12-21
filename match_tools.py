"""Constrained cricket commentary and match-specific rules."""
import hashlib
from collections import Counter, defaultdict

# A small conditional bigram language model. Each corpus contains only
# interchangeable, true descriptions of that outcome. Never train on chat.
CORPUS = {
    "0": ("No run", "No runs added", "A dot ball", "Another delivery without a run"),
    "+": ("Wide ball", "Wide and an extra", "A wide ball adds an extra"),
    "1": ("A single", "A single added", "One run", "One run added"),
    "2": ("Two runs", "Two runs added", "A pair of runs"),
    "3": ("Three runs", "Three runs added", "They collect three runs"),
    "4": ("Four runs", "Four runs added", "A boundary for four"),
    "6": ("Six runs", "Six runs added", "A maximum for six"),
    "W": ("Wicket", "A wicket falls", "The batter is out"),
}
TRANSITIONS = defaultdict(Counter)
for outcome, samples in CORPUS.items():
    for sample in samples:
        words = ["^", *sample.split(), "$"]
        for left, right in zip(words, words[1:]):
            TRANSITIONS[outcome, left][right] += 1


def local_phrase(ball):
    # Repeatable decoding independent of simulator RNG.
    seed = f"{ball['seq']}/{ball['mark']}/{ball['total']}/{ball['legal']}"
    words = []
    token = "^"
    for n in range(12):
        options = TRANSITIONS[ball["mark"], token]
        key = hashlib.sha256(f"{seed}/{n}".encode()).digest()
        offset = int.from_bytes(key[:4], "big") % sum(options.values())
        for token, weight in options.items():
            offset -= weight
            if offset < 0:
                break
        if token == "$":
            return " ".join(words)
        words.append(token)
    return ball["result"]


def next_pick(s):
    if s["done"]:
        return (s["game"] + (s["innings"] == 2), 3 - s["innings"], 1)
    if s["over"] == 20:
        return None
    return (s["game"], s["innings"], s["over"] + 1)


REACTIONS = {"👏", "🔥", "🏏", "Great shot!", "Well bowled!", "What a match!"}
