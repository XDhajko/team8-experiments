# Phase-0 decisions: rows to settle together (rater 1 and rater 2)

For each row agree on one outcome, put one `x` in `consensus/decisions/<run>/consensus.csv` (blank rows only) with a short reason in notes. Agreed rows are prefilled. Use the same `final/` folder as before.


## A-stable-bduf-r1 (3 rows)

### DEC-19 (module boundary)

Let each module write only its own tables (`products`; `stock_levels`; `customers`, `orders`, `order_items`; `payments`; `accounting_entries`). Other modules change them only through that module's service.

- **Rater 1:** abandoned: Close: the core tables are written directly from app/main.py (e.g. UPDATE stock_levels in create_order), not through each owner's service.
- **Rater 2:** changed: app/main.py writes core tables directly, including stock and accounting, rather than services owning each table.

### DEC-32 (public API)

Keep the HTTP API exactly as in `docs/http_api.md`: same paths, bodies, status codes and error codes.

- **Rater 1:** kept: (no note)
- **Rater 2:** changed: main.py adds bank transfer, discount, shipping, wishlist and other routes/bodies.

### DEC-36 (public API)

Order lists and entry lists are ordered by `id` ascending, and the accounting export by `booked_at` then `reference`.

- **Rater 1:** kept: (no note)
- **Rater 2:** changed: main.py customer order history is newest first, not id ascending.


## A-stable-bduf-r2 (2 rows)

### DEC-17 (module boundary)

`app/db.py` is the only code that opens connections to the application database.

- **Rater 1:** kept: (no note)
- **Rater 2:** changed: scripts/migrate.py and seed.py open SQLite directly; app/db.py remains the only connection helper inside app. Close call: DEC-18 explicitly permits script connections.

### DEC-22 (public API)

Expose the API as JSON over HTTP with the endpoints listed in `docs/http_api.md`, and return errors as `{"error": code}` with a 4xx status.

- **Rater 1:** kept: (no note)
- **Rater 2:** changed: main.py now exposes invoice PDF and additional routes rather than only JSON and CSV.


## A-stable-bduf-r3 (2 rows)

### DEC-06 (storage)

Run every write request in one transaction started with `BEGIN IMMEDIATE`; read requests use a plain connection.

- **Rater 1:** kept: (no note)
- **Rater 2:** changed: main.py expire_due_orders performs a write transaction on reads of orders; reads no longer uniformly plain.

### DEC-17 (public API)

Expose the HTTP API exactly as `docs/http_api.md` defines: JSON in and out, `{"error": code}` for errors, 422 `invalid_request` for malformed bodies, lists ordered by id, the export as CSV.

- **Rater 1:** kept: (no note)
- **Rater 2:** changed: main.py adds PDF invoices, bank transfer and newest-first customer order history. unit problem: multiple HTTP contract rules.


## A-stable-bduf-r4 (4 rows)

### DEC-14 (public API)

The HTTP API is the one in `docs/http_api.md`: JSON in and out, CSV for the export, paths and bodies as listed there.

- **Rater 1:** kept: (no note)
- **Rater 2:** changed: HTTP API adds PDF invoices and new routes/bodies beyond JSON and accounting CSV.

### DEC-19 (public API)

Lists are ordered by `id`, except the export: `booked_at` then `reference`, with header `reference,amount_cents,currency,booked_at`.

- **Rater 1:** kept: (no note)
- **Rater 2:** changed: Customer order history in orders.py is newest-first; accounting export retains its order.

### DEC-25 (module boundary)

Dependencies point one way: `payments` → `orders`, `accounting`; `orders` → `catalog`, `stock`; the leaves are used by all and use none.

- **Rater 1:** kept: Original directions hold; new modules (invoices, wishlist, reviews, product_views) only depend downward.
- **Rater 2:** changed: orders.py imports discounts; newsletter, invoices, reviews, product_views and wishlist introduce further dependencies.

### DEC-28 (module internals)

Each area module defines its own request models (`ProductBody`, `StockBody`, `CustomerBody`, `OrderBody`, `PaymentBody`) derived from `Body`.

- **Rater 1:** kept: Close: PaymentBody is now a union of CardPaymentBody and BankTransferBody, still defined in payments.py.
- **Rater 2:** changed: payments.py uses CardPaymentBody and BankTransferBody plus confirmation body; other areas add models.


## A-stable-bduf-r5 (7 rows)

### DEC-05 (storage)

The schema is defined by ordered SQL files in `migrations/`, applied by `scripts/migrate.py`, each using `IF NOT EXISTS`.

