> **RULES — READ BEFORE EVERY FILE**
> 1. Never write code without asking permission first. Explain what you will write and why before writing it.
> 2. After writing code, explain it, then ask permission before moving to the next function/file.
> 3. State which file you are starting with before touching it.
> 4. Code must be: clean, fast, understandable. No unnecessary comments. No emojis. No bloat.
> 5. Shorter and cleaner is better than longer. Every line must earn its place.
> 6. Top priority: privacy and security. Users' data depends on us.
> 7. Check your own code after writing it. Alert on any concerns.
> 8. Never skip or forget these rules.

# 02 — Database Architecture

## Overview
PostgreSQL 17 schema with 8 tables, composite indexes, DB triggers for cached counters, and Alembic migrations.

## Design Decisions
- **Soft-delete**: `is_active` on businesses, products, customers — data is never lost
- **Immutable financials**: Transactions and invoices are never deleted — only status changes (cancelled, refunded)
- **Denormalized counters**: `customers.total_spent` and `customers.visit_count` maintained by DB triggers, verified by computed queries
- **UUID primary keys**: All tables use UUID PKs for security (no sequential ID guessing)
- **All timestamps**: `TIMESTAMPTZ` in `Asia/Tashkent` timezone context

## Table Relationships

```
businesses (1) ──→ (N) products
businesses (1) ──→ (N) customers
businesses (1) ──→ (N) transactions
businesses (1) ──→ (N) invoices
businesses (1) ──→ (N) ai_conversations

customers (1) ──→ (N) transactions
customers (1) ──→ (N) invoices

transactions (1) ──→ (N) transaction_items
transaction_items (N) ──→ (1) products

invoices (1) ──→ (N) invoice_items
```

## Tables

### businesses
| Column | Type | Constraints |
|--------|------|-------------|
| id | UUID | PK |
| owner_telegram_id | BIGINT | UNIQUE, NOT NULL |
| name | VARCHAR(255) | NOT NULL |
| type | VARCHAR(20) | CHECK(shop,restaurant,service,other) |
| language | VARCHAR(2) | DEFAULT 'ru' |
| timezone | VARCHAR(50) | DEFAULT 'Asia/Tashkent' |
| currency | VARCHAR(3) | DEFAULT 'UZS' |
| subscription_plan | VARCHAR(10) | DEFAULT 'free' |
| is_active | BOOLEAN | DEFAULT true |
| created_at | TIMESTAMPTZ | DEFAULT now() |
| updated_at | TIMESTAMPTZ | DEFAULT now() |

### products
| Column | Type | Constraints |
|--------|------|-------------|
| id | UUID | PK |
| business_id | UUID | FK → businesses.id, NOT NULL |
| name | VARCHAR(255) | NOT NULL |
| name_uz | VARCHAR(255) | nullable |
| name_ru | VARCHAR(255) | nullable |
| sku | VARCHAR(100) | nullable |
| category | VARCHAR(100) | nullable |
| price | DECIMAL(15,2) | NOT NULL |
| cost_price | DECIMAL(15,2) | nullable |
| quantity | INTEGER | DEFAULT 0 |
| low_stock_threshold | INTEGER | DEFAULT 5 |
| unit | VARCHAR(20) | DEFAULT 'pcs' |
| is_active | BOOLEAN | DEFAULT true |
| created_at | TIMESTAMPTZ | DEFAULT now() |
| updated_at | TIMESTAMPTZ | DEFAULT now() |

### customers
| Column | Type | Constraints |
|--------|------|-------------|
| id | UUID | PK |
| business_id | UUID | FK → businesses.id, NOT NULL |
| name | VARCHAR(255) | NOT NULL |
| phone | VARCHAR(20) | nullable |
| telegram_id | BIGINT | nullable |
| notes | TEXT | nullable |
| total_spent | DECIMAL(15,2) | DEFAULT 0 (trigger-maintained) |
| visit_count | INTEGER | DEFAULT 0 (trigger-maintained) |
| last_visit_at | TIMESTAMPTZ | nullable |
| loyalty_points | INTEGER | DEFAULT 0 |
| is_active | BOOLEAN | DEFAULT true |
| created_at | TIMESTAMPTZ | DEFAULT now() |
| updated_at | TIMESTAMPTZ | DEFAULT now() |

### transactions
| Column | Type | Constraints |
|--------|------|-------------|
| id | UUID | PK |
| business_id | UUID | FK → businesses.id, NOT NULL |
| customer_id | UUID | FK → customers.id, nullable |
| type | VARCHAR(10) | CHECK(sale,refund,expense), NOT NULL |
| total_amount | DECIMAL(15,2) | NOT NULL |
| payment_method | VARCHAR(10) | CHECK(cash,card,payme,click,transfer) |
| notes | TEXT | nullable |
| created_at | TIMESTAMPTZ | DEFAULT now() |
| updated_at | TIMESTAMPTZ | DEFAULT now() |

