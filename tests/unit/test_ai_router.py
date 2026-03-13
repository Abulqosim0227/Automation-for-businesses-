from unittest.mock import AsyncMock, patch

import pytest

from app.ai.openrouter_client import AIClient, AIHealthChecker, AIUnavailableError
from app.ai.prompts import build_prompt
from app.services.payment import payment_service
from tests.factories import make_invoice


def test_build_prompt():
    prompt = build_prompt(
        business_name="Test Shop",
        business_type="shop",
        language="en",
        today_sales="500000",
        today_count=5,
        week_sales="2000000",
        low_stock_items="Cola (3), Bread (2)",
        top_product="Chicken Plov",
        recent_messages="User: How are sales?\nAssistant: Going well!",
        user_question="What should I restock?",
    )
    assert "Test Shop" in prompt
    assert "500000" in prompt
    assert "What should I restock?" in prompt


def test_health_checker_preferred_url():
    checker = AIHealthChecker()
    checker.primary_healthy = True
    checker.fallback_healthy = True
    assert checker.get_preferred_url() is not None

    checker.primary_healthy = False
    url = checker.get_preferred_url()
    assert url is not None  # fallback

    checker.fallback_healthy = False
    assert checker.get_preferred_url() is None


@pytest.mark.asyncio
async def test_ai_client_both_fail():
    client = AIClient()
    with patch("httpx.AsyncClient.get", side_effect=Exception("Connection refused")):
        with pytest.raises(AIUnavailableError):
            await client.chat("test")


def test_payme_link_generation():
    from unittest.mock import MagicMock
    invoice = MagicMock()
    invoice.total_amount = 100000
    invoice.invoice_number = "INV-202603-0001"
    link = payment_service.generate_payme_link(invoice)
    assert "checkout.paycom.uz" in link
    assert "10000000" in link  # amount in tiyin


def test_click_link_generation():
    from unittest.mock import MagicMock
    invoice = MagicMock()
    invoice.total_amount = 100000
    invoice.invoice_number = "INV-202603-0001"
    link = payment_service.generate_click_link(invoice)
    assert "my.click.uz" in link
    assert "INV-202603-0001" in link


def test_payme_signature_invalid():
    assert payment_service.verify_payme_signature("") is False
    assert payment_service.verify_payme_signature("Basic invalid") is False


def test_click_signature_invalid():
    assert payment_service.verify_click_signature({}) is False
