import json
from datetime import date

import pytest
from fastapi.testclient import TestClient

from api.app import DIST, create_app


@pytest.fixture(scope="module")
def client(tmp_path_factory):
    mp = pytest.MonkeyPatch()
    folder = tmp_path_factory.mktemp("api")
    mp.chdir(folder)
    mp.delenv("GEMINI_API_KEY", raising=False)
    mp.setenv("SHOP_NAME", "Mama Tolu Stores")

    def fake_stream(turns, system):
        assert "Facts about the shop" in system
        yield "Coca-Cola runs out Sat 19 Dec. "
        yield "Order 999 crates."

    app = create_app(
        state=folder / "state", schedule=False, stream=fake_stream, now=lambda: date(2026, 12, 18)
    )
    with TestClient(app) as client:
        yield client
    mp.undo()


def test_every_page_path_serves_the_app(client):
    for path in ("/", "/orders", "/stock/D01"):
        page = client.get(path)
        if (DIST / "index.html").exists():
            assert page.status_code == 200 and '<div id="root">' in page.text
        else:
            assert page.status_code == 503 and "pnpm build" in page.text
    assert client.get("/api/nothing-here").status_code == 404


def test_today_plans_first_and_sums_up(client):
    today = client.get("/api/today").json()
    assert today["shop"] == "Mama Tolu Stores"
    assert today["brief"]["source"].startswith("template")
    assert today["last_run"]["trigger"] == "first open of the day"
    drafts = client.get("/api/orders", params={"status": "draft"}).json()
    assert today["orders_to_approve"] == len(drafts) > 0
    assert today["running_out_soon"] <= today["running_out_this_week"] <= today["products"]


def test_approve_send_and_reject(client):
    first, second = client.get("/api/orders", params={"status": "draft"}).json()[:2]
    assert client.post(f"/api/orders/{first['number']}/approve").json()["status"] == "approved"
    assert client.post(f"/api/orders/{first['number']}/send").json()["status"] == "sent"
    assert client.post(f"/api/orders/{first['number']}/approve").status_code == 409
    rejected = client.post(f"/api/orders/{second['number']}/reject", json={"reason": "enough"})
    assert rejected.json()["history"][-1]["note"] == "enough"
    assert client.get(f"/api/orders/{first['number']}").json()["status"] == "sent"
    assert client.post("/api/orders/PO-NOPE/approve").status_code == 404


def test_running_again_keeps_what_the_owner_did(client):
    sent = client.get("/api/orders", params={"status": "sent"}).json()
    run = client.post("/api/agent/run").json()
    assert run["trigger"] == "run by the owner" and "plan" not in run
    assert client.get("/api/orders", params={"status": "sent"}).json() == sent
    runs = client.get("/api/runs").json()
    assert runs[0]["id"] == run["id"] and len(runs) >= 2
    assert client.get(f"/api/runs/{run['id']}").json()["plan"]["orders"]


def test_settings_are_checked_and_saved(client):
    agent = client.get("/api/agent").json()
    assert agent["settings"] == agent["defaults"]
    bad = {**agent["settings"], "service_level": 0.5}
    assert client.put("/api/agent/settings", json=bad).status_code == 422
    good = {**agent["settings"], "extra_cover_days": 4, "run_at": "06:30"}
    assert client.put("/api/agent/settings", json=good).json()["settings"] == good


def test_stock_and_product_detail(client):
    stock = client.get("/api/stock").json()
    ranks = [{"critical": 0, "warning": 1, "ok": 2}[r["status"]] for r in stock]
    assert ranks == sorted(ranks) and all(r["supplier"] for r in stock)
    product = client.get(f"/api/products/{stock[0]['product_id']}").json()
    assert len(product["history"]) == 56 and len(product["forecast"]) == 14
    assert product["supplier"] and product["competitors"]
    assert client.get("/api/products/NOPE").status_code == 404


def test_suppliers(client):
    suppliers = client.get("/api/suppliers").json()
    assert len(suppliers) == 4
    one = client.get(f"/api/suppliers/{suppliers[0]['supplier_id']}").json()
    assert one["stock"] and one["recent_deliveries"]
    assert one["safe_days"] >= one["promised_days"]
    assert client.get("/api/suppliers/S9").status_code == 404


def test_chat_streams_and_saves_the_reply(client):
    chat = client.post("/api/chats").json()
    reply = client.post(f"/api/chats/{chat['id']}/messages", json={"text": "What runs out?"})
    assert reply.headers["content-type"].startswith("text/event-stream")
    events = [json.loads(line[5:]) for line in reply.text.splitlines() if line.startswith("data:")]
    assert "".join(e.get("delta", "") for e in events).startswith("Coca-Cola")
    done = events[-1]
    assert done["done"] and done["message"]["unchecked"] == ["999"]
    saved = client.get(f"/api/chats/{chat['id']}").json()
    assert [m["role"] for m in saved["messages"]] == ["owner", "assistant"]
    assert saved["title"] == "What runs out?"
    assert client.post(f"/api/chats/{chat['id']}/messages", json={"text": " "}).status_code == 422
    assert client.delete(f"/api/chats/{chat['id']}").status_code == 200
    assert client.get(f"/api/chats/{chat['id']}").status_code == 404


def test_the_till_sells_and_takes_stock_off(client):
    till = client.get("/api/till").json()
    coke = next(p for p in till["products"] if p["name"] == "Coca-Cola 50cl")
    sale = {
        "lines": [{"product_id": coke["product_id"], "quantity": 3}],
        "payment": "transfer",
        "cashier": "Bisi",
    }
    receipt = client.post("/api/sales", json=sale).json()
    assert receipt["total"] == 3 * coke["price"] and receipt["cashier"] == "Bisi"
    after = client.get("/api/till").json()
    assert (
        next(p for p in after["products"] if p["product_id"] == coke["product_id"])["on_hand"]
        == coke["on_hand"] - 3
    )
    assert after["takings"]["by_payment"]["transfer"] == receipt["total"]
    stock = client.get("/api/stock").json()
    assert (
        next(r for r in stock if r["product_id"] == coke["product_id"])["on_hand"]
        == coke["on_hand"] - 3
    )
    too_many = {"lines": [{"product_id": coke["product_id"], "quantity": 10**6}]}
    assert "left" in client.post("/api/sales", json=too_many).json()["detail"]
    assert client.get("/api/sales").json()["receipts"][0]["id"] == receipt["id"]


def test_a_new_product_can_be_sold_straight_away(client):
    new = {
        "name": "Mr Chef Seasoning 10g",
        "category": "flour",
        "unit": "pack",
        "case_size": 10,
        "supplier_id": "S2",
        "cost_price": 1500,
        "selling_price": 1800,
        "on_hand": 20,
    }
    product_id = client.post("/api/products", json=new).json()["product_id"]
    assert client.post("/api/products", json=new).status_code == 409
    row = next(r for r in client.get("/api/stock").json() if r["product_id"] == product_id)
    assert row["status"] == "new" and row["on_hand"] == 20
    assert client.get(f"/api/products/{product_id}").json()["history"] == []
    sale = {"lines": [{"product_id": product_id, "quantity": 2}]}
    assert client.post("/api/sales", json=sale).json()["total"] == 3600
    assert client.put(f"/api/products/{product_id}/stock", json={"on_hand": 15}).status_code == 200
    edited = {**new, "selling_price": 1900}
    del edited["on_hand"]
    assert client.put(f"/api/products/{product_id}", json=edited).status_code == 200
    assert client.get(f"/api/products/{product_id}").json()["selling_price"] == 1900
