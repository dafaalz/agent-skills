# Backend testing patterns and infrastructure standards

Architectural standards for test doubles, ephemeral containerized dependencies, database cleanup strategies, consumer-driven contracts, and property-based API fuzzing.

## 1. Test double taxonomy (Fowler and Meszaros)

Using the exact replacement pattern from Gerard Meszaros and Martin Fowler prevents over-coupling to internal implementation details:

| Double type | Definition | Verification style | Typical backend use case |
| :--- | :--- | :--- | :--- |
| **Dummy** | Passed solely to satisfy parameter signatures; never invoked | None | Empty configuration objects or unused auth contexts |
| **Stub** | Returns canned responses; ignores unexpected calls | State | Fixed exchange rates from an external converter |
| **Spy** | Stub that records call counts, arguments, and invocation order | State and indirect output | Checking an email dispatcher target address |
| **Mock** | Pre-programmed behavioral expectations verified directly | Behavior | Asserting an event publisher ran once with exact payloads |
| **Fake** | Working implementation with non-production shortcuts | State | In-memory hash-map repository or simulated clock |

### Classical (Detroit) vs mockist (London) verification

* **Classical (Detroit, state-based).** Tests real domain entities collaborating together, stubbing only out-of-process boundaries (third-party HTTP gateways). Tests stay resilient when internal methods refactor.
* **London (mockist, interaction-based).** Mocks all immediate collaborators outside-in and verifies call counts and arguments, which breaks when internal call graphs change.

Favor Classical verification for domain logic; restrict Fakes and Stubs to outbound port interfaces.

## 2. Testcontainers PostgreSQL setup with tmpfs and singleton reuse

Swapping PostgreSQL for SQLite or H2 produces false positives because emulators lack JSONB operators, row locks (`FOR UPDATE SKIP LOCKED`), and Postgres sequences. Run real Postgres inside ephemeral containers via Testcontainers with a process-wide singleton container and container-internal tmpfs (inside Docker Desktop, OrbStack, or Colima Linux VMs on macOS, or container tmpfs on Linux; never attempt host-side `tmpfs` mounts on Darwin):

```typescript
import { GenericContainer, StartedTestContainer } from "testcontainers";
import { Pool } from "pg";

export class PostgresTestEnvironment {
  private static instance: PostgresTestEnvironment;
  private container: StartedTestContainer | null = null;
  private pool: Pool | null = null;
  private constructor() {}

  public static getInstance(): PostgresTestEnvironment {
    if (!PostgresTestEnvironment.instance) {
      PostgresTestEnvironment.instance = new PostgresTestEnvironment();
    }
    return PostgresTestEnvironment.instance;
  }

  public async start(): Promise<void> {
    if (this.container) return;
    this.container = await new GenericContainer("postgres:16-alpine")
      .withEnvironment({ POSTGRES_USER: "test_user", POSTGRES_PASSWORD: "test_password", POSTGRES_DB: "test_database" })
      .withExposedPorts(5432)
      .withTmpfs({ "/var/lib/postgresql/data": "rw" })
      .start();

    this.pool = new Pool({
      host: this.container.getHost(),
      port: this.container.getMappedPort(5432),
      user: "test_user",
      password: "test_password",
      database: "test_database",
      max: 10,
    });
    await this.runMigrations();
  }

  private async runMigrations(): Promise<void> {
    if (!this.pool) throw new Error("Connection pool not initialized.");
    await this.pool.query(`
      CREATE TABLE IF NOT EXISTS accounts (
        id UUID PRIMARY KEY, balance_cents BIGINT NOT NULL CHECK (balance_cents >= 0),
        version INT NOT NULL DEFAULT 1, created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
      );
      CREATE TABLE IF NOT EXISTS idempotency_keys (
        key VARCHAR(255) PRIMARY KEY, locked_until TIMESTAMPTZ NOT NULL,
        response_code INT, response_body JSONB
      );`);
  }

  public getPool(): Pool {
    if (!this.pool) throw new Error("PostgreSQL test container has not started.");
    return this.pool;
  }

  public async stop(): Promise<void> {
    if (this.pool) { await this.pool.end(); this.pool = null; }
    if (this.container) { await this.container.stop(); this.container = null; }
  }
}
```

