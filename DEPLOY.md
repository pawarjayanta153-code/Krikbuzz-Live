# Krikbuzz Live deployment

Upload the extracted project files at the repository root. Keep match.db, .env, keys and personal files out of Git. Use a public repository created after 21 Dec 00:00 IST. Commit real changes across five days. Never backdate commits.

## Python web service (Render example)

1. Connect the repository as a Web Service with Python 3.12 or 3.13. Use a single always-on instance with HTTPS and WebSocket support. Check costs before choosing a plan. Sleeping services interrupt the demo.
2. Build with `python -m pip install -r requirements.txt`. Start with `python server.py`. Use `/api/health` for health checks. The host provides PORT.
3. Set DATABASE_URL in Render to the Neon production PostgreSQL connection string, including TLS options. Keep DB unset. storage.py initializes tables on startup. Without DATABASE_URL SQLite uses local storage that may disappear on redeploy. Existing SQLite accounts do not migrate automatically.
4. Set GROQ_API_KEY as a secret in the hosting dashboard and MODEL to openai/gpt-oss-20b. Use a separate demo account. The hosted database starts empty. Verify login, a prediction, chat and AI responses. Quota limits can interrupt moderation and AI features.
5. Run `py check_live.py https://YOUR-SERVICE.onrender.com` from Windows against your own deployment. Check all seven live timing lines for less than one second. Timing assumes synchronized clocks and separates initial replay from live events. Repeat after warm-up. Confirm that a test login survives restart. Submit only the tested HTTPS URL.

This release uses one Neon PostgreSQL database in production and one simulator. Redis scaling is optional. Every ball has a local line. Groq can refine individual lines within quota. The external competition tests remain separate.

## Vercel public entry point
Deploy the Python service first. If the host detects Node, explicitly select Python, use the build and start commands above. Then import the same public GitHub repository into Vercel with the root directory unchanged, Other framework, Node 22 or newer and Fluid compute enabled. Set BACKEND_URL to the Python service HTTPS origin without a path. Use a trusted backend that you control because it receives login data. Never point it to Vercel itself. No Groq secret is needed on Vercel. The build copies only four browser assets into public. The Node gateway serves REST and WebSocket traffic through Vercel rewrites.

Test the production URL in incognito without deployment protection. Run py check_live.py https://YOUR-PROJECT.vercel.app and check /api/health plus signup, login, moderation, predictions and replay. If the WebSocket upgrade fails, inspect Vercel routing and function logs before submitting. Keep both services running until 31 Jan and monitor storage, connection usage and Groq quotas. Recheck public routing after each release.

## Wicket alerts
Install requirements and run `py make_push_key.py | Set-Clipboard` once in Windows PowerShell. Paste the value into the Render secret VAPID_PRIVATE_KEY. Clear the clipboard and keep the same secret across deployments. Set VAPID_EMAIL to a monitored contact email without a mailto prefix. Keep both out of source control. No keys are required on Vercel.

Run `py test_push.py` for an isolated signed request with mocked delivery. Test live in a normal HTTPS Chrome window after deployment. Sign in, turn alerts on, close the tab, and keep another device watching the match. Check the next wicket and tap the notification. Turn alerts off and confirm no notification on the next wicket. If the button shows Tab only, check backend settings and browser support.

Subscriptions are per device, survive logout and expire in one hour. Expired entries are cleaned on registration or wicket processing. Devices can receive alerts while the app tab is closed if the browser and OS permit push and the match process is running. A sleeping server produces no wickets. The simulator can send frequent alerts. Delivery is best effort with a 45-second TTL.

## Operational checks

Deploy server.py and match_tools.py together. No schema change or new dependency is required. Keep the Render health check at /api/health. A free sleeping service cannot guarantee uninterrupted simulation. Use always-on compute when continuous availability is required. Verify the commit in Render and Vercel before running check_live.py.

Optional server limits default to GROQ_RPM=8, GROQ_RPD=90, COMMENTARY_RPM=2 and COMMENTARY_RPD=14. Background limits apply to both commentary and recaps within the total budget. Confirm provider cost, request quotas and token limits before changing any value. One delivery every 2.5 seconds would require about 34,560 daily calls for individual remote generations around the clock, before questions, chat or recaps. Never put keys in the frontend.


## Enable the optional services

Start with the existing primary. Leaving all new variables unset keeps the single-instance path. The default Groq spending limits are unchanged.

1. For a two-instance demo provision a private Redis-compatible service offering TCP Pub/Sub, not a REST-only URL. On the primary set MATCH_ROLE=primary and REDIS_URL to its private connection URL. Use TLS for remote links. Use the same unique MATCH_CHANNEL on the two services. Never share a channel with staging. Redeploy and check the primary first.
2. Create a second Python web service from the same commit. Set MATCH_ROLE=relay **before the first start**, DATABASE_URL to the same Neon database, and the same REDIS_URL and MATCH_CHANNEL. Use the same build, start and health check. Do not copy Groq or push credentials. The relay needs schema access during initialization and exposes only health and WebSocket APIs. It becomes healthy after receiving a recent score. A sleeping primary interrupts both feeds.
3. On Vercel keep BACKEND_URL pointed at the primary. Set WS_RELAY_URL to the relay HTTPS origin, without /ws, then redeploy Vercel. Run check_live.py against the public Vercel URL. Remove WS_RELAY_URL and redeploy to route all sockets to the primary again. Disable relay services before removing primary Redis configuration.
4. For private inference, set OLLAMA_URL only on the primary to the base URL of a trusted, reachable private Ollama server. Never expose an unauthenticated Ollama port publicly. localhost on Render cannot reach your laptop. Pull the model there first and set OLLAMA_MODEL to its exact name. Chat and questions may go to configured providers, so confirm privacy and resource policies. Monitor inference speed. A 5-second timeout, three in-flight slots and short cooldown bound load. The server attempts local inference for every non-seed ball when enabled. If it fails, Groq can generate a plan within budget. Otherwise the immediate statistical line remains. Moderation prefers Groq and tries Ollama on empty responses. Unknown verdicts cannot approve a message.
5. Use an always-on primary and relay for uninterrupted evaluation. Confirm provider charges and storage limits before enabling. Retry logic and health checks cannot prevent free-tier sleep. A stopped primary cannot simulate deliveries. Serve only trusted HTTPS origins and monitor /api/health and sequence progress through January 31.

## Optional local Docker AI profile (PowerShell)

Use Docker Desktop with Linux containers. This isolated environment uses its own development database and does not use your Neon or Render secrets. The local database password in compose.yaml is a fixed development-only value. Never deploy this local Compose configuration as a public service.

```powershell
docker compose --profile ai up -d ollama
docker compose exec ollama ollama pull qwen2.5:0.5b
$env:DEMO_OLLAMA_URL = "http://ollama:11434"
docker compose --profile ai up -d --build --wait
py check_live.py http://localhost:8090
docker compose --profile ai down
```

The first model download needs disk space and network access. Check individual delivery commentarySource values in the balls API. Look for ollama, groq, groq-cached-style or local-bigram. Cold model startup can cause early fallbacks. Running Docker locally does not modify the hosted deployment.

### Release rollout

Existing environment variables and limits remain unchanged. The backend database role must be able to create the call_plans table. Deploy the same commit to primary, relay and Vercel. Check both Render health endpoints, then run the public check from README. If relay routing fails, remove WS_RELAY_URL and redeploy Vercel to route to primary. Free instances can sleep. Check shared hours and monitoring through January 31.
