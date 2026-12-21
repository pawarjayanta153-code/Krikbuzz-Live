# Krikbuzz Live deployment

Upload the extracted project files at the repository root. Keep match.db, .env, keys and personal files out of Git. Use a public repository created after 21 Dec 00:00 IST. Commit real changes across five days. Never backdate commits.

## Python web service (Render example)

1. Connect the repository as a Web Service with Python 3.12 or 3.13. Use a single always-on instance with HTTPS and WebSocket support. Check costs before choosing a plan. Sleeping services interrupt the demo.
2. Build with `python -m pip install -r requirements.txt`. Start with `python server.py`. Use `/api/health` for health checks. The host provides PORT.
3. Set DATABASE_URL in Render to the Neon production PostgreSQL connection string, including TLS options. Keep DB unset. storage.py initializes tables on startup. Without DATABASE_URL SQLite uses local storage that may disappear on redeploy. Existing SQLite accounts do not migrate automatically.
4. Set GROQ_API_KEY as a secret in the hosting dashboard and MODEL to openai/gpt-oss-20b. Use a separate demo account. The hosted database starts empty. Verify login, a prediction, chat and AI responses. Quota limits can interrupt moderation and AI features.
5. Run `py check_live.py https://YOUR-SERVICE.onrender.com` from Windows against your own deployment. Check all three timing lines for less than one second. Timing assumes synchronized clocks and includes connection setup for the first event. Repeat after warm-up. Confirm that a test login survives restart. Submit only the tested HTTPS URL.

This release uses one Neon PostgreSQL database in production and one simulator. Redis scaling is not implemented. Every ball has a local line. Groq can refine individual lines within quota. The external competition tests remain separate.

## Vercel public entry point
Deploy the Python service first. If the host detects Node, explicitly select Python, use the build and start commands above. Then import the same public GitHub repository into Vercel with the root directory unchanged, Other framework, Node 22 or newer and Fluid compute enabled. Set BACKEND_URL to the Python service HTTPS origin without a path. Use a trusted backend that you control because it receives login data. Never point it to Vercel itself. No Groq secret is needed on Vercel. The build copies only four browser assets into public. The Node gateway serves REST and WebSocket traffic through Vercel rewrites.

Test the production URL in incognito without deployment protection. Run py check_live.py https://YOUR-PROJECT.vercel.app and check /api/health plus signup, login, moderation, predictions and replay. If the WebSocket upgrade fails, inspect Vercel routing and function logs before submitting. Keep both services running until 31 Jan and monitor storage, connection usage and Groq quotas. Public deployment and platform routing remain unverified.

## Wicket alerts
Install requirements and run `py make_push_key.py | Set-Clipboard` once in Windows PowerShell. Paste the value into the Render secret VAPID_PRIVATE_KEY. Clear the clipboard and keep the same secret across deployments. Set VAPID_EMAIL to a monitored contact email without a mailto prefix. Keep both out of source control. No keys are required on Vercel.

Run `py test_push.py` for an isolated signed request with mocked delivery. Test live in a normal HTTPS Chrome window after deployment. Sign in, turn alerts on, close the tab, and keep another device watching the match. Check the next wicket and tap the notification. Turn alerts off and confirm no notification on the next wicket. If the button shows Tab only, check backend settings and browser support.

Subscriptions are per device, survive logout and expire in one hour. Expired entries are cleaned on registration or wicket processing. Devices can receive alerts while the app tab is closed if the browser and OS permit push and the match process is running. A sleeping server produces no wickets. The simulator can send frequent alerts. Delivery is best effort with a 45-second TTL.

## Operational checks

Deploy server.py and match_tools.py together. No schema change or new dependency is required. Keep the Render health check at /api/health. A free sleeping service cannot guarantee uninterrupted simulation. Use always-on compute when continuous availability is required. Verify the commit in Render and Vercel before running check_live.py.

Optional server limits default to GROQ_RPM=8, GROQ_RPD=90, COMMENTARY_RPM=2 and COMMENTARY_RPD=14. Background limits apply to both commentary and recaps within the total budget. Confirm provider cost, request quotas and token limits before changing any value. One delivery every 2.5 seconds would require about 34,560 daily calls for individual remote generations around the clock, before questions, chat or recaps. Never put keys in the frontend.
