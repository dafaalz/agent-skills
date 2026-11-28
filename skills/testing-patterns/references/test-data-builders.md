# Test data management and fluent builders

Architectural standards for test data creation, Google DAMP principles, fluent builders, sensible defaults, synthetic generation, and multi-tenant sequence isolation.

## 1. DAMP principle and builder architecture

Select an isolation-safe fixture strategy over shared brittle state:

1. **Raw fixtures (static JSON, YAML, or SQL dumps).** Obscures which attribute triggers a failure and breaks across dozens of files during schema migrations.
2. **Object Mother.** Static factory helpers suffer combinatorial explosion (`createActivePremiumUserWithOverdueBalance()`).
3. **Test Data Builder.** Provides valid domain defaults plus fluent chainable overrides.

Follow Google DAMP (Descriptive And Meaningful Phrases) over strict DRY in test code. Keep outcome-driving fields visible in the test body, hide boilerplate in builder defaults, and avoid sending readers to external fixture files.

## 2. Fluent test data builder implementation

Every builder constructs a complete valid entity on bare `build()`, exposes `with*` and state helpers (`paid()`), and optionally implements `persist(pool)`:

```typescript
import { randomUUID } from "node:crypto";
import { Pool } from "pg";

export enum OrderStatus { PENDING = "PENDING", PAID = "PAID", SHIPPED = "SHIPPED", CANCELLED = "CANCELLED" }

export interface OrderLineItem { id: string; sku: string; unitPriceCents: number; quantity: number; }

export interface Order {
  id: string; tenantId: string; customerId: string; status: OrderStatus;
  items: OrderLineItem[]; totalAmountCents: number; createdAt: Date;
}

export class OrderBuilder {
  private id: string = randomUUID();
  private tenantId: string = "tenant-" + randomUUID().slice(0, 8);
  private customerId: string = "cust-" + randomUUID().slice(0, 8);
  private status: OrderStatus = OrderStatus.PENDING;
  private items: OrderLineItem[] = [{ id: randomUUID(), sku: "SKU-DEFAULT-01", unitPriceCents: 2500, quantity: 1 }];
  private createdAt: Date = new Date("2026-01-15T10:00:00Z");

  public withId(id: string): this { this.id = id; return this; }
  public withTenantId(tenantId: string): this { this.tenantId = tenantId; return this; }
  public withCustomerId(customerId: string): this { this.customerId = customerId; return this; }
  public withStatus(status: OrderStatus): this { this.status = status; return this; }
  public paid(): this { this.status = OrderStatus.PAID; return this; }
  public cancelled(): this { this.status = OrderStatus.CANCELLED; return this; }
  public withItems(items: OrderLineItem[]): this { this.items = items; return this; }

  public addItem(item: Partial<OrderLineItem>): this {
    this.items.push({
      id: item.id || randomUUID(),
      sku: item.sku || "SKU-EXTRA",
      unitPriceCents: item.unitPriceCents ?? 1000,
      quantity: item.quantity ?? 1,
    });
    return this;
  }

  public build(): Order {
    const totalAmountCents = this.items.reduce((sum, item) => sum + item.unitPriceCents * item.quantity, 0);
    return {
      id: this.id, tenantId: this.tenantId, customerId: this.customerId,
      status: this.status, items: this.items, totalAmountCents, createdAt: this.createdAt,
    };
  }

  public async persist(pool: Pool): Promise<Order> {
    const order = this.build();
    await pool.query(
      `INSERT INTO orders (id, tenant_id, customer_id, status, total_amount_cents, created_at) VALUES ($1, $2, $3, $4, $5, $6);`,
      [order.id, order.tenantId, order.customerId, order.status, order.totalAmountCents, order.createdAt]
    );
    for (const item of order.items) {
      await pool.query(
        `INSERT INTO order_items (id, order_id, sku, unit_price_cents, quantity) VALUES ($1, $2, $3, $4, $5);`,
        [item.id, order.id, item.sku, item.unitPriceCents, item.quantity]
      );
    }
    return order;
  }
}
```

Express only scenario-relevant fields in each test spec:

```typescript
const paidOrder = new OrderBuilder().paid().build();
const result = await processOrderCancellation(paidOrder);
expect(result.refundIssued).toBe(true);

const emptyOrder = new OrderBuilder().withItems([]).build();
expect(() => validateOrder(emptyOrder)).toThrow('Order must contain at least one item');
```

## 3. Sensible defaults and synthetic data generation

Enforce three invariants across defaults to keep parallel runs collision-free:

1. **Unique identifiers.** Use v4 UUIDs or monotonic sequences rather than hardcoded IDs (`1`, `id-test`).
2. **Valid relational formats.** Use valid synthetic domains (`example.internal`), E.164 phones, and ISO timestamps.
3. **Reasonable bounds.** Choose positive balances and item counts satisfying DB check constraints.

Pair builders with `@faker-js/faker` for varied valid defaults:

```typescript
import { faker } from "@faker-js/faker";

export class UserProfileBuilder {
  private id: string = faker.string.uuid();
  private email: string = faker.internet.email({ provider: "example.internal" });
  private fullName: string = faker.person.fullName();
  private bio: string = faker.lorem.paragraph();
  private signupDate: Date = faker.date.recent({ days: 30 });

  public withEmail(email: string): this { this.email = email; return this; }
  public withBio(bio: string): this { this.bio = bio; return this; }
  public build() {
    return { id: this.id, email: this.email, fullName: this.fullName, bio: this.bio, signupDate: this.signupDate };
  }
}
```

## 4. Multi-tenant and sequence isolation

Avoid shared tenant IDs across parallel tests. Generate collision-free invoice or order prefixes with `SequenceGenerator` and bind entities to isolated `TenantContext` partitions:

```typescript
import { randomUUID } from "node:crypto";

export class SequenceGenerator {
  private static counters = new Map<string, number>();
  public static next(prefix: string): string {
    const current = (this.counters.get(prefix) || 0) + 1;
    this.counters.set(prefix, current);
    return prefix + "-" + String(current).padStart(6, "0");
  }
  public static reset(): void { this.counters.clear(); }
}

export class TenantContext {
  public readonly tenantId: string;
  constructor() { this.tenantId = "tenant-" + randomUUID(); }
  public createOrderBuilder(): OrderBuilder { return new OrderBuilder().withTenantId(this.tenantId); }
}
```

Assert PostgreSQL Row-Level Security blocks cross-tenant reads:

```typescript
it("prevents cross-tenant data leaks under PostgreSQL Row-Level Security", async () => {
  const tenantA = new TenantContext();
  const tenantB = new TenantContext();
  const orderA = await tenantA.createOrderBuilder().persist(pool);

  const clientB = await pool.connect();
  try {
    await clientB.query("SET LOCAL app.current_tenant_id = $1;", [tenantB.tenantId]);
    const result = await clientB.query("SELECT * FROM orders WHERE id = $1;", [orderA.id]);
    expect(result.rows.length).toBe(0);
  } finally {
    clientB.release();
  }
});
```
