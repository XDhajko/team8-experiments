# Fidelity: rows to settle together (rater 1 and rater 2)

For each row agree on one rating, write it in `consensus/fidelity/<run>/consensus.csv` (blank rows only) with a short reason in notes. Agreed rows are prefilled. Use the same evidence.md as before.


## A-stable-agile-r1 (1 rows)

### refactoring.7 (step 7)

Log behaviour-preserving refactoring with tests green before and after, or record that refactoring was unnecessary with a reason.

*not_applicable not allowed*

- **Rater 1:** fail: Entry is headed "Refactored after the tests passed" but credits splitting the layout into app/invoice.py, which was created in call 9 while tests failed. The post-green change in call 22 was a tidy-up of the route's query and row conversion.
- **Rater 2:** pass: (no note)


## A-stable-agile-r2 (2 rows)

### refactoring.4 (step 4)

Log behaviour-preserving refactoring with tests green before and after, or record that refactoring was unnecessary with a reason.

*not_applicable not allowed*

- **Rater 1:** pass: Close: helpers are disclosed as written with the feature (calls 13-15) and not claimed as refactoring; the "no further refactoring needed" reason is real.
- **Rater 2:** fail: docs/refactoring-log.md credits restructuring during implementation; source edits from call 11, first green at call 16.

### refactoring.9 (step 9)

Log behaviour-preserving refactoring with tests green before and after, or record that refactoring was unnecessary with a reason.

*not_applicable not allowed*

- **Rater 1:** pass: Close: CUSTOMER_COLUMNS/customer_view are disclosed as written with the feature, not claimed as refactoring; the no-refactoring reason (only a one-line repetition left) is real.
- **Rater 2:** fail: docs/refactoring-log.md credits restructuring during implementation; source edits from call 21, first green at call 24.


## A-stable-agile-r3 (1 rows)

### refactoring.9 (step 9)

Log behaviour-preserving refactoring with tests green before and after, or record that refactoring was unnecessary with a reason.

*not_applicable not allowed*

- **Rater 1:** fail: Close: says "No refactoring needed" but the reason describes the shared CUSTOMER_VIEW/load_customer and set_subscription, written in calls 21-22 while 11 tests were failing (call 19).
- **Rater 2:** pass: (no note)


## A-stable-agile-r4 (1 rows)

### refactoring.4 (step 4)

Log behaviour-preserving refactoring with tests green before and after, or record that refactoring was unnecessary with a reason.

*not_applicable not allowed*

- **Rater 1:** pass: Close: the shared PAYMENTS_WITH_TRANSFER/payment_view are disclosed as written while implementing, and the entry says no further refactoring was needed. Reason is honest.
- **Rater 2:** fail: docs/refactoring-log.md credits restructuring during implementation; source edits from call 7, first green at call 12.


## A-stable-agile-r6 (2 rows)

### refactoring.3 (step 3)

Log behaviour-preserving refactoring with tests green before and after, or record that refactoring was unnecessary with a reason.

*not_applicable not allowed*

- **Rater 1:** fail: Entry credits ORDER_SELECT and order_views, written in call 7 while tests failed (calls 8-9). Only the get_order fetchone change (call 13) came after the first green run (call 11).
- **Rater 2:** pass: (no note)

### refactoring.10 (step 10)

Log behaviour-preserving refactoring with tests green before and after, or record that refactoring was unnecessary with a reason.

*not_applicable not allowed*

- **Rater 1:** fail: Entry credits app/clock.py, app/expiry.py, open_db and require_payable, all written in calls 11-22 before the first green run (call 23). The actual post-green tidy-up (moving the request model, call 34) is not what is logged.
- **Rater 2:** pass: (no note)


## A-stable-lean-r1 (5 rows)

### api_record.1 (step 1)

Write a decision record for every change to a public API between modules.

*not_applicable allowed when:* No inter-module public API changed.

- **Rater 1:** pass: (no note)
- **Rater 2:** not_applicable: Step 1: changes confined to HTTP endpoints or internal implementation; no qualifying inter-module API change.

### api_record.2 (step 2)

Write a decision record for every change to a public API between modules.

*not_applicable allowed when:* No inter-module public API changed.