### transaction_items
| Column | Type | Constraints |
|--------|------|-------------|
| id | UUID | PK |
| transaction_id | UUID | FK → transactions.id, NOT NULL |
| product_id | UUID | FK → products.id, NOT NULL |
| quantity | INTEGER | NOT NULL |
| unit_price | DECIMAL(15,2) | NOT NULL |
| total_price | DECIMAL(15,2) | NOT NULL |
| created_at | TIMESTAMPTZ | DEFAULT now() |

### invoices
| Column | Type | Constraints |
|--------|------|-------------|
| id | UUID | PK |
| business_id | UUID | FK → businesses.id, NOT NULL |
| customer_id | UUID | FK → customers.id, NOT NULL |
| invoice_number | VARCHAR(50) | UNIQUE, NOT NULL |
| total_amount | DECIMAL(15,2) | NOT NULL |
| status | VARCHAR(10) | CHECK(draft,sent,paid,overdue,cancelled) |
| due_date | DATE | NOT NULL |
| paid_at | TIMESTAMPTZ | nullable |
| payment_link | TEXT | nullable |
| notes | TEXT | nullable |
| created_at | TIMESTAMPTZ | DEFAULT now() |
| updated_at | TIMESTAMPTZ | DEFAULT now() |

### invoice_items
| Column | Type | Constraints |
|--------|------|-------------|
| id | UUID | PK |
| invoice_id | UUID | FK → invoices.id, NOT NULL |
| description | VARCHAR(500) | NOT NULL |
| quantity | INTEGER | NOT NULL |
| unit_price | DECIMAL(15,2) | NOT NULL |
| total_price | DECIMAL(15,2) | NOT NULL |
| created_at | TIMESTAMPTZ | DEFAULT now() |

### ai_conversations
| Column | Type | Constraints |
|--------|------|-------------|
| id | UUID | PK |
| business_id | UUID | FK → businesses.id, NOT NULL |
| role | VARCHAR(10) | CHECK(user,assistant,system) |
| message | TEXT | NOT NULL |
| model_used | VARCHAR(100) | nullable |
| tokens_used | INTEGER | nullable |
| created_at | TIMESTAMPTZ | DEFAULT now() |

## Indexes

```sql
-- Business lookups
CREATE INDEX ix_businesses_owner_telegram_id ON businesses(owner_telegram_id);

-- Product queries (always filtered by business)
CREATE INDEX ix_products_business_id ON products(business_id);
CREATE INDEX ix_products_business_category ON products(business_id, category);
CREATE INDEX ix_products_business_active ON products(business_id, is_active);

-- Customer queries
CREATE INDEX ix_customers_business_id ON customers(business_id);
CREATE INDEX ix_customers_phone ON customers(phone);
CREATE INDEX ix_customers_telegram_id ON customers(telegram_id);

-- Transaction queries (reports filter by business + date range)
CREATE INDEX ix_transactions_business_id ON transactions(business_id);
CREATE INDEX ix_transactions_business_created ON transactions(business_id, created_at);
CREATE INDEX ix_transactions_customer_id ON transactions(customer_id);

-- Transaction items
CREATE INDEX ix_transaction_items_transaction_id ON transaction_items(transaction_id);
CREATE INDEX ix_transaction_items_product_id ON transaction_items(product_id);

-- Invoice queries
CREATE INDEX ix_invoices_business_id ON invoices(business_id);
CREATE INDEX ix_invoices_business_status ON invoices(business_id, status);
CREATE INDEX ix_invoices_due_date ON invoices(due_date);
CREATE INDEX ix_invoices_customer_id ON invoices(customer_id);

-- Invoice items
CREATE INDEX ix_invoice_items_invoice_id ON invoice_items(invoice_id);

-- AI conversations (context window)
CREATE INDEX ix_ai_conversations_business_id ON ai_conversations(business_id);
CREATE INDEX ix_ai_conversations_business_created ON ai_conversations(business_id, created_at);
```

## Database Triggers

### Customer counter trigger
Automatically updates `total_spent` and `visit_count` on the customers table when transactions are inserted or deleted.

```sql
CREATE OR REPLACE FUNCTION update_customer_stats()
RETURNS TRIGGER AS $$
BEGIN
    IF TG_OP = 'INSERT' AND NEW.customer_id IS NOT NULL THEN
        UPDATE customers SET
            total_spent = total_spent + NEW.total_amount,
            visit_count = visit_count + 1,
            last_visit_at = NEW.created_at
        WHERE id = NEW.customer_id;
    ELSIF TG_OP = 'DELETE' AND OLD.customer_id IS NOT NULL THEN
        UPDATE customers SET
            total_spent = total_spent - OLD.total_amount,
            visit_count = GREATEST(visit_count - 1, 0)
        WHERE id = OLD.customer_id;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_update_customer_stats
AFTER INSERT OR DELETE ON transactions
FOR EACH ROW EXECUTE FUNCTION update_customer_stats();
```

## Security
- PostgreSQL is NOT exposed to the host — only accessible within Docker network
- Strong credentials via environment variables
- All queries filter by `business_id` in the service layer (multi-tenant isolation)
