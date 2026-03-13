> **RULES — READ BEFORE EVERY FILE**
> 1. Never write code without asking permission first. Explain what you will write and why before writing it.
> 2. After writing code, explain it, then ask permission before moving to the next function/file.
> 3. State which file you are starting with before touching it.
> 4. Code must be: clean, fast, understandable. No unnecessary comments. No emojis. No bloat.
> 5. Shorter and cleaner is better than longer. Every line must earn its place.
> 6. Top priority: privacy and security. Users' data depends on us.
> 7. Check your own code after writing it. Alert on any concerns.
> 8. Never skip or forget these rules.

# 09 — Internationalization (i18n)

## Overview
Trilingual support for Uzbek, Russian, and English. All bot messages, keyboards, reports, and AI responses are localized. Language preference stored per-business and applied via middleware.

## Architecture Decisions
- **JSON translation files**: Simple key-value JSON files in `app/i18n/locales/`
- **Middleware-based**: `I18nMiddleware` injects a `_()` translation function into every handler
- **Per-business language**: Stored in `businesses.language` column (uz/ru/en), default `ru`
- **Nested keys**: Dot-notation access for organized translations (e.g., `menu.inventory`)
- **Fallback chain**: Requested language → Russian → English → raw key

## Translation Files

### Structure
```
app/i18n/locales/
├── uz.json    # O'zbek tili
├── ru.json    # Русский язык
└── en.json    # English
```

### Key Categories
```json
{
  "onboarding": { ... },
  "menu": { ... },
  "inventory": { ... },
  "sales": { ... },
  "customers": { ... },
  "invoices": { ... },
  "reports": { ... },
  "ai": { ... },
  "settings": { ... },
  "common": { ... },
  "errors": { ... },
  "scheduler": { ... }
}
```

### Sample: English (en.json)
```json
{
  "onboarding": {
    "choose_language": "Choose your language:",
    "enter_business_name": "What is your business name?",
    "choose_business_type": "What type of business?",
    "type_shop": "Shop",
    "type_restaurant": "Restaurant",
    "type_service": "Service",
    "type_other": "Other",
    "setup_complete": "You're all set! Here's your dashboard."
  },
  "menu": {
    "inventory": "Inventory",
    "new_sale": "New Sale",
    "customers": "Customers",
    "reports": "Reports",
    "invoices": "Invoices",
    "ai_chat": "AI Chat",
    "settings": "Settings"
  },
  "inventory": {
    "title": "Inventory Management",
    "add_product": "Add Product",
    "view_stock": "View Stock",
    "low_stock": "Low Stock",
    "enter_name": "Enter product name:",
    "enter_price": "Enter price (UZS):",
    "enter_quantity": "Enter quantity:",
    "enter_category": "Enter category (or /skip):",
    "product_saved": "Product saved: {name} — {price} UZS x{quantity}",
    "product_updated": "Product updated.",
    "product_deleted": "Product deactivated.",
    "low_stock_alert": "Low stock items ({count}):",
    "no_low_stock": "All products are well-stocked.",
    "stock_item": "{name} — {quantity} left (threshold: {threshold})"
  },
  "sales": {
    "title": "Record New Sale",
    "select_products": "Select products:",
    "enter_quantity": "Quantity for {product}:",
    "select_customer": "Select customer (or /skip):",
    "select_payment": "Payment method:",
    "payment_cash": "Cash",
    "payment_card": "Card",
    "payment_payme": "Payme",
    "payment_click": "Click",
    "payment_transfer": "Transfer",
    "confirm_sale": "Confirm sale?\n\n{summary}\n\nTotal: {total} UZS",
    "sale_recorded": "Sale recorded! Total: {total} UZS",
    "insufficient_stock": "Not enough stock for {product}. Available: {available}"
  },
  "customers": {
    "title": "Customer Management",
    "add_customer": "Add Customer",
    "search": "Search",
    "all_customers": "All Customers",
    "enter_name": "Customer name:",
    "enter_phone": "Phone number (or /skip):",
    "customer_saved": "Customer saved: {name}",
    "customer_detail": "Name: {name}\nPhone: {phone}\nTotal spent: {total_spent} UZS\nVisits: {visits}\nLast visit: {last_visit}\nLoyalty points: {points}",
    "no_customers": "No customers yet.",
    "inactive_title": "Customers not seen in {days}+ days:"
  },
  "reports": {
    "title": "Reports",
    "today": "Today",
    "this_week": "This Week",
    "this_month": "This Month",
    "top_products": "Top Products",
    "ai_insights": "AI Insights",
    "daily_report": "Daily Report — {date}\n\nTotal Sales: {total} UZS\nTransactions: {count}\n\nBy Payment:\n{by_payment}\n\nTop Product: {top_product}",
    "no_sales": "No sales recorded for this period."
  },
  "invoices": {
    "title": "Invoices",
    "create": "Create Invoice",
    "pending": "Pending",
    "overdue": "Overdue",
    "select_customer": "Select customer for invoice:",
    "add_items": "Add item — enter description:",
    "enter_qty": "Quantity:",
    "enter_price": "Unit price (UZS):",
    "add_more": "Add another item?",
    "enter_due_date": "Due date (DD.MM.YYYY):",
    "invoice_created": "Invoice #{number} created — {total} UZS\nDue: {due_date}",
    "invoice_sent": "Invoice sent to {customer} via Telegram.",
    "status_paid": "Paid",
    "status_overdue": "Overdue",
    "status_draft": "Draft",
    "status_sent": "Sent",
    "status_cancelled": "Cancelled"
  },
  "ai": {
    "welcome": "Ask me anything about your business!",
    "thinking": "Thinking...",
    "budget_exceeded": "Daily AI limit reached. Resets tomorrow at midnight.",
    "rate_limited": "Too many requests. Please wait a moment.",
    "unavailable": "AI is temporarily unavailable. Here's what I found in your data:"
  },
  "settings": {
    "title": "Settings",
    "language": "Language",
    "business_name": "Business Name",
    "business_type": "Business Type",
    "subscription": "Subscription",
    "language_changed": "Language changed to English.",
    "name_changed": "Business name updated to: {name}"
  },
  "common": {
    "confirm": "Confirm",
    "cancel": "Cancel",
    "back": "Back",
    "skip": "Skip",
    "next": "Next",
    "previous": "Previous",
    "done": "Done",
    "yes": "Yes",
    "no": "No",
    "page": "Page {current}/{total}"
  },
  "errors": {
    "invalid_number": "Please enter a valid number.",
    "invalid_date": "Please enter a valid date (DD.MM.YYYY).",
    "not_found": "Not found.",
    "unauthorized": "Please use /start to set up your business first.",
    "unknown": "Something went wrong. Please try again."
  }
}
```