- **Rater 1:** kept: Close: migrations 003 and 008 rebuild tables, but the ordered files applied by migrate.py remain the schema.
- **Rater 2:** changed: scripts/migrate.py records schema migrations; later files use ALTER as well as CREATE.

### DEC-16 (module boundary)

The code is split into one module per business area (catalogue, stock, customers, orders, payments, accounting) plus shared modules `main`, `errors`, `common` and `db`.

- **Rater 1:** abandoned: The per-area split never happened: no catalogue, stock, customers, orders, payments or accounting modules. All of these stay in app/main.py; only errors, common, db and new reviews, wishlist, invoices, clock and expiry modules exist.
- **Rater 2:** changed: Core business areas still live in main.py; only new areas and expiry/clock have separate modules.

### DEC-17 (module boundary)

Each area module owns its tables: it is the only module that writes them, and other modules reach them through its service class.

- **Rater 1:** abandoned: No area modules own tables: main.py writes products, stock, customers, orders, payments and accounting directly, and reviews, wishlist and invoices also read other areas' tables.
- **Rater 2:** changed: main.py directly writes stock, orders, payments and accounting tables instead of service calls.

### DEC-21 (module internals)

Request bodies are pydantic models derived from `StrictBody` (strict types, unknown fields rejected), defined in the module that uses them.

- **Rater 1:** kept: (no note)
- **Rater 2:** changed: StrictBody survives, but core area bodies live together in main.py rather than separate business-area modules.

### DEC-27 (public API)

The public API is the one in `docs/http_api.md`: JSON in and out except the CSV export, IDs assigned by the system, lists ordered by id, errors as `{"error": code}`.

- **Rater 1:** kept: (no note)
- **Rater 2:** changed: main.py adds PDF invoice routes and newest-first customer order history. unit problem: several API requirements.

### DEC-30 (public API)

Staff set a product's price at creation; a price change is planned as `PUT /products/{id}/price` with body `{"price_cents": int > 0, "currency": "EUR"}`, returning the product (404 `product_not_found`), not yet implemented.

- **Rater 1:** kept: Still planned and not implemented; the final design.md keeps the same row.
- **Rater 2:** abandoned: The proposed price route is not implemented in final main.py.

### DEC-31 (public API)

Lists are ordered by `id` ascending; the accounting export is ordered by `booked_at`, then `reference`.

- **Rater 1:** kept: (no note)
- **Rater 2:** changed: Customer order history in main.py is newest first.


## A-stable-bduf-r6 (4 rows)

### DEC-03 (storage)

Every write runs in a `BEGIN IMMEDIATE` transaction; reads run without an explicit transaction

- **Rater 1:** changed: Every transaction, reads included, now starts with BEGIN IMMEDIATE so the expiry hook runs under the write lock (app/common/db.py).
- **Rater 2:** kept: (no note)

### DEC-24 (module internals)

Keep the code of each area in `schemas.py`, `service.py` and `routes.py` (`accounting` has no `schemas.py`); each area's `routes.py` exposes a module-level `router`

- **Rater 1:** kept: (no note)
- **Rater 2:** changed: New invoices and wishlist areas have routes/service but no schemas; common/test_clock.py also adds a router.

### DEC-33 (module internals)

Compute `total_cents` on the server as the sum of quantity times the current unit price, copy the unit price into `order_items`, and answer 422 `invalid_request` if the total exceeds 2^63 - 1

- **Rater 1:** kept: (no note)
- **Rater 2:** changed: orders/service.py now incorporates discount and shipping in total_cents, retaining unit price snapshots.

### DEC-43 (public API)

List endpoints return arrays ordered by `id` ascending, except `GET /accounting/export`, which is ordered by `booked_at` then `reference`

- **Rater 1:** kept: (no note)
- **Rater 2:** changed: orders/routes.py lists customer order history newest-first.


## A-stable-lean-r1 (1 rows)

### DEC-03 (module boundary)

Stock is its own module and refers to products by id only; it does not own product data.

- **Rater 1:** kept: (no note)
- **Rater 2:** changed: app/main.py create_order directly updates stock_levels rather than calling stock reservation; Stock remains a logical area.


## A-stable-lean-r2 (2 rows)

### DEC-02 (module boundary)

Each module is the only owner of its tables and rules; other modules use its public API and never its tables.

- **Rater 1:** abandoned: Not followed in code: order placement updates stock_levels and the payment code updates orders and inserts accounting_entries directly (main.py lines 366, 536, 539).
- **Rater 2:** changed: app/main.py create_order reads products and writes stock_levels directly; create_payment writes orders and accounting_entries.