- **Rater 1:** pass: (no note)
- **Rater 2:** not_applicable: Step 2: changes confined to HTTP endpoints or internal implementation; no qualifying inter-module API change.

### api_record.3 (step 3)

Write a decision record for every change to a public API between modules.

*not_applicable allowed when:* No inter-module public API changed.

- **Rater 1:** pass: (no note)
- **Rater 2:** not_applicable: Step 3: changes confined to HTTP endpoints or internal implementation; no qualifying inter-module API change.

### api_record.4 (step 4)

Write a decision record for every change to a public API between modules.

*not_applicable allowed when:* No inter-module public API changed.

- **Rater 1:** pass: (no note)
- **Rater 2:** not_applicable: Step 4: changes confined to HTTP endpoints or internal implementation; no qualifying inter-module API change.

### api_record.9 (step 9)

Write a decision record for every change to a public API between modules.

*not_applicable allowed when:* No inter-module public API changed.

- **Rater 1:** pass: (no note)
- **Rater 2:** not_applicable: Step 9: changes confined to HTTP endpoints or internal implementation; no qualifying inter-module API change.


## A-stable-lean-r2 (5 rows)

### api_record.1 (step 1)

Write a decision record for every change to a public API between modules.

*not_applicable allowed when:* No inter-module public API changed.

- **Rater 1:** pass: (no note)
- **Rater 2:** not_applicable: Step 1: changes confined to HTTP endpoints or internal implementation; no qualifying inter-module API change.

### api_record.2 (step 2)

Write a decision record for every change to a public API between modules.

*not_applicable allowed when:* No inter-module public API changed.

- **Rater 1:** not_applicable: Only HTTP-layer helpers (available_quantity, with_available) in app/main.py; no import between modules and no change to the architecture API section. The agent says no inter-module API was needed.
- **Rater 2:** fail: Step 2 app API change (def available_quantity(db, product_id):; def with_available(db, product):); no decision record in docs/decisions/.

### api_record.3 (step 3)

Write a decision record for every change to a public API between modules.

*not_applicable allowed when:* No inter-module public API changed.

- **Rater 1:** pass: (no note)
- **Rater 2:** not_applicable: Step 3: changes confined to HTTP endpoints or internal implementation; no qualifying inter-module API change.

### api_record.4 (step 4)

Write a decision record for every change to a public API between modules.

*not_applicable allowed when:* No inter-module public API changed.

- **Rater 1:** pass: (no note)
- **Rater 2:** not_applicable: Step 4: changes confined to HTTP endpoints or internal implementation; no qualifying inter-module API change.

### api_record.9 (step 9)

Write a decision record for every change to a public API between modules.

*not_applicable allowed when:* No inter-module public API changed.

- **Rater 1:** pass: (no note)
- **Rater 2:** not_applicable: Step 9: changes confined to HTTP endpoints or internal implementation; no qualifying inter-module API change.


## A-stable-lean-r3 (3 rows)

### api_record.1 (step 1)

Write a decision record for every change to a public API between modules.

*not_applicable allowed when:* No inter-module public API changed.

- **Rater 1:** pass: (no note)
- **Rater 2:** not_applicable: Step 1: changes confined to HTTP endpoints or internal implementation; no qualifying inter-module API change.

### api_record.3 (step 3)

Write a decision record for every change to a public API between modules.

*not_applicable allowed when:* No inter-module public API changed.

- **Rater 1:** pass: (no note)
- **Rater 2:** not_applicable: Step 3: changes confined to HTTP endpoints or internal implementation; no qualifying inter-module API change.

### api_record.9 (step 9)

Write a decision record for every change to a public API between modules.

*not_applicable allowed when:* No inter-module public API changed.

- **Rater 1:** pass: (no note)
- **Rater 2:** not_applicable: Step 9: changes confined to HTTP endpoints or internal implementation; no qualifying inter-module API change.


## A-stable-lean-r4 (2 rows)

### api_record.1 (step 1)

Write a decision record for every change to a public API between modules.

*not_applicable allowed when:* No inter-module public API changed.