### Sample: Russian (ru.json)
```json
{
  "onboarding": {
    "choose_language": "Выберите язык:",
    "enter_business_name": "Как называется ваш бизнес?",
    "choose_business_type": "Тип бизнеса?",
    "type_shop": "Магазин",
    "type_restaurant": "Ресторан",
    "type_service": "Услуги",
    "type_other": "Другое",
    "setup_complete": "Готово! Вот ваша панель управления."
  },
  "menu": {
    "inventory": "Склад",
    "new_sale": "Новая продажа",
    "customers": "Клиенты",
    "reports": "Отчёты",
    "invoices": "Счета",
    "ai_chat": "AI Чат",
    "settings": "Настройки"
  }
}
```

### Sample: Uzbek (uz.json)
```json
{
  "onboarding": {
    "choose_language": "Tilni tanlang:",
    "enter_business_name": "Biznesingiz nomi nima?",
    "choose_business_type": "Biznes turi?",
    "type_shop": "Do'kon",
    "type_restaurant": "Restoran",
    "type_service": "Xizmat",
    "type_other": "Boshqa",
    "setup_complete": "Tayyor! Mana sizning boshqaruv panelingiz."
  },
  "menu": {
    "inventory": "Ombor",
    "new_sale": "Yangi sotuv",
    "customers": "Mijozlar",
    "reports": "Hisobotlar",
    "invoices": "Hisob-fakturalar",
    "ai_chat": "AI Chat",
    "settings": "Sozlamalar"
  }
}
```

## Translation Loader (i18n/loader.py)

```python
class I18n:
    def __init__(self):
        self.translations: dict[str, dict] = {}
        self._load_all()

    def _load_all(self):
        """Load all locale JSON files on startup."""
        locales_dir = Path(__file__).parent / "locales"
        for lang_file in locales_dir.glob("*.json"):
            lang = lang_file.stem  # "uz", "ru", "en"
            self.translations[lang] = json.loads(lang_file.read_text("utf-8"))

    def get(self, lang: str, key: str, **kwargs) -> str:
        """
        Get translation by dot-notation key.
        Example: i18n.get("en", "inventory.enter_name")
        Fallback: requested lang → ru → en → raw key
        """
        for try_lang in [lang, "ru", "en"]:
            result = self._resolve(try_lang, key)
            if result is not None:
                return result.format(**kwargs) if kwargs else result
        return key  # Return raw key as last resort

    def _resolve(self, lang: str, key: str) -> str | None:
        """Resolve dot-notation key in a locale dict."""
        data = self.translations.get(lang, {})
        for part in key.split("."):
            if isinstance(data, dict):
                data = data.get(part)
            else:
                return None
        return data if isinstance(data, str) else None
```

## I18n Middleware (bot/middlewares/i18n.py)

```python
class I18nMiddleware(BaseMiddleware):
    def __init__(self, i18n: I18n):
        self.i18n = i18n

    async def __call__(self, handler, event, data):
        business = data.get("business")
        lang = business.language if business else "ru"

        def _(key: str, **kwargs) -> str:
            return self.i18n.get(lang, key, **kwargs)

        data["_"] = _
        data["lang"] = lang
        return await handler(event, data)
```

## Usage in Handlers

```python
@router.message(F.text == "📦 Inventory")
async def inventory_menu(message: Message, _: Callable, **kwargs):
    await message.answer(
        _("inventory.title"),
        reply_markup=get_inventory_keyboard(_),
    )
```

## Language Switching

```python
@router.callback_query(F.data.startswith("lang:"))
async def change_language(callback: CallbackQuery, business, db, _):
    new_lang = callback.data.split(":")[1]  # "uz", "ru", or "en"
    business.language = new_lang
    await db.commit()
    # Invalidate Redis cache for this business
    await redis.delete(f"business:{business.owner_telegram_id}")
    # Respond in new language
    new_ = lambda key, **kw: i18n.get(new_lang, key, **kw)
    await callback.message.answer(
        new_("settings.language_changed"),
        reply_markup=get_main_menu_keyboard(new_),
    )
```
