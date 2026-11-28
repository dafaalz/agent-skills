# Frontend testing patterns and standards

Guidelines for architectural test distribution, realistic component interactions, network interception, visual regression, and accessibility verification.

## 1. Testing trophy and behavioral testing principles

Modern web suites follow the Testing Trophy model (Kent C. Dodds and Guillermo Rauch), deriving maximum confidence from integration tests over solitary unit mocks:

1. **Static analysis.** TypeScript, ESLint, and Biome catch syntax, type, and import errors early.
2. **Unit tests.** Pure formatters, math helpers, and algorithms with zero DOM or network dependencies.
3. **Integration and component tests.** Wide center of the trophy; mounts component trees in DOM, fires user events, and intercepts boundary HTTP calls.
4. **End-to-end tests.** Focused Tier 1 revenue and authentication journeys against staging environments.

### Testing behavior over implementation details

Treat components as black boxes. Inspecting internal state or child nesting causes false positives (state toggles while a z-index overlay blocks the click) and false negatives (switching local state to Zustand breaks state assertions despite identical UI). Query elements in priority order:

1. Accessible queries (`getByRole`, `getByLabelText`, `getByPlaceholderText`, `getByText`, `getByDisplayValue`).
2. Semantic queries (`getByAltText`, `getByTitle`).
3. Test IDs (`getByTestId`) strictly as last resort when semantic ARIA roles cannot apply.

## 2. Component testing with user-event over fireEvent

Prefer `@testing-library/user-event` over `fireEvent`. Synthetic `fireEvent.click` omits hover, pointer focus, and keyboard sequences, whereas `await user.type(...)` reproduces full focus, keydown, keypress, input, and keyup cycles:

```typescript
import { render, screen, waitForElementToBeRemoved } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, it, expect, beforeEach } from 'vitest';
import { http, HttpResponse } from 'msw';
import { UserDirectory } from './UserDirectory';
import { server } from '../mocks/node';

describe('UserDirectory Component', () => {
  beforeEach(() => server.resetHandlers());

  it('renders loading state, loaded users, and filters on typing', async () => {
    const user = userEvent.setup();
    render(<UserDirectory />);

    expect(screen.getByRole('status', { name: /loading users/i })).toBeInTheDocument();
    await waitForElementToBeRemoved(() => screen.queryByRole('status', { name: /loading users/i }));

    expect(screen.getByRole('listitem', { name: /alice smith/i })).toBeInTheDocument();
    server.use(
      http.get('/api/users', ({ request }) => {
        const q = new URL(request.url).searchParams.get('q');
        return HttpResponse.json(
          q === 'Bob' ? [{ id: 'usr-2', name: 'Bob Johnson', email: 'bob@example.com', role: 'Staff Engineer' }] : []
        );
      })
    );

    const searchInput = screen.getByRole('searchbox', { name: /filter users/i });
    await user.click(searchInput);
    await user.type(searchInput, 'Bob');

    expect(await screen.findByRole('listitem', { name: /bob johnson/i })).toBeInTheDocument();
    expect(screen.queryByRole('listitem', { name: /alice smith/i })).not.toBeInTheDocument();
  });
});
```

## 3. Network mocking with Mock Service Worker (MSW v2)

Avoid monkey-patching `global.fetch`, `jest.fn()`, or Axios internals, which skip request serialization and header checks. MSW v2 intercepts at the Service Worker / Node transport layer. Define handlers once and enforce `onUnhandledRequest: 'error'` so unmocked network requests fail fast:

```typescript
// src/mocks/handlers.ts
import { http, HttpResponse, delay } from 'msw';

export interface UserPayload { id: string; name: string; email: string; role: string; }

export const handlers = [
  http.get('/api/users', async () => {
    await delay(20);
    return HttpResponse.json<UserPayload[]>([
      { id: 'usr-1', name: 'Alice Smith', email: 'alice@example.com', role: 'Platform Architect' },
      { id: 'usr-2', name: 'Bob Johnson', email: 'bob@example.com', role: 'Staff Engineer' },
    ]);
  }),
  http.post('/api/users', async ({ request }) => {
    const body = (await request.json()) as Omit<UserPayload, 'id'>;
    if (!body.name || !body.email) {
      return HttpResponse.json({ message: 'Validation failed. Name and email are required.' }, { status: 422 });
    }
    return HttpResponse.json<UserPayload>({ id: 'usr-new', ...body }, { status: 201 });
  }),
];
```

