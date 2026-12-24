# 24 December 2026 · WebSocket checks

Public deployment be1d973 initially returned HTTP 502 on health. Both Render services also returned 502 before recovery. After recovery the public URL delivered sequences 8375–8404 to 50 sockets. All 1,500 messages matched. Sixteen arrivals on 8375 exceeded the one-second target (maximum 1.297 seconds). Maximum simulator gap was 2.358 seconds rounded up. HTTP and WebSocket replay passed. The exact cause of the late arrivals is unknown.

The proposed gateway uses primary while the relay health probe is outstanding, limits relay handshake time to 550 ms and retries primary on failure. A slow primary can still delay startup. Codex assisted with these changes and the tests. Local gateway with an unresponsive relay delivered 200/200 in under one second each and replay passed. Separate local Redis shutdown, gateway recovery and split-server tests passed.

After deploying, repeat with a synchronized clock and record results separately from local checks.

    py check_live.py https://krikbuzz-live-five.vercel.app --balls 30
