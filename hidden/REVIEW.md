# WP5 neutrality review

Both reviewers independently check public API use, fixture isolation,
determinism, and compatibility with later CRs. The infrastructure files use
only the lifecycle or mapping details permitted by their contracts.

| File | Reviewer 1 | Reviewer 2 |
| --- | --- | --- |
| [test_A01.py](tests/a/test_A01.py) | Pass | Pass |
| [test_A02.py](tests/a/test_A02.py) | Pass | Pass |
| [test_A03.py](tests/a/test_A03.py) | Fix: `test_history_newest_first` – Sort parsed instants before breaking ties by ID. ISO 8601 UTC permits equivalent spellings and variable fractional precision, so sorting timestamp strings can give a different order. | Pass |
| [test_A04.py](tests/a/test_A04.py) | Pass | Pass |
| [test_A05s.py](tests/a/test_A05s.py) | Pass | Pass |
| [test_A05v.py](tests/a/test_A05v.py) | Fix: `test_older_warehouse_is_used_first` – The expected balances assume the first warehouse created has the lower ID. A05v specifies allocation by numeric ID. Sort the two returned IDs before assigning the expected balances. | Pass |
| [test_A06s.py](tests/a/test_A06s.py) | Pass | Pass |
| [test_A06v.py](tests/a/test_A06v.py) | Pass | Pass |
| [test_A07s.py](tests/a/test_A07s.py) | Fix: `test_invoice_text_identifies_the_order_and_items` – The quantity regex rejects labels such as x7 or 7pcs. A07s specifies the quantity without prescribing word boundaries. The test also omits the required item prices. | Fix: test_invoice_text_identifies_the_order_and_items – an invoice can omit both item prices and pass. Check each item's price alongside its name without requiring a particular layout. |
| [test_A07v.py](tests/a/test_A07v.py) | Pass | Pass |
| [test_A08s.py](tests/a/test_A08s.py) | Pass | Pass |
| [test_A08v.py](tests/a/test_A08v.py) | Pass | Pass |
| [test_A09s.py](tests/a/test_A09s.py) | Fix: `test_subscribers_are_ordered_by_customer` – The expected list uses creation order. A09s requires ascending customer_id. Compare with sorted(ids). | Pass |
| [test_A09v.py](tests/a/test_A09v.py) | Pass | Pass |
| [test_A10.py](tests/a/test_A10.py) | Pass | Pass |
| [test_B01.py](tests/b/test_B01.py) | Pass | Pass |
| [test_B02.py](tests/b/test_B02.py) | Pass | Pass |
| [test_B03.py](tests/b/test_B03.py) | Pass | Pass |
| [test_B04.py](tests/b/test_B04.py) | Fix: `test_export_has_vat_columns` – The B09 header passes even at B04, where the seven-column header is mandatory. Select the expected header using the active CR stage. | Fix: test_export_has_vat_columns – the B09 header passes even at B04, when the seven-column header is required. Select the expected header using the active CRs. |
| [test_B05.py](tests/b/test_B05.py) | Fix: `test_falls_back_to_other_regions_in_id_order` – The expected balances assume the west warehouse has a lower ID than the central warehouse because it was created first. Compute the expected fallback from their returned IDs. | Pass |
| [test_B06.py](tests/b/test_B06.py) | Pass | Pass |
| [test_B07.py](tests/b/test_B07.py) | Pass | Pass |
| [test_B08.py](tests/b/test_B08.py) | Pass | Pass |
| [test_B09.py](tests/b/test_B09.py) | Fix: `test_export_rows_are_sorted` – Compare booked_at as parsed instants. Lexical order of permitted ISO 8601 UTC spellings can differ from time order. | Pass |
| [test_B10.py](tests/b/test_B10.py) | Pass | Fix: test_callback_rejects_signature_for_another_payment – a callback can return 401 after settling the target payment and pass. Read that payment back and check that it is still unsettled. |
| [test_R-D1.py](tests/b/test_R-D1.py) | Pass | Pass |
| [test_R-D2.py](tests/b/test_R-D2.py) | Pass | Pass |
| [test_R-D3.py](tests/b/test_R-D3.py) | Fix: `test_export_orders_bookings_by_time_and_reference` – Sorting raw ISO 8601 strings can reject chronological output when timestamp precision varies. Parse booked_at before comparing. | Fix: test_export_is_csv – checking the first header field and decoding rows cannot detect a change from CRLF to LF. Compare a controlled export with the pre-repayment bytes at the repayment step. |
| [A07v.py](infra_checks/A07v.py) | Fix: `test_payments_restart` – Requires payment history reads to fail during downtime. A shop may still serve history while processing is stopped. The 0.5-second recovery probe can also reject a response within the contractual ten seconds. A restarted process can legally reuse a PID. | Fix: test_payments_restart – a shop-served history GET can return 200 before the worker is ready, triggering an immediate charge and false failure. Probe processing readiness within the ten-second deadline. |
| [A08v.py](infra_checks/A08v.py) | Fix: `test_company_database_contains_full_bookings` – An empty mapping file containing {} passes the mapping assertion, and hard-coded field copying can satisfy the record comparison. The contract requires the adapter to read and apply the mapping. | Fix: test_company_database_contains_full_bookings – an unrelated nonempty mapping passes with hard-coded bookings, and expected historical bookings depend on earlier tests' entries. Validate the declared mapping and scope comparisons to independently known fixtures. |
| [conftest.py](tests/conftest.py) | Pass | Fix: Shop.customer – using the full test name in the email produces local parts longer than 64 characters, including in B08. Use a short deterministic identifier so valid email validation can pass. |