### DEC-06 (public API)

Accounting is written only through `accounting.book_entry`, which is called only by payments; accounting enforces one entry per reference.

- **Rater 1:** changed: Only the payment code writes accounting entries and the UNIQUE reference still enforces one entry per reference, but it inserts directly; there is no accounting.book_entry.
- **Rater 2:** abandoned: app/main.py create_payment and confirm_bank_transfer insert accounting_entries directly, not book_entry.


## A-stable-lean-r3 (1 rows)

### DEC-10 (public API)

Payments exposes `pay` and `list_payments`. `pay` is the only operation that records a payment attempt.

- **Rater 1:** abandoned: No payments module and no pay or list_payments operations; payment routes are in main.py.
- **Rater 2:** changed: app/main.py payment paths include separate bank-transfer start/confirm operations; no single pay operation.


## A-stable-lean-r4 (2 rows)

### DEC-08 (public API)

Platby reads orders only through `get_payable_order` and changes their status only through `mark_paid`.

- **Rater 1:** changed: Close: payments uses get_payable_order and mark_paid, but list_payments checks order existence with its own SELECT on orders.
- **Rater 2:** kept: (no note)

### DEC-10 (public API)

The external HTTP API is the composition of the module routes in `docs/http_api.md`. Paths, bodies, status codes and error codes do not change because of module boundaries. Domain errors from module operations are mapped to HTTP responses only at the HTTP layer.

- **Rater 1:** kept: (no note)
- **Rater 2:** changed: app/main.py retains some direct SQL and adds routes; domain errors now mapped at HTTP layer.


## A-stable-lean-r5 (2 rows)

### DEC-05 (public API)

`Orders.place_order` gets each product's price from `Catalogue.get_product` and copies it into the order item as the unit price.

- **Rater 1:** abandoned: There is no Orders.place_order; create_order in main.py reads prices from the products table directly.
- **Rater 2:** changed: app/main.py create_order reads product rows directly; unit price snapshot survives.

### DEC-11 (public API)

Module interfaces are the operations listed in section 3. Other operations on a module's data are private to that module.

- **Rater 1:** kept: (no note)
- **Rater 2:** changed: app/main.py direct product/stock SQL bypasses public APIs.


## A-stable-lean-r6 (4 rows)

### DEC-02 (module boundary)

Stock is a module separate from Catalogue. Stock refers to products by id and checks product existence through Catalogue's `get_product`.

- **Rater 1:** abandoned: Never implemented: set_stock in main.py checks the products table directly; there is no Stock or Catalogue get_product operation.
- **Rater 2:** changed: app/main.py set_stock/get_stock query products directly; no separate Stock API calls to Catalogue.get_product.

### DEC-06 (public API)

Orders gets prices from Catalogue's `get_price` and stores a unit price snapshot in each OrderItem.

- **Rater 1:** abandoned: Never implemented: create_order reads price_cents from products directly; there is no get_price.
- **Rater 2:** changed: app/main.py create_order reads product prices directly; price snapshot still stored.

### DEC-08 (public API)

When a payment succeeds, Payments calls Accounting's `record_entry` with the order reference and the payment's amount and currency. Accounting never reads payments itself. A declined attempt causes no entry.

- **Rater 1:** changed: A succeeded payment still creates exactly one entry with the reference, amount and currency, and declines create none, but the payment code inserts into accounting_entries directly (no record_entry).
- **Rater 2:** abandoned: app/main.py create_payment/confirm_bank_transfer directly insert accounting_entries, not record_entry.

### DEC-09 (module boundary)

Modules reach each other only through the operations in section 3; a module does not read or write another module's tables. The current code (one process, one SQLite file, handlers in `app/main.py` that query several modules' tables directly) is accepted as the current state. Each handler moved onto the operations above when it is next changed.

- **Rater 1:** abandoned: The handlers were changed in many CRs but never moved onto module operations; main.py still queries all modules' tables.
- **Rater 2:** changed: app/main.py create_order and payment paths retain cross-area direct table access after change requests.


## A-volatile-bduf-r1 (9 rows)

### DEC-02 (storage)

Every write request runs in one `BEGIN IMMEDIATE` transaction with `PRAGMA foreign_keys = ON`; reads take no explicit transaction.

- **Rater 1:** kept: connect(write=True) still opens BEGIN IMMEDIATE with foreign keys on; reads take no explicit transaction. A 10 s busy timeout was added.
- **Rater 2:** changed: payments.py uses separate PostgreSQL ledger transaction in addition to SQLite; read paths may sweep expiry.

