# Krikbuzz Live

Use Python 3.11+ in a virtual environment.

```sh
python -m pip install -r requirements.txt
python test_app.py
python server.py
```

Open http://localhost:8080. The scoreboard is public. Create a fan account for predictions, chat and questions. Sessions last 24 hours. To promote a trusted local account, run the following in the app directory with the default database.

```sh
python -c "import sqlite3; db=sqlite3.connect('match.db'); db.execute('UPDATE users SET role=? WHERE email=?',('admin',input('Account email: ').lower())); db.commit()"
```

## Walkthrough

- A single asyncio ticker generates a delivery every 2.5 seconds. Wides add one run without advancing legal balls. Each game has two innings of up to 120 legal balls. Sequence numbers continue across games.
- SQLite commits the ball snapshot and over points together. A unique key limits each account to one pick per game, innings and over. Predict over N+1 during over N. Rankings are cumulative.
- The browser remembers the last sequence number. The server registers a queue before replaying stored deliveries and sends queued events afterwards. At high traffic measure network bandwidth, memory per socket and slow consumers. Scaling needs a shared database, one simulator and cross-instance event distribution.
- Set GROQ_API_KEY in the server environment to enable Groq. MODEL overrides openai/gpt-oss-20b. Ball commentary runs in the background. Questions select a predefined fact so numeric answers come from stored state. Chat text and questions go to Groq when enabled. Without a key, templates, limited question patterns and a basic word filter run locally. These fallbacks do not meet the full AI requirement.
- Deploy one always-on process with WebSocket support, HTTPS and persistent writable storage. Set PORT and DB (database file path) as needed. Monitor disk growth as historical balls are retained. Do not publish the database or credentials.
- Tests use an isolated memory database. Repeat load testing on the deployed URL before submission.

## Phase 5 on Windows

Stop the server with Ctrl+C. Extract the ZIP into the folder containing server.py. Preserve match.db and all its sidecar files. Start with py server.py in the PowerShell session holding your environment variables. Keep using the same browser origin, for example http://127.0.0.1:8080. On a fresh install use py -m pip install -r requirements.txt first.

- Load once online, allow the service worker to install, then reload offline. Only public score data and the app shell are cached. The displayed time is the last saved ball. Use HTTPS or loopback.
- Voice uses browser speech recognition in English (India) and submits the transcript. The browser may use a remote speech service. Use typed questions if unsupported.
- Wicket notifications require permission and an open match tab. Background Web Push and Redis are not implemented.
- The graph shows cumulative runs per over at each over end, including the current partial over. Profile totals and leaderboard span demo games.
- At innings end three stored-data highlights appear. Groq can select three facts when connected and within quota. This is a selection task, not free-form generation. Commentary reuses model wording per outcome. The local limiter counts attempts, not tokens. If Groq is configured but unavailable, moderation may temporarily block chat submissions.

## Phase 7 checks
Run py test_contract.py and py test_app.py from the project folder on Windows. Both use an in-memory database without Groq credentials. The first drives the simulator manually and mocks model replies for moderation and Q&A. The second uses the timer and 50 local sockets. Verify provider behaviour and network latency separately after deployment. Sign out online to revoke the current bearer token.

## Advanced update
Use py manage_admin.py with an existing account you own. Choose admin or fan. This invalidates previous sessions. Sign in again and open Profile. The extra delivery button changes the live demo for all viewers. On a hosted instance use the hosting shell with the same DB setting. Do not promote an account based on its displayed name alone.

Innings analytics cover the current innings. Ask for Boundaries, Balls left, Runs needed, Wickets lost or a batter's name as shown on the current scorecard. Use test_contract.py to check both roles and the deterministic responses. Live Groq access is separate from the simulated tests.

## Environment and test logins
See [.env.example](.env.example) and [DEPLOY.md](DEPLOY.md). Configure variables in the shell or hosting dashboard. Python reads the process environment directly. For a local server DB can be omitted. The optional Vercel gateway uses Node 22+, npm ci and npm run build.

- Guest access opens the public demo immediately.
- Fan test login via Sign in, Create account. Use a unique test email such as fan-12345@example.com and a new password of at least eight characters. Use those same credentials to log back in. No account is preseeded.
- Admin access requires a separately provisioned account on the hosted database. Share temporary credentials privately if required. Local sessions do not transfer.

## Feature status and AI usage log
Local tests cover auth, score simulation, replay, fan-out, chat limits, simulated moderation, role controls and prediction scoring. Test the live URL separately. Groq features depend on quotas. See [architecture](ARCHITECTURE.md) for limitations.

| Stage | Tool | Use and review |
|---|---|---|
| Development | ChatGPT and Codex | Generated and iterated on Python, interface, test cases, packaging and deployment instructions. Local contract tests and browser checks informed revisions. |
| Runtime | Groq openai/gpt-oss-20b | Labels questions, proposes reusable commentary phrases, moderates messages and selects three stored highlights. Live scores and numeric answers come from the simulator. |
| Troubleshooting | ChatGPT and Codex | Diagnosed authentication, model availability and rate limits using redacted screenshots. Added cooldowns, caching and local fallbacks. |
