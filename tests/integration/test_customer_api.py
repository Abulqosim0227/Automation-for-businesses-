import pytest


@pytest.mark.asyncio
async def test_create_customer(client, auth_headers):
    resp = await client.post("/api/customers", json={
        "name": "API Customer",
        "phone": "+998901112233",
    }, headers=auth_headers)
    assert resp.status_code == 201
    assert resp.json()["name"] == "API Customer"


@pytest.mark.asyncio
async def test_list_customers(client, auth_headers, customer):
    resp = await client.get("/api/customers", headers=auth_headers)
    assert resp.status_code == 200
    assert len(resp.json()) >= 1


@pytest.mark.asyncio
async def test_search_customers(client, auth_headers, customer):
    resp = await client.get("/api/customers?q=Test", headers=auth_headers)
    assert resp.status_code == 200
    names = [c["name"] for c in resp.json()]
    assert "Test Customer" in names


@pytest.mark.asyncio
async def test_get_customer(client, auth_headers, customer):
    resp = await client.get(f"/api/customers/{customer.id}", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["name"] == "Test Customer"


@pytest.mark.asyncio
async def test_update_customer(client, auth_headers, customer):
    resp = await client.patch(f"/api/customers/{customer.id}", json={
        "name": "Updated Customer",
    }, headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["name"] == "Updated Customer"


@pytest.mark.asyncio
async def test_delete_customer(client, auth_headers, customer):
    resp = await client.delete(f"/api/customers/{customer.id}", headers=auth_headers)
    assert resp.status_code == 204


@pytest.mark.asyncio
async def test_add_loyalty_points(client, auth_headers, customer):
    resp = await client.post(f"/api/customers/{customer.id}/loyalty/add", json={
        "points": 100,
    }, headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["loyalty_points"] == 100


@pytest.mark.asyncio
async def test_redeem_loyalty_points(client, auth_headers, customer, db):
    customer.loyalty_points = 200
    await db.flush()
    resp = await client.post(f"/api/customers/{customer.id}/loyalty/redeem", json={
        "points": 50,
    }, headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["loyalty_points"] == 150


@pytest.mark.asyncio
async def test_redeem_insufficient(client, auth_headers, customer):
    resp = await client.post(f"/api/customers/{customer.id}/loyalty/redeem", json={
        "points": 999999,
    }, headers=auth_headers)
    assert resp.status_code == 400