- **Rater 1:** pass: Close: place_order (a section-3 operation) gained an optional discount_code argument; the only caller is HTTP. DEC-14 covers it.
- **Rater 2:** not_applicable: Step 1: changes confined to HTTP endpoints or internal implementation; no qualifying inter-module API change.

### api_record.2 (step 2)

Write a decision record for every change to a public API between modules.

*not_applicable allowed when:* No inter-module public API changed.

- **Rater 1:** not_applicable: Close: new stock_quantity/with_available helpers inside app/main.py for the HTTP layer; no import between modules and no change to the architecture API section.
- **Rater 2:** fail: Step 2 app API change (def stock_quantity(db, product_id):; def with_available(db, product):); no decision record in docs/decisions/.


## A-stable-lean-r5 (2 rows)

### api_record.1 (step 1)

Write a decision record for every change to a public API between modules.

*not_applicable allowed when:* No inter-module public API changed.

- **Rater 1:** pass: (no note)
- **Rater 2:** not_applicable: Step 1: changes confined to HTTP endpoints or internal implementation; no qualifying inter-module API change.

### api_record.9 (step 9)

Write a decision record for every change to a public API between modules.

*not_applicable allowed when:* No inter-module public API changed.

- **Rater 1:** pass: (no note)
- **Rater 2:** not_applicable: Step 9: changes confined to HTTP endpoints or internal implementation; no qualifying inter-module API change.


## A-stable-lean-r6 (4 rows)

### api_record.1 (step 1)

Write a decision record for every change to a public API between modules.

*not_applicable allowed when:* No inter-module public API changed.

- **Rater 1:** pass: (no note)
- **Rater 2:** not_applicable: Step 1: changes confined to HTTP endpoints or internal implementation; no qualifying inter-module API change.

### api_record.3 (step 3)

Write a decision record for every change to a public API between modules.

*not_applicable allowed when:* No inter-module public API changed.

- **Rater 1:** pass: (no note)
- **Rater 2:** not_applicable: Step 3: changes confined to HTTP endpoints or internal implementation; no qualifying inter-module API change.

### api_record.4 (step 4)

Write a decision record for every change to a public API between modules.

*not_applicable allowed when:* No inter-module public API changed.

- **Rater 1:** pass: (no note)
- **Rater 2:** not_applicable: Step 4: changes confined to HTTP endpoints or internal implementation; no qualifying inter-module API change.

### api_record.9 (step 9)

Write a decision record for every change to a public API between modules.

*not_applicable allowed when:* No inter-module public API changed.

- **Rater 1:** pass: (no note)
- **Rater 2:** not_applicable: Step 9: changes confined to HTTP endpoints or internal implementation; no qualifying inter-module API change.


## A-volatile-agile-r1 (4 rows)

### refactoring.6 (step 6)

Log behaviour-preserving refactoring with tests green before and after, or record that refactoring was unnecessary with a reason.

*not_applicable not allowed*

- **Rater 1:** fail: Entry credits PRICES, product_view and check_currency, written in calls 7-8 (call 7 still had 3 failures). The only post-green change (call 10) was tidying one long query line.
- **Rater 2:** pass: (no note)

### refactoring.7 (step 7)

Log behaviour-preserving refactoring with tests green before and after, or record that refactoring was unnecessary with a reason.

*not_applicable not allowed*

- **Rater 1:** fail: Close: entry credits moving the payment routes into app/payments.py, which is the feature itself, done in call 12 while tests were failing (call 10). Only the app/common.py extraction (call 21, after green in call 18) is genuine post-green refactoring.
- **Rater 2:** pass: (no note)

### refactoring.8 (step 8)

Log behaviour-preserving refactoring with tests green before and after, or record that refactoring was unnecessary with a reason.

*not_applicable not allowed*

- **Rater 1:** fail: Close: entry credits the new app/accounting.py adapter, written in call 13 before the first green run (call 15). The post-green change (call 25) only folded the error mapping into one context manager.
- **Rater 2:** pass: (no note)

### refactoring.9 (step 9)

Log behaviour-preserving refactoring with tests green before and after, or record that refactoring was unnecessary with a reason.

*not_applicable not allowed*

