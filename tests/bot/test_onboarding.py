import pytest

from app.bot.states.forms import OnboardingStates
from app.i18n.loader import i18n


def test_onboarding_states_defined():
    assert OnboardingStates.waiting_language is not None
    assert OnboardingStates.waiting_business_name is not None
    assert OnboardingStates.waiting_business_type is not None


def test_i18n_english_onboarding():
    text = i18n.get("en", "onboarding.choose_language")
    assert "language" in text.lower()


def test_i18n_russian_onboarding():
    text = i18n.get("ru", "onboarding.choose_language")
    assert "язык" in text.lower()


def test_i18n_uzbek_onboarding():
    text = i18n.get("uz", "onboarding.choose_language")
    assert "til" in text.lower()


def test_i18n_fallback_to_russian():
    text = i18n.get("xx", "onboarding.choose_language")
    assert text == i18n.get("ru", "onboarding.choose_language")


def test_i18n_fallback_to_key():
    text = i18n.get("en", "nonexistent.key.here")
    assert text == "nonexistent.key.here"


def test_i18n_format_params():
    text = i18n.get("en", "inventory.product_saved", name="Cola", price="8000", quantity=50)
    assert "Cola" in text
    assert "8000" in text


def test_business_types_translations():
    for lang in ["en", "ru", "uz"]:
        for btype in ["type_shop", "type_restaurant", "type_service", "type_other"]:
            text = i18n.get(lang, f"onboarding.{btype}")
            assert text != f"onboarding.{btype}"
