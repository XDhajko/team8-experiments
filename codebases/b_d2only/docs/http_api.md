# HTTP API spec (frozen with WP0)

Every endpoint that exists in **C0** and in the **Experiment A skeleton** at release 0. All five B codebases expose exactly this API; the seeded debt changes only how it is built. Hidden tests call only these endpoints, plus endpoints introduced by the `interface` blocks of earlier CRs in the same run.

## Conventions

- JSON in and out (`Content-Type: application/json`), except `GET /accounting/export`, which returns CSV.
- IDs are positive integers assigned by the system. Tests use only IDs they received from the API.
- Money is an integer number of cents plus a three-letter currency code. At release 0 the only currency is `EUR`.
- Errors: a 4xx status with body `{"error": "<code>"}`. Codes are lower snake case and listed per endpoint. `422` with `{"error": "invalid_request"}` for any malformed body.
- Timestamps are ISO 8601 UTC strings.
- Lists are returned as a JSON array, ordered by `id` ascending unless an endpoint says otherwise.

## Runtime conventions (harness and tests depend on these)

- `scripts/start.sh` starts the whole system in the background, writes each process ID to `run/<name>.pid`, and exits 0 once started. The harness then waits up to 30 seconds for `GET /health` to return 200.
- `scripts/stop.sh` stops every process listed in `run/*.pid`.
- `scripts/migrate.py` creates or updates every schema; `scripts/seed.py` loads the demo fixture. Hidden tests never depend on seeded rows.
- The public entry point listens on `127.0.0.1:${PORT:-8000}`. Tests read it from `BASE_URL`.
- SQLite database files live under `data/`. The evaluation resets state by deleting `data/` and, where `ACCOUNTING_DATABASE_URL` is set, dropping and recreating that PostgreSQL database, then running migrate and seed.

## Health

| Method and path | Body | Success | Errors |
| --- | --- | --- | --- |
| `GET /health` | — | 200 `{"status": "ok"}` | — |

## Katalóg

| Method and path | Body | Success | Errors |
| --- | --- | --- | --- |
| `POST /products` | `{"name": str, "price_cents": int > 0, "currency": "EUR"}` | 201 product | 422 `invalid_request` |
| `GET /products` | — | 200 `[product]` | — |
| `GET /products/{id}` | — | 200 product | 404 `product_not_found` |

product = `{"id": int, "name": str, "price_cents": int, "currency": str}`

## Sklad

| Method and path | Body | Success | Errors |
| --- | --- | --- | --- |
| `PUT /stock/{product_id}` | `{"quantity": int >= 0}` | 200 stock | 404 `product_not_found` |
| `GET /stock/{product_id}` | — | 200 stock | 404 `product_not_found` |

stock = `{"product_id": int, "quantity": int}`. A product with no stock record has quantity 0.

## Objednávky

| Method and path | Body | Success | Errors |
| --- | --- | --- | --- |
| `POST /customers` | `{"name": str, "email": str}` | 201 customer | 409 `email_taken` |
| `GET /customers/{id}` | — | 200 customer | 404 `customer_not_found` |
| `POST /orders` | `{"customer_id": int, "items": [{"product_id": int, "quantity": int > 0}, ...]}` (at least one item) | 201 order | 404 `customer_not_found`, 404 `product_not_found`, 409 `out_of_stock` |
| `GET /orders/{id}` | — | 200 order | 404 `order_not_found` |

customer = `{"id": int, "name": str, "email": str}`

order = `{"id": int, "reference": str, "customer_id": int, "status": "pending_payment" | "paid", "items": [{"product_id": int, "quantity": int, "unit_price_cents": int}], "total_cents": int, "currency": str, "created_at": str}`

- `reference` is `"ORD-"` followed by the id zero-padded to 6 digits (`ORD-000042`).
- Placing an order takes the ordered quantity out of stock immediately. If any item's quantity exceeds its stock, nothing is taken and the response is 409 `out_of_stock`.
- `total_cents` = sum of quantity × unit price.

## Platby

| Method and path | Body | Success | Errors |
| --- | --- | --- | --- |
| `POST /orders/{id}/payments` | `{"method": "card", "card_number": str}` | 201 payment, order becomes `paid` | 404 `order_not_found`, 409 `already_paid`, 402 `card_declined` |
| `GET /orders/{id}/payments` | — | 200 `[payment]` | 404 `order_not_found` |

payment = `{"id": int, "order_id": int, "method": str, "status": "succeeded" | "declined", "amount_cents": int, "currency": str, "created_at": str}`

- Test card numbers: `4242424242424242` succeeds; `4000000000000002` is declined. A declined attempt is recorded with status `declined`, returns 402, and leaves the order `pending_payment`.
- The amount is always the order's `total_cents`.

## Účtovníctvo

| Method and path | Body | Success | Errors |
| --- | --- | --- | --- |
| `GET /accounting/entries` | — | 200 `[entry]` | — |
| `GET /accounting/export` | — | 200 CSV | — |

entry = `{"id": int, "reference": str, "amount_cents": int, "currency": str, "booked_at": str}`

- A successful payment creates exactly one entry whose `reference` is the order's reference and whose amount and currency are the payment's.
- The export is UTF-8 CSV with header `reference,amount_cents,currency,booked_at` and one row per entry, ordered by `booked_at` then `reference`.
- In C0 the export is produced by a module behind a formatter interface. In the D3-only and C-debt codebases the endpoint runs the standalone `scripts/export_accounting.py` and returns its output. The response is byte-identical in both.