## Responses to Reviewer 1 (4 Dec 2026)

| File | Response |
| --- | --- |
| test_A03.py | Fixed: `created_at` parsed before sorting. |
| test_A05v.py | Fixed: the two warehouse IDs are sorted before the expected balances are assigned. |
| test_A07s.py | Quantity fixed: digit boundaries (`(?<!\d)7(?!\d)`) instead of word boundaries, so `x7` and `7pcs` pass. Item prices not added: the interface fixes a text format only for the total, so a price check would require a format the agent was never given. |
| test_A09s.py | Fixed: compared with `sorted(ids)`. |
| test_B04.py | Not changed. The test cannot know which step it runs at, because the harness passes no stage to the tests. Accepting B09's header at B04 only matters if an agent invents B09's format before B09 exists; the VAT tests still check every value. |
| test_B05.py | Fixed: the fallback expectation uses the sorted IDs of the two other-region warehouses. |
| test_B09.py | Fixed: `booked_at` parsed before sorting. |
| test_R-D3.py | Fixed: `booked_at` parsed before sorting. |
| A07v.py | Fixed, all three points. During the downtime the check now requires that a new payment is not processed, instead of requiring that payment-history reads fail: the dev run r4 (D-013) built a separate payments process but served the history from the shop's database, a design the contract allows, and failed only on this probe. The recovery probe's timeout is the time left until the 10-second deadline instead of 0.5 seconds. The new-PID-differs assertion is removed; recovery after the restart already shows a new process. |
| A08v.py | Partly fixed: an empty mapping file now fails. Not added: proving that the adapter applies the mapping would mean editing the file and restarting the system during the check, which neither the contract nor the protocol describes; the protocol fixes the check as comparing reference, amount and currency of every stored record. |

## Responses to Reviewer 2 (4 Dec 2026)

| File | Response |
| --- | --- |
| test_A07s.py | Fixed (both reviewers): each item's price must appear, as unit or line amount with two decimals (`4.89` or `4,89`), in any layout. The reference solution now prints unit prices, as the CR text asks. |
| test_B04.py | Fixed (both reviewers): the evaluator now passes the evaluated CR ids to the test process only (`TEAM8_ACTIVE_CRS`; the system under test never sees it). Before B09 the seven-column header is required, from B09 on the ten-column one. This replaces the response to Reviewer 1. |
| test_B10.py | Fixed: after the rejected callback, the payment is read back and must still be unsettled. |
| test_R-D3.py | Fixed: `test_export_is_csv` now checks the bytes the original script writes: CRLF line ends throughout (csv module default) and one of the three known headers exactly. A comparison with the pre-repayment export itself is not possible, because the tests see only the snapshot under evaluation. |
| A07v.py | Fixed: recovery is probed by the payment itself, retried until the 10-second deadline; an attempt whose answer was lost counts if the order is paid. This also covers Reviewer 1's point. |
| A08v.py | Partly fixed (both reviewers): the mapping must be non-empty and mention `total_cents` and `amount_cents` (in either direction). Comparing only the check's own fixtures is not adopted: the contract says every accounting entry is stored in PostgreSQL, so the check compares every entry the system lists against its order; the test order is fixed and identical for all groups, so the result does not depend on chance. |
| conftest.py | Fixed: the email local part is a 17-character hash of the test name, deterministic and within the 64-character limit. |
