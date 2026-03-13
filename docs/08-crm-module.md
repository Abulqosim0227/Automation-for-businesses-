> **RULES — READ BEFORE EVERY FILE**
> 1. Never write code without asking permission first. Explain what you will write and why before writing it.
> 2. After writing code, explain it, then ask permission before moving to the next function/file.
> 3. State which file you are starting with before touching it.
> 4. Code must be: clean, fast, understandable. No unnecessary comments. No emojis. No bloat.
> 5. Shorter and cleaner is better than longer. Every line must earn its place.
> 6. Top priority: privacy and security. Users' data depends on us.
> 7. Check your own code after writing it. Alert on any concerns.
> 8. Never skip or forget these rules.

# 08 — CRM Module

## Overview
Customer relationship management built into the Telegram bot. Tracks customer visits, spending history, loyalty points, and provides automated follow-up reminders for inactive customers.

## Architecture Decisions
- **Soft-delete on customers**: `is_active` flag — deactivated customers keep their history
- **Denormalized counters + triggers**: `total_spent` and `visit_count` on customers table, maintained by PostgreSQL triggers on transactions. Computed queries used for verification.
- **Loyalty points**: Separate from spending — earned on sales, redeemed manually by business owner
- **Follow-up automation**: APScheduler weekly job identifies customers not seen in 30 days

## Customer Data Model

```
customers
├── id (UUID)
├── business_id (UUID, FK)      # Multi-tenant isolation
├── name (VARCHAR 255)
├── phone (VARCHAR 20)           # For contact/search
├── telegram_id (BIGINT)         # For sending messages directly
├── notes (TEXT)                  # Free-form notes from business owner
├── total_spent (DECIMAL 15,2)   # Trigger-maintained cache
├── visit_count (INTEGER)        # Trigger-maintained cache
├── last_visit_at (TIMESTAMPTZ)  # Trigger-maintained
├── loyalty_points (INTEGER)     # Manual add/redeem
├── is_active (BOOLEAN)          # Soft-delete
├── created_at (TIMESTAMPTZ)
└── updated_at (TIMESTAMPTZ)
```

## Telegram Bot Flows

### Add Customer
```
👥 Customers → [Add Customer]
  → "Customer name?" (FSM: waiting_name)
  → "Phone number? (or /skip)" (FSM: waiting_phone)
  → "Saved! Customer: Ahmad, Phone: +998901234567"
```

### Search Customers
```
👥 Customers → [Search]
  → "Enter name or phone number"
  → Results as inline keyboard buttons
  → Tap customer → detail view
```

### Customer Detail View
```
👤 Ahmad Karimov
📞 +998 90 123 45 67
💰 Total spent: 1,250,000 UZS
🔄 Visits: 23
📅 Last visit: Feb 20, 2026
⭐ Loyalty points: 150

[View History] [Add Points] [Remove Points] [Edit] [Deactivate]
```

### View Transaction History
```
[View History] →
📋 Recent transactions for Ahmad:

1. Feb 20 — 85,000 UZS (cash) — Chicken Plov x2, Coca-Cola x3
2. Feb 15 — 120,000 UZS (payme) — Lagman x1, Somsa x5
3. Feb 10 — 45,000 UZS (card) — Tea x2, Bread x1
...
[Next Page →]
```

### Loyalty Points
```
[Add Points] →
  "How many points to add?"
  → User enters number
  → "Added 50 points. Ahmad now has 200 points."

[Remove Points] →
  "How many points to redeem?"
  → User enters number
  → Check: points available >= requested
  → "Redeemed 100 points. Ahmad now has 100 points."
```

## Customer Service Layer

```python
class CustomerService(BaseCRUD[Customer, CustomerCreate, CustomerUpdate]):
    async def search(self, db, business_id, query, offset=0, limit=20):
        """Search customers by name or phone."""
        # ILIKE search on name and phone columns

    async def get_with_stats(self, db, business_id, customer_id):
        """Get customer with computed stats (verified against triggers)."""
        # Returns customer + SUM(transactions.total_amount) + COUNT(transactions)

    async def get_inactive(self, db, business_id, days=30):
        """Find customers not seen in N days."""
        # WHERE last_visit_at < now() - interval 'N days'
        # OR last_visit_at IS NULL AND created_at < now() - interval 'N days'

    async def get_top_customers(self, db, business_id, limit=10):
        """Top customers by spending."""
        # ORDER BY total_spent DESC

    async def add_loyalty_points(self, db, business_id, customer_id, points):
        """Add loyalty points."""
        # Validate points > 0, update customer

    async def redeem_loyalty_points(self, db, business_id, customer_id, points):
        """Redeem loyalty points. Raises if insufficient."""
        # Check current points >= requested, then subtract
```

## Automated Follow-ups

APScheduler job runs every Monday at 10:00 Tashkent time:

```python
async def customer_followup():
    """Notify owners about customers not seen in 30 days."""
    async with async_session() as db:
        businesses = await get_active_businesses(db)
        for biz in businesses:
            inactive = await customer_service.get_inactive(db, biz.id, days=30)
            if not inactive:
                continue
            message = format_followup_message(inactive, biz.language)
            await bot.send_message(biz.owner_telegram_id, message)
```

Follow-up message format:
```
👋 Customer Follow-up Reminder

These customers haven't visited in 30+ days:

1. Ahmad Karimov — last visit: Jan 15 (38 days ago)
   💰 Total spent: 1,250,000 UZS | 📞 +998901234567

2. Olga Petrova — last visit: Jan 20 (33 days ago)
   💰 Total spent: 890,000 UZS | 📞 +998931234567

Consider reaching out to bring them back!
```

## Edge Cases
- Customer with same name: differentiated by phone number in search results
- Customer without phone or telegram_id: still tracked, just can't receive direct messages
- Deleting a customer with transactions: soft-delete only — transactions remain, customer shows as "(deactivated)"
- Loyalty points overflow: integer type supports up to 2 billion — sufficient
- Concurrent loyalty point operations: use `SELECT ... FOR UPDATE` to prevent race conditions
