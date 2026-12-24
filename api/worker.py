"""Queue worker: takes order.placed events off Redis and 'sends' the confirmation email."""
import json
import os

import redis

r = redis.Redis.from_url(os.environ.get("REDIS_URL", "redis://localhost:6379/0"), decode_responses=True)
print("worker: waiting for order.placed events", flush=True)
while True:
    item = r.brpop("events:order.placed", timeout=5)
    if item:
        event = json.loads(item[1])
        count = sum(int(q) for q in event["items"].values())
        print(f"worker: confirmation email sent for {event['order_id']} ({count} items)", flush=True)