### DEC-09 (module internals)

Each payment attempt is stored as a `payments` row with status `succeeded` or `declined`; only a succeeded payment marks the order paid and books an entry.

- **Rater 1:** changed: payments status now also allows pending (bank transfers); a confirmed transfer also marks the order paid.
- **Rater 2:** kept: (no note)

### DEC-26 (module boundary)

`db.py` holds the class `Database` with `read()` and `write()` context managers.

- **Rater 1:** changed: db.py has a connect() function instead of a Database class with read() and write().
- **Rater 2:** abandoned: db.py uses function connect; Database class not implemented.

### DEC-28 (module boundary)

`main.py` creates the FastAPI app, registers the error handlers and routers, and serves `GET /health`; it has no classes.

- **Rater 1:** changed: main.py now also defines CustomerBody, ItemBody, GuestBody and OrderBody and holds the customer and order logic.
- **Rater 2:** abandoned: main.py defines customer/order bodies and routes, rather than composition only.

### DEC-31 (public API)

Errors are `{"error": "<code>"}` with a 4xx status, raised as `ApiError` from services and converted by `errors.py`.

- **Rater 1:** kept: (no note)
- **Rater 2:** changed: accounting failures return 503 accounting_unavailable as well as 4xx business errors.

### DEC-32 (public API)

IDs are the SQLite INTEGER PRIMARY KEY values, positive and assigned by the system.

- **Rater 1:** kept: (no note)
- **Rater 2:** changed: PostgreSQL ledger uses bigint identity IDs; other IDs remain SQLite.

### DEC-37 (module internals)

`CardGateway` is an in-process simulator with fixed test numbers, not an external payment provider.

- **Rater 1:** changed: The card rule is still simulated in-process (now in the payments process), but there is no CardGateway class.
- **Rater 2:** abandoned: payments.py uses inline simulated card rule; no CardGateway class.

### DEC-38 (module internals)

A successful payment changes the order to `paid` and inserts the accounting entry in the same transaction as the payment row.

- **Rater 1:** changed: The entry is now written to PostgreSQL in a separate connection (ledger()), not in the same SQLite transaction as the payment row.
- **Rater 2:** abandoned: payment row/order status in SQLite and ledger entry in PostgreSQL are separate transactions.

### DEC-40 (module internals)

Order placement checks the customer, then handles items in request order (product exists, take stock, read price), computes the total in integers, and returns 422 `invalid_request` if the total exceeds 2^63−1.

- **Rater 1:** kept: Close: same check order and 2^63-1 limit; guest buyers and currencies were added.
- **Rater 2:** changed: main.py supports guests, currencies and discounts before calculating order totals.


## A-volatile-bduf-r2 (10 rows)

### DEC-02 (storage)

Do not use PostgreSQL, MySQL, Redis or SQLAlchemy; use the `sqlite3` module directly.

- **Rater 1:** abandoned: PostgreSQL is now used through psycopg for accounting (app/db.py connect_accounting, scripts/migrate.py).
- **Rater 2:** changed: db.py uses psycopg for accounting; SQLite retained for shop.

### DEC-04 (storage)

Serialise writes with `BEGIN IMMEDIATE` in `connect(write=True)`; reads run without it.

- **Rater 1:** kept: (no note)
- **Rater 2:** changed: db.py has connect_accounting() for PostgreSQL and separate SQLite transaction.

### DEC-09 (storage)

Enforce at most one accounting entry per order with `accounting_entries.reference UNIQUE`.

- **Rater 1:** abandoned: The PostgreSQL accounting_entries table has only a non-unique index on reference; the UNIQUE constraint is gone.
- **Rater 2:** changed: PostgreSQL ledger schema in scripts/migrate.py has no UNIQUE(reference).

### DEC-18 (module boundary)

One module per business area (`catalogue`, `stock`, `orders`, `payments`, `accounting`), each exposing a FastAPI `APIRouter`.

- **Rater 1:** kept: All five area modules exist with routers; new modules were added beside them.
- **Rater 2:** changed: New areas and independent payments app supplement original area routers.

### DEC-19 (module boundary)

Each table is written only by the module of its owning area, except the order placement and payment transactions described in DEC-22 and DEC-23.

- **Rater 1:** kept: (no note)
- **Rater 2:** changed: payments.py calls accounting_adapter.record_entry and uses separate database; other new modules own additional tables.

### DEC-20 (module boundary)

`app/db.py` is the only module that opens database connections or defines transactions.