## 3. Database cleanup strategies (cascading truncation vs transaction rollback)

Shared containers isolate tests with one of two mechanisms:

1. **Transaction rollback.** Opens `BEGIN` per test and runs `ROLLBACK` on teardown. Fast, but breaks background jobs using separate connections, nested commits, savepoints, and multi-connection lock tests.
2. **Cascading truncation.** Commits real transactions, then discovers public tables (excluding `schema_migrations`) and runs `TRUNCATE ... RESTART IDENTITY CASCADE`. Supports background workers and concurrent requests under 10 ms per test on container tmpfs:

```typescript
import { Pool } from "pg";

export async function truncateAllTables(pool: Pool): Promise<void> {
  const { rows } = await pool.query<{ tablename: string }>(
    `SELECT tablename FROM pg_tables WHERE schemaname = 'public' AND tablename != 'schema_migrations';`
  );
  if (rows.length === 0) return;
  const tableList = rows.map((r) => `"${r.tablename}"`).join(", ");
  await pool.query(`TRUNCATE TABLE ${tableList} RESTART IDENTITY CASCADE;`);
}
```

## 4. Consumer-driven contract testing with Pact

Consumer services record expected HTTP requests and response shapes into a Pact contract JSON file, which provider pipelines replay without spinning up all microservices together:

```typescript
import { PactV3, MatchersV3 } from "@pact-foundation/pact";
import path from "node:path";

const provider = new PactV3({
  consumer: "OrderService",
  provider: "InventoryService",
  dir: path.resolve(process.cwd(), "pacts"),
});

describe("Inventory Service Contract Verification", () => {
  it("validates reservation endpoint contract", async () => {
    provider
      .given("item sku-99 is available in inventory with quantity 10")
      .uponReceiving("a request to reserve inventory for an order")
      .withRequest({
        method: "POST",
        path: "/api/v1/reservations",
        headers: { "Content-Type": "application/json" },
        body: { sku: "sku-99", quantity: 3 },
      })
      .willRespondWith({
        status: 201,
        headers: { "Content-Type": "application/json" },
        body: {
          reservationId: MatchersV3.uuid("b3d683a2-192a-4648-936b-592f15309320"),
          sku: MatchersV3.equal("sku-99"),
          reservedQuantity: MatchersV3.integer(3),
          status: MatchersV3.regex(/^(PENDING|CONFIRMED)$/, "CONFIRMED"),
        },
      });

    await provider.executeTest(async (mockServer) => {
      const response = await fetch(`${mockServer.url}/api/v1/reservations`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ sku: "sku-99", quantity: 3 }),
      });
      const body = await response.json();
      expect(response.status).toBe(201);
      expect(body.sku).toBe("sku-99");
      expect(body.reservedQuantity).toBe(3);
    });
  });
});
```

## 5. Property-based testing and API fuzzing with Schemathesis

Schemathesis parses OpenAPI schemas and generates Hypothesis edge-case payloads to catch unhandled 500 crashes and specification drift:

```python
import schemathesis
from schemathesis import Case

schema = schemathesis.from_uri("http://127.0.0.1:8000/openapi.json")

@schema.parametrize()
def test_api_conformance(case: Case):
    response = case.call()
    case.validate_response(
        response,
        checks=(
            schemathesis.checks.not_a_server_error,
            schemathesis.checks.status_code_conformance,
            schemathesis.checks.content_type_conformance,
            schemathesis.checks.response_schema_conformance,
        ),
    )
```

Run quick CLI conformance fuzzing in CI to assert zero unhandled 500s, declared status codes, and valid OpenAPI payloads:

```bash
schemathesis run http://127.0.0.1:8000/openapi.json --checks all --workers 4 --hypothesis-max-examples 100
```