Initialize the Node server and reset handlers between tests:

```typescript
// src/mocks/node.ts & src/test/setup.ts
import { setupServer } from 'msw/node';
import { beforeAll, afterEach, afterAll } from 'vitest';
import '@testing-library/jest-dom/vitest';
import { handlers } from './handlers';

export const server = setupServer(...handlers);

beforeAll(() => server.listen({ onUnhandledRequest: 'error' }));
afterEach(() => server.resetHandlers());
afterAll(() => server.close());
```

## 4. Playwright visual snapshot stabilization

Eliminate screenshot flakes using five controls (disable CSS animations, emulate `reducedMotion`, fix viewport dimensions, mask clocks and avatars, set `maxDiffPixelRatio: 0.01`):

```typescript
// tests/visual/dashboard.spec.ts
import { test, expect } from '@playwright/test';

test.describe('Dashboard Visual Regression', () => {
  test.beforeEach(async ({ page }) => {
    await page.emulateMedia({ reducedMotion: 'reduce' });
    await page.setViewportSize({ width: 1280, height: 800 });
  });

  test('matches baseline snapshot with masked dynamic regions', async ({ page }) => {
    await page.goto('/analytics/dashboard');
    await expect(page.getByRole('heading', { name: 'Analytics Overview' })).toBeVisible();

    await expect(page).toHaveScreenshot('dashboard-overview.png', {
      maxDiffPixelRatio: 0.01,
      threshold: 0.2,
      animations: 'disabled',
      mask: [page.getByTestId('live-clock'), page.getByTestId('user-avatar'), page.locator('.dynamic-relative-timestamp')],
      maskColor: '#2b2b2b',
    });

    await expect(page.getByTestId('revenue-metrics-card')).toHaveScreenshot('revenue-metric-card.png', {
      maxDiffPixels: 25,
      animations: 'disabled',
    });
  });
});
```

## 5. Automated accessibility testing with axe-core

Automated scanners detect roughly 30% to 50% of WCAG 2.2 Level A/AA defects (missing labels, invalid ARIA roles, low contrast); always pair them with manual keyboard navigation checks:

```typescript
// tests/a11y/checkout.spec.ts
import { test, expect } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';

test.describe('Checkout Accessibility Audits', () => {
  test('satisfies WCAG 2.2 AA on checkout and modal dialog', async ({ page }) => {
    await page.goto('/checkout');
    await expect(page.getByRole('heading', { name: 'Checkout' })).toBeVisible();

    const pageScan = await new AxeBuilder({ page })
      .withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'])
      .exclude('#third-party-payment-iframe')
      .analyze();
    expect(pageScan.violations).toEqual([]);

    await page.getByRole('button', { name: /view terms/i }).click();
    await expect(page.getByRole('dialog', { name: /terms of service/i })).toBeVisible();
    const dialogScan = await new AxeBuilder({ page }).include('div[role="dialog"]').analyze();
    expect(dialogScan.violations).toEqual([]);
  });
});
```

For component-level Vitest or Jest checks, audit rendered DOM trees with `jest-axe`:

```typescript
import { render } from '@testing-library/react';
import { axe, toHaveNoViolations } from 'jest-axe';
import { expect, it } from 'vitest';
import { PrimaryButton } from './PrimaryButton';

expect.extend(toHaveNoViolations);

it('renders primary button without axe violations', async () => {
  const { container } = render(<PrimaryButton aria-label="Submit Order">Submit Order</PrimaryButton>);
  expect(await axe(container)).toHaveNoViolations();
});
```