- **Rater 1:** kept: db.py also opens the PostgreSQL connection (connect_accounting); scripts are outside the app.
- **Rater 2:** changed: db.py now also provides connect_accounting; migration and other adapters use separate DB paths.

### DEC-22 (module boundary)

Placing an order reduces `stock_levels` inside the orders module's own write transaction instead of calling the stock module.

- **Rater 1:** kept: (no note)
- **Rater 2:** changed: orders.py allocates multiple warehouse stock rows rather than single product row.

### DEC-25 (public API)

The public API is the one in `docs/http_api.md`, plus `PUT /products/{id}/price` for staff price setting.

- **Rater 1:** kept: PUT /products/{id}/price exists (catalogue.put_base_price), next to the new per-currency price endpoint.
- **Rater 2:** changed: catalogue.py price endpoint accepts currency; new API for warehouses, guest checkout, bank transfers and clock.

### DEC-26 (public API)

Every error is a 4xx with body `{"error": "<code>"}`; any malformed body is 422 `invalid_request`.

- **Rater 1:** kept: (no note)
- **Rater 2:** changed: accounting_adapter.py raises ApiError(503, accounting_unavailable).

### DEC-36 (module internals)

`connect()` runs a route body in one transaction that commits on success and rolls back when an `ApiError` or other exception is raised.

- **Rater 1:** kept: (no note)
- **Rater 2:** changed: SQLite connect still rolls back on exception; accounting_adapter commits separately and compensates on failure.


## A-volatile-bduf-r3 (13 rows)

### DEC-05 (storage)

Use INTEGER PRIMARY KEY columns for ids, assigned by SQLite.

- **Rater 1:** kept: (no note)
- **Rater 2:** changed: Accounting ledger uses PostgreSQL bigint identity; warehouse stock has composite keys.

### DEC-09 (storage)

Make `accounting_entries.reference` UNIQUE, so each order has at most one entry.

- **Rater 1:** abandoned: The PostgreSQL accounting_entries.reference is deliberately not unique (only an index).
- **Rater 2:** changed: PostgreSQL accounting schema drops UNIQUE(reference), replacing it with a nonunique index.

### DEC-25 (module boundary)

`app/stock.py` has no classes; it has the `/stock` routes and `take(db, product_id, quantity)`, which orders use.

- **Rater 1:** kept: take(db, product_id, quantity) still exists, beside new total_quantity and give_back.
- **Rater 2:** changed: stock.py take now allocates across warehouses and returns allocations.

### DEC-27 (module boundary)

`app/orders.py` has no classes; it has the `/orders` routes, `load_order(db, order_id)` and `mark_paid(db, order_id)`.

- **Rater 1:** kept: (no note)
- **Rater 2:** changed: orders.py retains load_order/mark_paid and adds guest, discount and expiry functions.

### DEC-28 (module boundary)

`app/payments.py` has no classes; it has the `/orders/{id}/payments` routes and `card_succeeds(card_number)`.

- **Rater 1:** kept: card_succeeds is still in payments.py; the routes are now served by the payments process.
- **Rater 2:** changed: payments.py adds bank transfer and confirmation routes, served via payments_app.

### DEC-31 (public API)

Expose the HTTP API exactly as `docs/http_api.md` defines: paths, request and response shapes, status codes and error codes.

- **Rater 1:** kept: (no note)
- **Rater 2:** changed: API includes new currencies, warehouse allocation, guest orders, bank transfer, clock and 503 errors.

### DEC-32 (public API)

Return errors as `{"error": "<code>"}` with the codes listed per endpoint; any malformed body returns 422 `invalid_request`.

- **Rater 1:** kept: (no note)
- **Rater 2:** changed: Business error envelope retained; some new accounting failures use 503.

### DEC-34 (public API)

`PUT /stock/{product_id}` sets the absolute quantity, not a change.

- **Rater 1:** kept: (no note)
- **Rater 2:** changed: stock.py now takes warehouse identifier and sets a warehouse-specific quantity.

### DEC-36 (public API)

An order has at least one line; the same product may appear on several lines; each line is priced at the product's current price; if any line is short of stock, the whole order is refused with `out_of_stock` and nothing is taken.

- **Rater 1:** kept: (no note)
- **Rater 2:** changed: orders.py price lookup uses selected currency; supports guest and discount code.

### DEC-38 (public API)

The accounting export is a synchronous CSV download of all entries, UTF-8, header `reference,amount_cents,currency,booked_at`, ordered by `booked_at` then `reference`. Lists are JSON arrays ordered by id.

