# Krikbuzz Live
[Live match centre](https://krikbuzz-live-five.vercel.app/) · Public simulated T20 match with id `demo`.

## Review the demo

1. Open the public link in a fresh browser. The match is simulated. Check the live score and the latest commentary against Scorecard.
2. Create a fan account as described under Environment and test logins. Predict the next over, check the settled points and ask “Who is the top scorer?” Compare the answer with the current innings at the time of the question.
3. After loading online, disconnect briefly and reconnect. The feed should catch up in sequence. For a longer offline check, reload the cached scorecard. Predictions and chat need connectivity.
4. For measured results and limitations see [the test report](TEST-REPORT.md). Free services can take time to wake. A successful reconnect does not guarantee every initial request succeeds.

## Local setup

Use Python 3.11+ in a virtual environment.

```sh
python -m pip install -r requirements.txt
python verify.py
python server.py
```

Open http://localhost:8080. The scoreboard is public. Create a fan account for predictions, chat and questions. Sessions last 24 hours. To promote a trusted local account, run the following in the app directory with the default database.

```sh
python manage_admin.py
```

## Walkthrough

- A single asyncio ticker generates a delivery every 2.35 seconds. Wides add one run without advancing legal balls. Each game has two innings of up to 120 legal balls. Sequence numbers continue across games.
- The database commits the ball snapshot and over points together. A unique key limits each account to one pick per game, innings and over. Predict over N+1 during over N. The innings-ending delivery opens the short window for over 1 of the chase or next game. The first delivery, including a wide, locks that pick. Rankings are cumulative.
- The browser remembers the last sequence number. The server registers a queue before replaying stored deliveries and sends queued events afterwards. At high traffic measure network bandwidth, memory per socket and slow consumers. Scaling needs a shared database, one simulator and cross-instance event distribution.
- Set GROQ_API_KEY in the server environment to enable Groq. MODEL overrides openai/gpt-oss-20b. Ball commentary runs in the background. Questions select a predefined fact so numeric answers come from stored state. Chat text and questions go to Groq when enabled. Without either provider, local commentary, limited question patterns and a basic word filter run locally. These fallbacks do not meet the full AI requirement.
- Production uses Neon PostgreSQL through DATABASE_URL in Render. Local development defaults to SQLite (match.db). Keep a single simulator and monitor storage growth. Render Free can sleep, pausing play and delaying the first request.
- Tests use an isolated memory database. Repeat load testing on the deployed URL before submission.

## Phase 5 on Windows

Stop the server with Ctrl+C. Extract the ZIP into the folder containing server.py. Preserve match.db and all its sidecar files. Start with py server.py in the PowerShell session holding your environment variables. Keep using the same browser origin, for example http://127.0.0.1:8080. On a fresh install use py -m pip install -r requirements.txt first.

- Load once online, allow the service worker to install, then reload offline. Only public score data and the app shell are cached. The displayed time is the last saved ball. Use HTTPS or loopback.
- Voice uses browser speech recognition in English (India) and submits the transcript. The browser may use a remote speech service. Use typed questions if unsupported.
- Signed-in fans can opt in to device-level wicket alerts for one hour. See DEPLOY.md for Web Push setup. An optional Redis relay can share the broadcast load. See DEPLOY.md.
- The graph shows cumulative runs per over at each over end, including the current partial over. Profile totals and leaderboard span demo games.
- At innings end three stored-data highlights appear. Groq can select three facts when connected and within quota. This is a selection task, not free-form generation. Local commentary uses a small outcome-conditioned bigram model on every delivery. With a listener connected and available quota, Groq can select a reusable phrase per outcome in one call. A private Ollama endpoint can attempt this for every new delivery without using hosted quota. The local limiter counts attempts, not tokens. If Groq is configured but unavailable, moderation may temporarily block chat submissions.

## Verification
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
| Runtime | Groq openai/gpt-oss-20b | Labels questions, generates a constrained commentary plan, moderates messages and selects three stored highlights. Live scores and numeric answers come from the simulator. |
| Troubleshooting | ChatGPT and Codex | Diagnosed authentication, model availability and rate limits using redacted screenshots. Added cooldowns, caching and local fallbacks. |


## Reliability and review

- Login and signup share ten attempts per email per minute in one process. A semaphore bounds simultaneous scrypt computations. Use gateway-level throttling for larger deployments.
- Each new ball carries a commentarySource field. The local model uses only short curated outcome phrases in match_tools.py. The server supplies all names and statistics. Groq selection runs after broadcast. Invalid output leaves the local line intact. A Groq call on every ball is not guaranteed.
- A five-minute cache reuses explicit SAFE decisions for identical chat text. When configured moderation is unavailable, uncached free text returns 503. Exact quick reactions remain available. All sends count toward five attempts per ten seconds.
- Score updates reconnect using the last sequence on gaps or a 15-second stall. The offline snapshot stores up to 350 public deliveries.
- Codex assisted with the commentary model, reconnect handling, prediction windows, chat safeguards, accessibility and tests. Provider responses in unit tests are simulated. Review these changes and verify live behaviour on your own deployment.

Run the following from the project directory. The first eight commands use isolated storage. The final command checks a deployed server without creating an account or posting messages.

```sh
python test_contract.py
python test_app.py
python test_collision.py
python test_commentary.py
python test_push.py
python test_round2.py
python test_final.py
python test_resilience.py
python check_live.py https://krikbuzz-live-five.vercel.app
```

The live check compares 50 sockets across 12 fresh deliveries with independent readers, checking all 600 delays and a maximum server interval of three seconds. It then disconnects one socket for two deliveries and verifies replay over HTTP and WebSocket before the next ball. Synchronize the client clock before interpreting absolute latency. Browser rendering and cold starts require separate checks.


## Two-instance demo and AI checks

For a local PostgreSQL, Redis, Python primary, Python relay and Node gateway, run `docker compose up -d --build --wait` and open http://localhost:8090. The separate local demo has its own accounts and score history. Stop with `docker compose down`. See DEPLOY.md for optional private inference and hosted activation. Run `python verify.py` for six isolated suites, `python test_scale.py` for a separate Redis integration test (Linux, redis-server on PATH, npm ci), and `python test_ai_live.py` with a warmed private Ollama model for sample commentary, moderation, questions and outage handling.

AI usage log update: Codex helped implement the optional relay, reconnect logic, model adapters, tests, local deployment and walkthrough notes. The local Qwen trial used qwen2.5:0.5b. This is a sample integration check, not a guarantee of reliable multilingual moderation. Verified numeric facts come from the ball snapshot. Provider output controls only validated fields.

### Commentary, recap and accessibility update

Codex assisted with these changes and regression tests. A cached Groq style is a validated layout and outcome phrase, not a fresh LLM call. A validated plan is saved to the shared database and restored on startup. Every delivery uses its own batter, bowler and figures. Without a provider, the local bigram model still produces a call. No additional API credentials are needed for the fallback.

At innings end the summary includes the target or result and three facts. Only a validated selection from an AI provider receives an AI label. Under default limits, regular background calls stop at one per minute and eight per day, leaving room within the existing shared budget for summaries. Overall provider limits still apply.

Use Tab to skip to the match. On a view button use Left, Right, Home or End. Questions retain their text after a failed request. Run python verify.py before deployment and python check_live.py https://krikbuzz-live-five.vercel.app after deployment.

### Release verification

Codex assisted with batch commentary, local highlight ranking, replay, gateway recovery and tests. Run python verify.py with Python assertions enabled. Run python check_live.py https://krikbuzz-live-five.vercel.app separately after all deployments finish. Absolute latency needs synchronized clocks. Testing one sample cannot establish continuous uptime.

Admin Profile shows plan and recap status for this process. A Groq plan uses a single validated selection across eight outcomes. Only the current ball supplies the names and numbers. Local ranking uses personalized PageRank on delivery evidence. Local ranking and bigram commentary run without any external provider. Neither is a fresh LLM call. Check the latest recap source and commentarySource fields before describing hosted model use.


### Extended live check

Run this from a machine with a synchronized clock. The script opens 50 WebSocket connections and reads 30 new deliveries on each before testing reconnect. This creates no accounts or chat messages.

```sh
python check_live.py https://krikbuzz-live-five.vercel.app --balls 30
```

Codex assisted with the final documentation, repository review and test execution. Remote provider decisions are simulated in the isolated suites. Production responses and timing are separate observations.
