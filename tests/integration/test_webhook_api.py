import pytest


@pytest.mark.asyncio
async def test_health_check(client):
    resp = await client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "healthy"


@pytest.mark.asyncio
async def test_telegram_webhook_invalid_secret(client):
    resp = await client.post("/webhook", json={}, headers={
        "X-Telegram-Bot-Api-Secret-Token": "wrong-secret",
    })
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_payme_webhook_invalid_signature(client):
    resp = await client.post("/api/webhooks/payme", json={
        "method": "CheckPerformTransaction",
        "params": {},
    }, headers={"Authorization": "Basic invalid"})
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_click_webhook_invalid_signature(client):
    resp = await client.post("/api/webhooks/click", data={
        "action": "0",
        "sign_string": "invalid",
        "click_trans_id": "123",
        "service_id": "1",
        "merchant_trans_id": "INV-000",
        "amount": "10000",
        "sign_time": "2026-03-01",
    })
    data = resp.json()
    assert data["error"] == -1


@pytest.mark.asyncio
async def test_business_register(client):
    resp = await client.post("/api/businesses", json={
        "owner_telegram_id": 999999999,
        "name": "New Biz",
        "type": "shop",
        "language": "uz",
    })
    assert resp.status_code == 201
    assert resp.json()["name"] == "New Biz"


@pytest.mark.asyncio
async def test_business_register_duplicate(client, business):
    resp = await client.post("/api/businesses", json={
        "owner_telegram_id": business.owner_telegram_id,
        "name": "Duplicate",
        "type": "shop",
    })
    assert resp.status_code == 409


@pytest.mark.asyncio
async def test_get_my_business(client, auth_headers, business):
    resp = await client.get("/api/businesses/me", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["name"] == business.name


@pytest.mark.asyncio
async def test_update_my_business(client, auth_headers):
    resp = await client.patch("/api/businesses/me", json={
        "name": "Renamed Biz",
    }, headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["name"] == "Renamed Biz"