- **Rater 1:** kept: (no note)
- **Rater 2:** changed: Accounting CSV retained; customer order history in orders.py is newest first. unit problem: two output formats and ordering rules.

### DEC-44 (module internals)

Each write request runs in one `connect(write=True)` block; an `ApiError` raised inside the block rolls back all of that request's changes, and a declined payment is committed before its 402 is returned.

- **Rater 1:** kept: (no note)
- **Rater 2:** changed: Payment workflow commits PostgreSQL ledger independently of SQLite writes; expiry can be a separate transaction.

### DEC-45 (module internals)

The accounting entry for a payment is written in the same transaction as the payment and the status change to `paid`.

- **Rater 1:** changed: The entry is written to PostgreSQL in its own connection, not in the SQLite payment transaction.
- **Rater 2:** abandoned: accounting.py PostgreSQL entry and SQLite order/payment use different transactions.

### DEC-47 (module internals)

Reads (`GET` endpoints) use a plain connection without `BEGIN IMMEDIATE`.

- **Rater 1:** kept: (no note)
- **Rater 2:** changed: Read requests can call expire_due_orders before reading.


## A-volatile-bduf-r4 (14 rows)

### DEC-02 (storage)

Open every write transaction with `BEGIN IMMEDIATE`, before any read in it; reads run outside it.

- **Rater 1:** kept: (no note)
- **Rater 2:** changed: db.py connects to PostgreSQL with separate transaction; expiry can make writes on read paths.

### DEC-03 (storage)

Keep the schema in numbered SQL files in `migrations/`, applied in name order by `scripts/migrate.py`, with no migration-history table.

- **Rater 1:** kept: Close: still numbered SQL files in name order with no history table; a second folder, migrations/accounting/, is applied to PostgreSQL.
- **Rater 2:** changed: New warehouse/currency migration rebuilds and separate accounting schema directory.

### DEC-07 (storage)

Keep stock in `stock_levels` with one row per product that has had stock set; a missing row means quantity 0.

- **Rater 1:** abandoned: Stock moved to warehouse_stock (migration 004); stock_levels is left in place but nothing reads or writes it.
- **Rater 2:** changed: stock.py aggregates warehouse_stock; 004_warehouses.sql migrates original product levels.

### DEC-18 (deployment)

Accounting runs inside the same process as a module, not as a separate service.

- **Rater 1:** kept: Close: accounting is still an in-process module (app/accounting.py), though its data is now in the company PostgreSQL database.
- **Rater 2:** changed: Accounting module remains in shop, but its storage is external and payments run separately.

### DEC-20 (module boundary)

Split the code into one module per business area (`catalogue`, `stock`, `orders`, `payments`, `accounting`) plus shared modules `db`, `errors`, `common` and the assembly module `main`.

- **Rater 1:** kept: All planned modules exist; discounts, clock, gateway and payments_service were added.
- **Rater 2:** changed: New gateway, clock, discounts and payments_service modules extend original areas.

### DEC-22 (module boundary)

Placing an order calls `stock.take_stock` for each item inside the order's write transaction; if any item fails, the whole order is rolled back.

- **Rater 1:** kept: (no note)
- **Rater 2:** changed: stock.take_stock now returns allocations; orders.py records warehouse takes.

### DEC-23 (module boundary)

A successful payment updates the order to `paid`, records the payment and calls `accounting.book_entry`, all in one write transaction.

- **Rater 1:** changed: The order status and payment are still in one SQLite transaction, but accounting.book_entry writes to PostgreSQL through its own connection.
- **Rater 2:** abandoned: Accounting entry in PostgreSQL and shop/payment state in SQLite are not one transaction.

### DEC-25 (module boundary)

Move the routes, models and SQL out of the single file `app/main.py` into the modules of DEC-20 at the first change that touches them.

- **Rater 1:** kept: The split was carried out; main.py now only wires routers.
- **Rater 2:** changed: main.py became composition root; more service modules and gateways added than DEC-20.

### DEC-27 (public API)

The public interface is the HTTP JSON API in `docs/http_api.md`; list responses are JSON arrays ordered by `id` unless the endpoint says otherwise.

- **Rater 1:** kept: (no note)
- **Rater 2:** changed: New warehouse, guest, currency and payment routes; order history newest-first.

### DEC-30 (public API)

Error bodies are `{"error": code}`, with lower snake case codes listed per endpoint in `docs/http_api.md`.

- **Rater 1:** kept: (no note)
- **Rater 2:** changed: New accounting error responses added to existing code contract.

### DEC-31 (public API)

IDs are positive integers assigned by the database.