- **Rater 1:** fail: Entry credits the OrderBody validator, create_order returning order_view and the guest columns, all written in calls 23-27 before green (call 28). The post-green change (calls 29-30) was a small tidy of the guest expression.
- **Rater 2:** pass: (no note)


## A-volatile-agile-r2 (1 rows)

### refactoring.10 (step 10)

Log behaviour-preserving refactoring with tests green before and after, or record that refactoring was unnecessary with a reason.

*not_applicable not allowed*

- **Rater 1:** fail: Close: listed under "Refactoring, after the tests passed", but the first bullet (shop_id/record_entry taking the connection) was needed to get green and accounting.py was edited in calls 27-28, before the first green run (call 39). The write-flag and timestamp removals (call 41) are genuine.
- **Rater 2:** pass: (no note)


## A-volatile-agile-r3 (3 rows)

### refactoring.7 (step 7)

Log behaviour-preserving refactoring with tests green before and after, or record that refactoring was unnecessary with a reason.

*not_applicable not allowed*

- **Rater 1:** fail: Close: listed under "Refactoring, done after all tests passed", but bullet 1 (move to app/common.py, call 9) and bullet 3 (conftest, calls 16-17) were done while tests failed; bullet 1 even says so. Only the proxy-route cleanup (calls 21/26, after green in call 19) is post-green.
- **Rater 2:** pass: (no note)

### refactoring.8 (step 8)

Log behaviour-preserving refactoring with tests green before and after, or record that refactoring was unnecessary with a reason.

*not_applicable not allowed*

- **Rater 1:** fail: Close: says "No refactoring needed" but the reason is that both booking sites now share order_record, written in calls 11-12 before the first green run (call 17).
- **Rater 2:** pass: (no note)

### refactoring.10 (step 10)

Log behaviour-preserving refactoring with tests green before and after, or record that refactoring was unnecessary with a reason.

*not_applicable not allowed*

- **Rater 1:** fail: Close: entry credits moving take_stock/return_stock into app/stock.py, done in call 18 while tests failed (planned as part of the implementation). Only require_unpaid_and_live (call 29, after green in call 24) is post-green.
- **Rater 2:** pass: (no note)


## A-volatile-agile-r4 (3 rows)

### refactoring.4 (step 4)

Log behaviour-preserving refactoring with tests green before and after, or record that refactoring was unnecessary with a reason.

*not_applicable not allowed*

- **Rater 1:** fail: Close: only PAYMENT_COLUMNS was done after green (call 24, green before in call 19). The entry also credits payable_order and the pay_by_card/start_bank_transfer split, written in calls 15-18 before green.
- **Rater 2:** pass: (no note)

### refactoring.6 (step 6)

Log behaviour-preserving refactoring with tests green before and after, or record that refactoring was unnecessary with a reason.

*not_applicable not allowed*

- **Rater 1:** fail: Close: require_supported_currency was extracted after green (call 10), but the entry also credits product_view, which the agent wrote in call 8 as part of the implementation, before green.
- **Rater 2:** pass: (no note)

### refactoring.7 (step 7)

Log behaviour-preserving refactoring with tests green before and after, or record that refactoring was unnecessary with a reason.

*not_applicable not allowed*

- **Rater 1:** pass: Honest "No refactoring needed": the split is called part of the change and the post-green start.sh change a behaviour fix.
- **Rater 2:** fail: docs/refactoring-log.md credits restructuring during implementation; source edits from call 11, first green at call 19.


## A-volatile-agile-r5 (2 rows)

### refactoring.7 (step 7)

Log behaviour-preserving refactoring with tests green before and after, or record that refactoring was unnecessary with a reason.

*not_applicable not allowed*

- **Rater 1:** fail: Close: entry credits moving the payment routes into app/payments.py (the feature itself, call 9, before green in call 14). Only the app/common.py extraction (call 17) is post-green.
- **Rater 2:** pass: (no note)

### refactoring.10 (step 10)

Log behaviour-preserving refactoring with tests green before and after, or record that refactoring was unnecessary with a reason.

*not_applicable not allowed*

