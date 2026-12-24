"""x-clothes mini API: products behind a Redis cache, a cart, and a checkout that queues an event.

The same shape as a real shop, shrunk to one small service you can run on a laptop.
"""
import json
import os
import socket
import time
import uuid

import psycopg
import redis
from flask import Flask, jsonify, request

from catalog import to_item

app = Flask(__name__)
DB_URL = os.environ.get("DATABASE_URL", "postgresql://shop:shop@localhost:5432/shop")
REDIS_URL = os.environ.get("REDIS_URL", "redis://localhost:6379/0")
VERSION = os.environ.get("APP_VERSION", "1.0.0")
CACHE_TTL = int(os.environ.get("CACHE_TTL", "30"))
cache = redis.Redis.from_url(REDIS_URL, decode_responses=True, socket_timeout=2)


def db():
    return psycopg.connect(DB_URL, connect_timeout=3)


@app.after_request
def stamp(resp):
    # Which copy of the app answered, and which version: useful when you scale and roll out.
    resp.headers["X-Served-By"] = socket.gethostname()
    resp.headers["X-App-Version"] = VERSION
    return resp


@app.get("/healthz")
def healthz():
    # Liveness: the process is up. Kubernetes restarts the container if this fails.
    return {"ok": True}


@app.get("/readyz")
def readyz():
    # Readiness: can this copy serve traffic right now? Kubernetes only sends traffic if it can.
    try:
        cache.ping()
        with db() as conn:
            conn.execute("SELECT 1")
        return {"ready": True}
    except Exception as exc:  # report the kind of failure, never connection details
        return {"ready": False, "error": type(exc).__name__}, 503


@app.get("/api/products/<int:pid>")
def product(pid):
    key = f"product:{pid}"
    hit = cache.get(key)
    if hit:  # cache-aside: answer from Redis when we can
        resp = jsonify(json.loads(hit))
        resp.headers["X-Cache"] = "HIT"
        return resp
    with db() as conn:  # otherwise ask Postgres, then remember the answer for CACHE_TTL seconds
        row = conn.execute(
            "SELECT id, name, price_egp, stock FROM products WHERE id = %s", (pid,)
        ).fetchone()
    if row is None:
        return {"error": "not found"}, 404
    item = to_item(row)
    cache.setex(key, CACHE_TTL, json.dumps(item))
    resp = jsonify(item)
    resp.headers["X-Cache"] = "MISS"
    return resp


@app.post("/api/cart")
def add_to_cart():
    cart = request.headers.get("X-Cart-Id") or uuid.uuid4().hex[:12]
    body = request.get_json(silent=True) or {}
    try:
        pid = int(body.get("product_id", 0))
        qty = max(1, min(int(body.get("qty", 1)), 5))
    except (TypeError, ValueError):
        return {"error": "product_id and qty must be numbers"}, 400
    key = f"cart:{cart}"
    cache.hincrby(key, str(pid), qty)
    cache.expire(key, 3600)
    return {"cart_id": cart, "items": cache.hgetall(key)}


@app.post("/api/checkout")
def checkout():
    cart = request.headers.get("X-Cart-Id", "")
    key = f"cart:{cart}"
    items = cache.hgetall(key) if cart else {}
    if not items:
        return {"error": "empty cart"}, 400
    order_id = "XC-" + uuid.uuid4().hex[:8].upper()
    with db() as conn:  # the order is written to the database first...
        conn.execute("INSERT INTO orders (id, items) VALUES (%s, %s)", (order_id, json.dumps(items)))
    # ...then announced on a queue, so email and warehouse work never slows the shopper down
    cache.lpush("events:order.placed", json.dumps({"order_id": order_id, "items": items, "ts": time.time()}))
    cache.delete(key)
    return {"order_id": order_id, "status": "confirmed", "payment": "test mode: no card is used"}