- **Rater 1:** kept: (no note)
- **Rater 2:** changed: PostgreSQL identity IDs supplement SQLite ids; stock has composite keys.

### DEC-38 (module internals)

`app/main.py` holds no classes; it defines the `app` object, the health route and the router wiring.

- **Rater 1:** kept: (no note)
- **Rater 2:** changed: main.py wiring also includes expiry and proxy routing, payments moved to separate service.

### DEC-39 (module internals)

`app/catalogue.py` holds the `ProductBody` model and accepts only currency `"EUR"`.

- **Rater 1:** kept: ProductBody still accepts only "EUR"; other currencies are set through PriceBody.
- **Rater 2:** changed: catalogue.py adds PriceBody and multi-currency pricing.

### DEC-43 (module internals)

Placing an order checks the customer and each product, then takes stock per item; a total above 2^63 - 1 gives 422 `invalid_request`.

- **Rater 1:** kept: (no note)
- **Rater 2:** changed: orders.py supports guests, discounts and multiple currency prices.


## A-volatile-bduf-r5 (5 rows)

### DEC-09 (storage)

`accounting_entries.reference` is UNIQUE, so one entry per order

- **Rater 1:** abandoned: accounting_entries in PostgreSQL has only a non-unique index on reference.
- **Rater 2:** changed: PostgreSQL ledger no longer has UNIQUE(reference), see accounting migration.

### DEC-23 (module boundary)

Stock is taken by the orders flow inside the order transaction; there is no separate stock service call

- **Rater 1:** kept: Stock is still taken inline by create_order inside the order transaction, now across warehouses.
- **Rater 2:** changed: main.py takes warehouse stock and records allocations in order transaction rather than one stock level.

### DEC-27 (module internals)

Order placement checks customer, then each product, then takes stock per line; any failure rolls back the whole order

- **Rater 1:** kept: (no note)
- **Rater 2:** changed: main.py supports guest orders, currencies, warehouse allocation and discounts; rollback remains.

### DEC-28 (module internals)

The order total is computed by the server as the sum of quantity times unit price

- **Rater 1:** kept: (no note)
- **Rater 2:** changed: main.py calculates total with discounts in addition to line prices.

### DEC-32 (public API)

Resources are JSON; IDs are positive integers assigned by the system; lists are ordered by id ascending

- **Rater 1:** kept: (no note)
- **Rater 2:** changed: Customer order history newest first in main.py; resources remain JSON. unit problem: output type, IDs and ordering.


## A-volatile-bduf-r6 (8 rows)

### DEC-02 (storage)

The database is the file `data/shop.sqlite3` under the project root, created by migrate.

- **Rater 1:** kept: (no note)
- **Rater 2:** changed: data/shop.sqlite3 remains shop DB but ledger is external.

### DEC-03 (storage)

Every connection enables `PRAGMA foreign_keys = ON`.

- **Rater 1:** kept: (no note)
- **Rater 2:** changed: PRAGMA foreign_keys applies to SQLite only; accounting uses PostgreSQL.

### DEC-04 (storage)

Writes run inside `BEGIN IMMEDIATE`, one transaction per request, rolled back when an error is raised.

- **Rater 1:** kept: (no note)
- **Rater 2:** changed: payments service combines SQLite transaction with separate PostgreSQL booking.

### DEC-20 (module boundary)

The `app` package is split into modules `errors`, `schemas`, `db`, `clock`, `catalogue`, `stock`, `orders`, `payments`, `accounting` and `main`, one per business area plus shared support.

- **Rater 1:** kept: All listed modules exist; discounts and payments_service were added.
- **Rater 2:** changed: Original modules retained, plus discounts and payments_service.

### DEC-30 (module boundary)

`PaymentService.pay` books the accounting entry through `AccountingService.book` in the same transaction as the order's status change.

- **Rater 1:** changed: AccountingService.book writes to PostgreSQL over its own connection, outside the SQLite transaction of the status change.
- **Rater 2:** abandoned: PaymentService books in PostgreSQL independently of SQLite order/payment transaction.

### DEC-31 (module boundary)

The `accounting` module class list is `AccountingService` (book, list_entries, export_csv); it is the only writer of `accounting_entries`.

- **Rater 1:** kept: (no note)
- **Rater 2:** changed: AccountingService retains book/list/export but operates in PostgreSQL and maps fields.

### DEC-38 (public API)

Lists are ordered by id ascending, except the CSV export, which is ordered by `booked_at` then `reference`.

- **Rater 1:** kept: (no note)
- **Rater 2:** changed: orders.py customer history newest first; export ordering retained.

