# Krikbuzz Live architecture

```mermaid
flowchart LR
 Browser -->|HTTPS assets| Vercel
 Browser -->|REST and WSS| Gateway[Vercel Node gateway]
 Gateway -->|HTTPS and WSS| App[Single aiohttp process]
 Ticker[2.5 second ticker] --> App
 App --> PG[(Neon PostgreSQL)]
 App -->|commentary, moderation, question labels, highlights| Groq
 App -->|ordered queues| Gateway
```

## Data and ordering
Users have a unique email, salted scrypt digest and server-side role. Sessions map opaque tokens to users and expiry. Balls use an increasing sequence key and a JSON snapshot with game, innings, legal count, player stats and outcome. Wides add a run without advancing the legal count. Bets are unique per game, innings, over and account. The over settlement and ball write commit together. Chat stores names and messages for demo. Recaps use the closing sequence. Groq tables hold call times and pause deadlines.

After commit the server broadcasts to per-connection queues. A reconnect registers its queue, snapshots the last sequence and sends replay through that boundary before draining live messages. Slow clients disconnect and replay. Vercel functions can time out. The browser reconnects with since. The Python process owns the match clock independently.

## Trade-offs
Production uses a single synchronous psycopg connection. Network stalls can delay the event loop. The ticker resumes from the latest committed ball on restart. Without DATABASE_URL the local store uses SQLite WAL. A sleeping Render instance pauses simulation. An always-on host and async database access would reduce these risks.
One writer simplifies ordering. Database growth, socket count, gateway duration and fan-out bandwidth limit scale. At 100,000 viewers use a single elected producer, shared durable event storage and Redis pub/sub across gateways, preserving replay from storage. Redis is a proposed extension. Client offline mode caches the app shell and a recent public score snapshot. No credentials are embedded in the build.

The question classifier selects a server-calculated fact. Unknown labels trigger a refusal. Model calls can fail or hit quota. A small bigram model trained on curated outcome phrases supplies the immediate line. Groq can select an exact verified sentence in a background task. Invalid replies are discarded. A fresh LLM call per ball is not guaranteed. Uncached free text fails closed on configured provider errors. Allowlisted reactions remain available.

## Recovery and consistency

A simulator builds a candidate from a deep copy. A unique sequence key decides which concurrent writer commits. A losing process replays the winning rows in order without re-awarding points or issuing duplicate push alerts. This protects short deployment overlaps. Run only one long-lived simulator.

During a PostgreSQL connection failure the ticker reconnects with bounded backoff and reconciles committed deliveries before resuming. The health endpoint returns 503 during recovery. The service still needs a working database at startup. Unexpected application failures can trigger a platform restart. Session tokens remain in browser storage and should be protected from script injection.
