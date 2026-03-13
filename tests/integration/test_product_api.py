import pytest


@pytest.mark.asyncio
async def test_create_product(client, auth_headers):
    resp = await client.post("/api/products", json={
        "name": "API Product",
        "price": "15000",
        "quantity": 25,
    }, headers=auth_headers)
    assert resp.status_code == 201
    data = resp.json()
    assert data["name"] == "API Product"
    assert data["quantity"] == 25


@pytest.mark.asyncio
async def test_list_products(client, auth_headers, product):
    resp = await client.get("/api/products", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data, list)
    assert len(data) >= 1


@pytest.mark.asyncio
async def test_get_product(client, auth_headers, product):
    resp = await client.get(f"/api/products/{product.id}", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["id"] == str(product.id)


@pytest.mark.asyncio
async def test_update_product(client, auth_headers, product):
    resp = await client.patch(f"/api/products/{product.id}", json={
        "name": "Updated via API",
    }, headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["name"] == "Updated via API"


@pytest.mark.asyncio
async def test_delete_product(client, auth_headers, product):
    resp = await client.delete(f"/api/products/{product.id}", headers=auth_headers)
    assert resp.status_code == 204
    resp2 = await client.get(f"/api/products/{product.id}", headers=auth_headers)
    assert resp2.status_code == 404


@pytest.mark.asyncio
async def test_low_stock(client, auth_headers, db, business):
    from decimal import Decimal
    from tests.factories import make_product
    p = make_product(business.id, name="Almost Out", quantity=1, low_stock_threshold=10)
    db.add(p)
    await db.flush()
    resp = await client.get("/api/products/low-stock", headers=auth_headers)
    assert resp.status_code == 200
    names = [p["name"] for p in resp.json()]
    assert "Almost Out" in names


@pytest.mark.asyncio
async def test_unauthorized(client):
    resp = await client.get("/api/products")
    assert resp.status_code == 403