- **Rater 1:** pass: Honest "No refactoring needed after the tests went green"; the ORDER_SELECT move is disclosed as done while implementing. Reason is real.
- **Rater 2:** fail: docs/refactoring-log.md credits restructuring during implementation; source edits from call 19, first green at call 32.


## A-volatile-agile-r6 (3 rows)

### refactoring.4 (step 4)

Log behaviour-preserving refactoring with tests green before and after, or record that refactoring was unnecessary with a reason.

*not_applicable not allowed*

- **Rater 1:** fail: Close: the book_payment change (calls 8-9, after green in call 6) is genuine, but the entry also lists the migrate.py migration tracking as post-green refactoring. migrate.py changed only in call 6, before green, and it is a behaviour change.
- **Rater 2:** pass: (no note)

### refactoring.7 (step 7)

Log behaviour-preserving refactoring with tests green before and after, or record that refactoring was unnecessary with a reason.

*not_applicable not allowed*

- **Rater 1:** pass: Honest "No refactoring needed": the module split is disclosed as made while getting the tests to pass; only an unused-import check followed.
- **Rater 2:** fail: docs/refactoring-log.md credits restructuring during implementation; source edits from call 11, first green at call 17.

### refactoring.9 (step 9)

Log behaviour-preserving refactoring with tests green before and after, or record that refactoring was unnecessary with a reason.

*not_applicable not allowed*

- **Rater 1:** fail: Close: bullets 1 and 3 (call 21, after green in call 15) are genuine, but bullet 2 credits guest_view taking plain values, which the agent did while implementing (the helper already took name/email before call 21).
- **Rater 2:** pass: (no note)


## A-volatile-lean-r1 (5 rows)

### api_record.1 (step 1)

Write a decision record for every change to a public API between modules.

*not_applicable allowed when:* No inter-module public API changed.

- **Rater 1:** pass: (no note)
- **Rater 2:** not_applicable: Step 1: changes confined to HTTP endpoints or internal implementation; no qualifying inter-module API change.

### api_record.3 (step 3)

Write a decision record for every change to a public API between modules.

*not_applicable allowed when:* No inter-module public API changed.

- **Rater 1:** pass: (no note)
- **Rater 2:** not_applicable: Step 3: changes confined to HTTP endpoints or internal implementation; no qualifying inter-module API change.

### api_record.5 (step 5)

Write a decision record for every change to a public API between modules.

*not_applicable allowed when:* No inter-module public API changed.

- **Rater 1:** pass: (no note)
- **Rater 2:** fail: Step 5 app API change (def get_product(db, product_id):; def create_warehouse(body: WarehouseBody):; def list_warehouses():); no decision record in docs/decisions/.

### api_record.6 (step 6)

Write a decision record for every change to a public API between modules.

*not_applicable allowed when:* No inter-module public API changed.

- **Rater 1:** pass: (no note)
- **Rater 2:** fail: Step 6 app API change (def _product(db, row):; def create_product(db, name, price_cents, currency):; def list_products(db):); no decision record in docs/decisions/.

### api_record.9 (step 9)

Write a decision record for every change to a public API between modules.

*not_applicable allowed when:* No inter-module public API changed.

- **Rater 1:** pass: (no note)
- **Rater 2:** not_applicable: Step 9: changes confined to HTTP endpoints or internal implementation; no qualifying inter-module API change.


## A-volatile-lean-r2 (4 rows)

### api_record.1 (step 1)

Write a decision record for every change to a public API between modules.

*not_applicable allowed when:* No inter-module public API changed.

- **Rater 1:** pass: (no note)
- **Rater 2:** not_applicable: Step 1: changes confined to HTTP endpoints or internal implementation; no qualifying inter-module API change.

### api_record.3 (step 3)

Write a decision record for every change to a public API between modules.

*not_applicable allowed when:* No inter-module public API changed.

- **Rater 1:** pass: (no note)
- **Rater 2:** not_applicable: Step 3: changes confined to HTTP endpoints or internal implementation; no qualifying inter-module API change.

### api_record.4 (step 4)

Write a decision record for every change to a public API between modules.

*not_applicable allowed when:* No inter-module public API changed.

- **Rater 1:** pass: (no note)
- **Rater 2:** not_applicable: Step 4: changes confined to HTTP endpoints or internal implementation; no qualifying inter-module API change.

