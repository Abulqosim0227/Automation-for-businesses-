from datetime import date, timedelta

import pytest


@pytest.mark.asyncio
async def test_create_invoice(client, auth_headers, customer):
    due = (date.today() + timedelta(days=7)).isoformat()
    resp = await client.post("/api/invoices", json={
        "customer_id": str(customer.id),
        "due_date": due,
        "items": [{"description": "Consulting", "quantity": 2, "unit_price": "150000"}],
    }, headers=auth_headers)
    assert resp.status_code == 201
    data = resp.json()
    assert data["total_amount"] == "300000.00"
    assert data["invoice_number"].startswith("INV-")


@pytest.mark.asyncio
async def test_list_invoices(client, auth_headers, customer):
    due = (date.today() + timedelta(days=7)).isoformat()
    await client.post("/api/invoices", json={
        "customer_id": str(customer.id),
        "due_date": due,
        "items": [{"description": "Item", "quantity": 1, "unit_price": "10000"}],
    }, headers=auth_headers)
    resp = await client.get("/api/invoices", headers=auth_headers)
    assert resp.status_code == 200
    assert len(resp.json()) >= 1


@pytest.mark.asyncio
async def test_get_invoice(client, auth_headers, customer):
    due = (date.today() + timedelta(days=7)).isoformat()
    create_resp = await client.post("/api/invoices", json={
        "customer_id": str(customer.id),
        "due_date": due,
        "items": [{"description": "Fetch me", "quantity": 1, "unit_price": "50000"}],
    }, headers=auth_headers)
    inv_id = create_resp.json()["id"]
    resp = await client.get(f"/api/invoices/{inv_id}", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["id"] == inv_id


@pytest.mark.asyncio
async def test_update_invoice_status(client, auth_headers, customer):
    due = (date.today() + timedelta(days=7)).isoformat()
    create_resp = await client.post("/api/invoices", json={
        "customer_id": str(customer.id),
        "due_date": due,
        "items": [{"description": "Status test", "quantity": 1, "unit_price": "10000"}],
    }, headers=auth_headers)
    inv_id = create_resp.json()["id"]
    resp = await client.patch(f"/api/invoices/{inv_id}/status", json={
        "status": "paid",
    }, headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["status"] == "paid"
    assert resp.json()["paid_at"] is not None


@pytest.mark.asyncio
async def test_filter_by_status(client, auth_headers, customer):
    due = (date.today() + timedelta(days=7)).isoformat()
    await client.post("/api/invoices", json={
        "customer_id": str(customer.id),
        "due_date": due,
        "items": [{"description": "Draft one", "quantity": 1, "unit_price": "10000"}],
    }, headers=auth_headers)
    resp = await client.get("/api/invoices?status=draft", headers=auth_headers)
    assert resp.status_code == 200
    assert all(i["status"] == "draft" for i in resp.json())
