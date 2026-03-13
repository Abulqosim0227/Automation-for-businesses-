import pytest


@pytest.mark.asyncio
async def test_create_transaction(client, auth_headers, product):
    resp = await client.post("/api/transactions", json={
        "items": [{"product_id": str(product.id), "quantity": 2}],
        "payment_method": "cash",
    }, headers=auth_headers)
    assert resp.status_code == 201
    data = resp.json()
    assert len(data["items"]) == 1
    assert data["payment_method"] == "cash"


@pytest.mark.asyncio
async def test_create_transaction_insufficient_stock(client, auth_headers, product):
    resp = await client.post("/api/transactions", json={
        "items": [{"product_id": str(product.id), "quantity": 99999}],
        "payment_method": "cash",
    }, headers=auth_headers)
    assert resp.status_code == 400


@pytest.mark.asyncio
async def test_list_transactions(client, auth_headers, product):
    await client.post("/api/transactions", json={
        "items": [{"product_id": str(product.id), "quantity": 1}],
        "payment_method": "card",
    }, headers=auth_headers)
    resp = await client.get("/api/transactions", headers=auth_headers)
    assert resp.status_code == 200
    assert len(resp.json()) >= 1


@pytest.mark.asyncio
async def test_get_transaction(client, auth_headers, product):
    create_resp = await client.post("/api/transactions", json={
        "items": [{"product_id": str(product.id), "quantity": 1}],
        "payment_method": "payme",
    }, headers=auth_headers)
    tx_id = create_resp.json()["id"]
    resp = await client.get(f"/api/transactions/{tx_id}", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["id"] == tx_id


@pytest.mark.asyncio
async def test_transaction_empty_items(client, auth_headers):
    resp = await client.post("/api/transactions", json={
        "items": [],
        "payment_method": "cash",
    }, headers=auth_headers)
    assert resp.status_code == 422  # validation error


@pytest.mark.asyncio
async def test_list_with_date_filter(client, auth_headers, product):
    await client.post("/api/transactions", json={
        "items": [{"product_id": str(product.id), "quantity": 1}],
        "payment_method": "cash",
    }, headers=auth_headers)
    resp = await client.get(
        "/api/transactions?date_from=2020-01-01T00:00:00&date_to=2099-12-31T23:59:59",
        headers=auth_headers,
    )
    assert resp.status_code == 200
    assert len(resp.json()) >= 1
