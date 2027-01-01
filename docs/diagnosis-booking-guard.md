# Public diagnosis booking admission gate

This is a **global application-level circuit breaker**, not a per-customer IP limit or a DDoS protection service.

- Default: 20 validated booking POSTs per fixed UTC minute, including retries; 100 new booking records per UTC day.
- Same-day identical payloads within request capacity return the original receipt without consuming another daily new-booking slot. Over-limit requests receive HTTP 429 and a numeric Retry-After (seconds until the next relevant UTC window). Daily-limit denials still consume request capacity.
- Counters are stored in one seeded row in the existing booking database, serialized by a DB write lock. No IP, forwarding header, browser ID, email, question, fingerprint or request body is stored in this guard row.
- The new booking and its increments commit atomically; invalid configuration, missing seed/schema, unsupported storage or DB errors return HTTP 503 without silently bypassing the guard. The lock is not held across any external calls.
- Set `DIAGNOSIS_BOOKING_REQUESTS_PER_MINUTE` (1–1000, default 20) and `DIAGNOSIS_BOOKING_NEW_PER_DAY` (1–10000, default 100) consistently across all web instances. These are aggregate operating ceilings; a global quota can be exhausted by one caller, and bursts can cross fixed minute boundaries.

## Deployment acceptance (before actively promoting the booking page)

The checked-in Procfile/Dockerfile uses Uvicorn; example config supports SQLite and PostgreSQL. Docker test topology includes PostgreSQL and Redis, but its forwarded headers and the existing unused SlowAPI singleton do not establish the actual production proxy trust, worker count or shared Redis. This guard does not use or trust any client IP or forwarded header.

1. Run the new Alembic migration against the intended isolated staging database; confirm its one guard row and new app version on **all** web instances. SQLite is supported only when all workers really share the same local database file; separate SQLite files or replicas do not share limits. For distributed web instances, verify one shared PostgreSQL primary is used by all writers. Mixed older/newer deployments can bypass the gate.
2. Use only synthetic bookings in staging; test retry, 429 and independent clients hitting the same shared counter with small configured limits; confirm no PII is emitted to logs or retained in guard counters. Restart one web worker, then check the same persisted counter still applies.
3. Before public promotion, verify edge request/body-size protection and a trusted forwarding topology for any per-client abuse control. Do not treat this aggregate guard as identity-aware throttling; malformed/oversized requests and connection floods can still reach the edge/application. Do not blindly trust arbitrary X-Forwarded-For values.
4. Monitor aggregate 429/503 counts and real legitimate booking completion (without storing unnecessary contact details or IPs); adjust limits deliberately rather than removing the gate.

Actual production topology and deployment are not verified by this repository change. No live booking, customer contact or paid model call is part of its tests.