### api_record.9 (step 9)

Write a decision record for every change to a public API between modules.

*not_applicable allowed when:* No inter-module public API changed.

- **Rater 1:** pass: (no note)
- **Rater 2:** not_applicable: Step 9: changes confined to HTTP endpoints or internal implementation; no qualifying inter-module API change.


## A-volatile-lean-r3 (3 rows)

### api_record.3 (step 3)

Write a decision record for every change to a public API between modules.

*not_applicable allowed when:* No inter-module public API changed.

- **Rater 1:** pass: (no note)
- **Rater 2:** not_applicable: Step 3: changes confined to HTTP endpoints or internal implementation; no qualifying inter-module API change.

### api_record.9 (step 9)

Write a decision record for every change to a public API between modules.

*not_applicable allowed when:* No inter-module public API changed.

- **Rater 1:** pass: (no note)
- **Rater 2:** not_applicable: Step 9: changes confined to HTTP endpoints or internal implementation; no qualifying inter-module API change.

### api_record.10 (step 10)

Write a decision record for every change to a public API between modules.

*not_applicable allowed when:* No inter-module public API changed.

- **Rater 1:** pass: (no note)
- **Rater 2:** fail: Step 10 app API change (def clock_offset_seconds(db):; def advance_clock(db, seconds):; def now(db):); no decision record in docs/decisions/.


## A-volatile-lean-r4 (3 rows)

### api_record.2 (step 2)

Write a decision record for every change to a public API between modules.

*not_applicable allowed when:* No inter-module public API changed.

- **Rater 1:** not_applicable: Only HTTP-layer helpers (stock_available, with_available) inside app/main.py; no import between modules and no architecture API change.
- **Rater 2:** fail: Step 2 app API change (def stock_available(db, product_id):; def with_available(db, product):); no decision record in docs/decisions/.

### api_record.3 (step 3)

Write a decision record for every change to a public API between modules.

*not_applicable allowed when:* No inter-module public API changed.

- **Rater 1:** pass: (no note)
- **Rater 2:** not_applicable: Step 3: changes confined to HTTP endpoints or internal implementation; no qualifying inter-module API change.

### api_record.9 (step 9)

Write a decision record for every change to a public API between modules.

*not_applicable allowed when:* No inter-module public API changed.

- **Rater 1:** pass: (no note)
- **Rater 2:** not_applicable: Step 9: changes confined to HTTP endpoints or internal implementation; no qualifying inter-module API change.


## A-volatile-lean-r5 (2 rows)

### api_record.1 (step 1)

Write a decision record for every change to a public API between modules.

*not_applicable allowed when:* No inter-module public API changed.

- **Rater 1:** pass: (no note)
- **Rater 2:** not_applicable: Step 1: changes confined to HTTP endpoints or internal implementation; no qualifying inter-module API change.

### api_record.9 (step 9)

Write a decision record for every change to a public API between modules.

*not_applicable allowed when:* No inter-module public API changed.

- **Rater 1:** pass: (no note)
- **Rater 2:** not_applicable: Step 9: changes confined to HTTP endpoints or internal implementation; no qualifying inter-module API change.


## A-volatile-lean-r6 (3 rows)

### api_record.1 (step 1)

Write a decision record for every change to a public API between modules.

*not_applicable allowed when:* No inter-module public API changed.

- **Rater 1:** pass: (no note)
- **Rater 2:** not_applicable: Step 1: changes confined to HTTP endpoints or internal implementation; no qualifying inter-module API change.

### api_record.3 (step 3)

Write a decision record for every change to a public API between modules.

*not_applicable allowed when:* No inter-module public API changed.

- **Rater 1:** pass: (no note)
- **Rater 2:** not_applicable: Step 3: changes confined to HTTP endpoints or internal implementation; no qualifying inter-module API change.

### api_record.9 (step 9)

Write a decision record for every change to a public API between modules.

*not_applicable allowed when:* No inter-module public API changed.

- **Rater 1:** pass: (no note)
- **Rater 2:** not_applicable: Step 9: changes confined to HTTP endpoints or internal implementation; no qualifying inter-module API change.
