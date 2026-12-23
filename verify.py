"""Isolated local checks. Optional live AI and Redis integration have separate commands."""
import os, subprocess, sys
from pathlib import Path

if __name__ == "__main__":
    env = {k:v for k,v in os.environ.items() if k not in
           ("DATABASE_URL","REDIS_URL","GROQ_API_KEY","OLLAMA_URL","VAPID_PRIVATE_KEY","VAPID_EMAIL")}
    env.update(DB=":memory:",MATCH_ROLE="primary")
    for suite in ("test_contract","test_app","test_collision","test_commentary","test_push","test_round2","test_final","test_resilience"):
        subprocess.run([sys.executable,suite+".py"],cwd=Path(__file__).resolve().parent,env=env,check=True)
    print("PASS all eight isolated suites")
