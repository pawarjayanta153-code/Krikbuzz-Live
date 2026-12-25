# Krikbuzz Live architecture

```mermaid
flowchart LR
 Browser -->|HTTPS assets| Vercel
 Browser -->|REST and WSS| Gateway[Vercel Node gateway]
 Gateway -->|HTTPS and WSS| App[Single aiohttp process]
 Ticker[2.35 second ticker] --> App
 App --> PG[(Neon PostgreSQL)]
 App -->|AI within budget| Groq
 App -->|optional local inference| Ollama
 App -->|ordered events| Redis
 Redis -->|Pub/Sub| Relay[Read-only WebSocket relay]
 Relay -->|history| PG
 Relay -->|optional WSS route| Gateway
 App -->|ordered queues| Gateway
```

## Data and ordering
Users have a unique email, salted scrypt digest and server-side role. Sessions map opaque tokens to users and expiry. Balls use an increasing sequence key and a JSON snapshot with game, innings, legal count, player stats and outcome. Wides add a run without advancing the legal count. Bets are unique per game, innings, over and account. The over settlement and ball write commit together. Chat stores names and messages for demo. Recaps use the closing sequence. Groq tables hold call times and pause deadlines.

After commit the server broadcasts to per-connection queues. A reconnect registers its queue, snapshots the last sequence and sends replay through that boundary before draining live messages. Slow clients disconnect and replay. Vercel functions can time out. The browser reconnects with since. The Python process owns the match clock independently.

## Trade-offs
Production uses a single synchronous psycopg connection. Network stalls can delay the event loop. The ticker resumes from the latest committed ball on restart. Without DATABASE_URL the local store uses SQLite WAL. A sleeping Render instance pauses simulation. An always-on host and async database access would reduce these risks.
One writer simplifies ordering. Database growth, socket count, gateway duration and fan-out bandwidth limit scale. At 100,000 viewers use a single elected producer, shared durable event storage and Redis pub/sub across gateways, preserving replay from storage. Redis fan-out is optional and needs an enabled relay. Client offline mode caches the app shell and a recent public score snapshot. No credentials are embedded in the build.

The question classifier selects a server-calculated fact. Unknown labels trigger a refusal. Model calls can fail or hit quota. A small bigram model trained on curated outcome phrases supplies the immediate line. An optional Ollama model or Groq generates a constrained phrase, ordering and context plan in the background. Invalid replies are discarded. A fresh LLM call per ball is not guaranteed. Uncached free text fails closed on configured provider errors. Allowlisted reactions remain available.

## Recovery and consistency

A simulator builds a candidate from a deep copy. A unique sequence key decides which concurrent writer commits. A losing process replays the winning rows in order without re-awarding points or issuing duplicate push alerts. This protects short deployment overlaps. Run only one long-lived simulator.

During a PostgreSQL connection failure the ticker reconnects with bounded backoff and reconciles committed deliveries before resuming. The health endpoint returns 503 during recovery. The service still needs a working database at startup. Unexpected application failures can trigger a platform restart. Session tokens remain in browser storage and should be protected from script injection.


## Distributed delivery

The gateway sends all API traffic to the primary. With WS_RELAY_URL configured, the gateway probes relay health asynchronously. A new connection goes to primary while health is unknown. A successful check permits relay routing for up to 20 seconds. Only then does each new socket have a 50% chance of using the relay. The relay handshake deadline is 550 ms. This probability does not guarantee a 25/25 split. The primary commits balls, queues local events and publishes the same public payloads through one bounded Redis queue. This keeps Redis I/O out of the scoring path. Only the primary performs moderation, prediction writes, notifications and simulation.

The relay subscribes before reading history. It discards old sequences and repairs gaps from the shared database. On Redis interruption it closes clients and retries. A gateway facing a failed relay reconnects to the primary using the last forwarded sequence. The browser also checks sequence gaps, reconnects and ignores duplicates. Pub/Sub is ephemeral. Live chat updates can be missed during outages and recent chat can be reloaded via the API. Only deliveries have durable sequence replay. Relay viewers are not included in the primary admin connection count. This topology scales socket delivery but has no automatic primary election. In-memory auth and chat throttles reset at primary restart.

### Delivery and recap constraints

The primary broadcasts a committed ball before scheduling provider work. Groq plans are validated against the outcome vocabulary. The call_plans table stores eight vocabulary indices in one row. Startup validates and restores those choices. The immediate line reports groq-cached-style when a plan is reused. No past scores are inserted. Ollama can still perform fresh background inference if configured. A local bigram model covers cache misses and quota failures.

At innings end the primary reads deliveries backward in pages to the innings boundary, ranks five facts using shared deliveries, stores three distinct highlights and publishes them. A valid ranking of three distinct fact indices replaces that selection for the same sequence. The score, chase result and all numbers come from stored data. Rate limits can prevent AI selection. The browser ignores older summaries.

### Reconnect and recovery

Each process retains the last 320 committed deliveries in sequence order and applies commentary corrections. The socket captures its boundary and registers the live queue before replay. Older ranges use ordered pages of at most 128 rows from storage. Readers yield between pages. A slow consumer can still fill the bounded queue and must reconnect from its own cursor.

The gateway checks sequence continuity, retries a closed primary up to twice between deliveries, and switches a stalled relay to primary. A relay cannot generate balls while the writer is offline. Timeouts can exceed the one-second objective during failover. Synchronous remote database commits, platform sleep, and network delays remain latency risks.