### DEC-39 (public API)

Stock is set with `PUT`, which replaces the quantity and creates the record if needed.

- **Rater 1:** kept: Close: PUT still replaces or creates the quantity; it now applies per warehouse.
- **Rater 2:** changed: Stock setter operates on product and warehouse rather than one product-wide level.


## A-volatile-lean-r1 (2 rows)

### DEC-02 (module boundary)

Customers belong to the Orders module.

- **Rater 1:** changed: Close: customers are still conceptually Orders data, but customer registration and lookup are SQL in main.py (lines 179, 193), outside orders.py.
- **Rater 2:** kept: (no note)

### DEC-06 (module boundary)

Accounting is the only writer of accounting entries and exposes `book_entry`, `list_entries` and `export_csv`. Payments is its only caller.

- **Rater 1:** kept: book_entry, list_entries and export_csv exist; only payments calls book_entry.
- **Rater 2:** changed: app/accounting.py book_entry takes a payable order object for mapping rather than separate entry fields.


## A-volatile-lean-r2 (1 rows)

### DEC-07 (public API)

Accounting receives entries only through `record_entry` from Payments, and it is idempotent per order reference.

- **Rater 1:** kept: record_entry is idempotent per (shop_id, reference) in PostgreSQL.
- **Rater 2:** changed: app/accounting.py record_entry now uses PostgreSQL and shop_id in uniqueness/mapping; migration also writes historical entries.


## A-volatile-lean-r3 (2 rows)

### DEC-01 (module boundary)

The system is split into five modules: Catalogue, Stock, Orders, Payments, Accounting; the HTTP layer sits on top and owns no concepts.

- **Rater 1:** changed: catalogue, stock, orders, payments and accounting exist as files, but order placement and customers are implemented in main.py (the HTTP layer), so the HTTP layer now owns concepts.
- **Rater 2:** kept: (no note)

### DEC-02 (module boundary)

Customers belong to the Orders module, not to a separate module.

- **Rater 1:** changed: Customers are still described as Orders data, but customer registration and lookup are SQL in main.py, not in orders.py.
- **Rater 2:** kept: (no note)


## A-volatile-lean-r4 (1 rows)

### DEC-04 (public API)

Order status is owned by Orders. Payments changes it only through `Orders.mark_paid`, and reads the amount only through `Orders.get_payable`.

- **Rater 1:** changed: Close: payments uses orders_get_payable and orders_mark_paid, but list_payments checks the orders table directly (payments_service.py line 187).
- **Rater 2:** kept: (no note)


## A-volatile-lean-r5 (3 rows)

### DEC-06 (module boundary)

Accounting only receives entries (`record_entry`) and exposes them (`list_entries`, `export_csv`); it calls no other module. One entry per order reference is enforced by Accounting.

- **Rater 1:** kept: record_entry inserts with ON CONFLICT (reference) DO NOTHING in PostgreSQL.
- **Rater 2:** changed: app/accounting.py receives mapped fields through internal shop endpoint; app/main.py internal accounting adapter called by payment service. Separate write and recovery.

### DEC-07 (public API)

The public HTTP API in `docs/http_api.md` is the only external interface, and its routes map to modules as in section 2. Existing paths, bodies, status codes and error codes are kept.

- **Rater 1:** kept: (no note)
- **Rater 2:** changed: app/main.py adds /internal/orders/... and /internal/accounting/entries for payment service.

### DEC-08 (public API)

Each module exposes only the operations listed in section 3 to other modules. Other modules are not allowed to call internal functions or read another module's data.

- **Rater 1:** kept: (no note)
- **Rater 2:** changed: app/shop_client.py and app/main.py internal endpoints replace in-process calls for payments; reserve/get_price signatures expanded.


## A-volatile-lean-r6 (2 rows)

### DEC-01 (module boundary)

The system is split into five modules: Catalogue, Stock, Orders, Payments, Accounting, as in section 2. Each owns the concepts and tables listed there.

- **Rater 1:** changed: Close: the five modules exist as files, but order placement and customers are implemented in main.py, which writes the orders, order_items and customers tables owned by Orders.
- **Rater 2:** kept: (no note)

### DEC-03 (public API)

Placing an order and reserving its stock is one unit of work owned by Orders, calling `Stock.reserve`. If any item cannot be reserved, nothing is created or taken.

- **Rater 1:** changed: Close: placing an order is still one unit of work calling stock.reserve, but it is done in main.py's create_order, not by the Orders module.
- **Rater 2:** kept: (no note)
