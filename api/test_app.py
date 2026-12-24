"""Tests run against a real Redis and Postgres: locally through Docker Compose, in CI as service containers."""
import os
import pathlib

import psycopg
import pytest

import app as shop


@pytest.fixture(autouse=True)
def fresh_data():
    sql = (pathlib.Path(__file__).parent.parent / "db" / "init.sql").read_text()
    with psycopg.connect(shop.DB_URL) as conn:
        conn.execute(sql)
    shop.cache.flushdb()
    yield


@pytest.fixture
def client():
    return shop.app.test_client()


def test_health(client):
    assert client.get("/healthz").json == {"ok": True}
    assert client.get("/readyz").status_code == 200


def test_product_cache_miss_then_hit(client):
    first = client.get("/api/products/417")
    second = client.get("/api/products/417")
    assert first.status_code == 200 and first.json["name"] == "Grey wool pullover"
    assert first.headers["X-Cache"] == "MISS"
    assert second.headers["X-Cache"] == "HIT"
    assert first.json == second.json


def test_unknown_product(client):
    assert client.get("/api/products/9999").status_code == 404


def test_cart_then_checkout_queues_an_event(client):
    cart = client.post("/api/cart", json={"product_id": 417, "qty": 2}).json
    headers = {"X-Cart-Id": cart["cart_id"]}
    order = client.post("/api/checkout", headers=headers).json
    assert order["status"] == "confirmed" and order["order_id"].startswith("XC-")
    assert shop.cache.llen("events:order.placed") == 1
    with psycopg.connect(shop.DB_URL) as conn:
        assert conn.execute("SELECT count(*) FROM orders").fetchone()[0] == 1


def test_empty_checkout_is_refused(client):
    assert client.post("/api/checkout", headers={"X-Cart-Id": "nope"}).status_code == 400


def test_bad_cart_input(client):
    assert client.post("/api/cart", json={"product_id": "abc"}).status_code == 400


def test_low_stock_badge(client):
    assert client.get("/api/products/417").json["badge"] == "Only 3 left"
    assert "badge" not in client.get("/api/products/418").json
