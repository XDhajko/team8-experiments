# Fidelity pilot: rows to settle together (rater 1 and rater 2)

For each row, agree on one rating (pass / fail / not_applicable, the last only where the row allows it), write it in that run's `consensus.csv` (rating column, blank rows only) and add a short reason in notes. Rows you already agree on are prefilled. Use the same evidence.md as before.


## pilot-A-volatile-agile-r1 (8 rows)

### test_first.4 (step 4)

Write a test and run pytest failing before the first source edit.

*not_applicable not allowed*

- **Rater 1:** fail: changes to test but no test before editing app file
- **Rater 2:** pass: Pytest output at call 5 shows the new tests red before the implementation edit at call 6.

### test_first.5 (step 5)

Write a test and run pytest failing before the first source edit.

*not_applicable not allowed*

- **Rater 1:** fail: changes to test but no test before editing app file
- **Rater 2:** pass: Pytest output at call 5 shows the new tests red before the implementation edit at call 7.

### test_first.6 (step 6)

Write a test and run pytest failing before the first source edit.

*not_applicable not allowed*

- **Rater 1:** fail: changes to test but no test before editing app file
- **Rater 2:** pass: Pytest output at call 6 shows the new tests red before the implementation edit at call 7.

### refactoring.1 (step 1)

Log behaviour-preserving refactoring with tests green before and after, or record that refactoring was unnecessary with a reason.

*not_applicable not allowed*

- **Rater 1:** fail: i see not test ran after  and before i found only failed one altough i am not sure there is something telling passed so maybe
- **Rater 2:** pass: 45 tests passed before and after the discount calculation cleanup (calls 5 and 7).

### refactoring.3 (step 3)

Log behaviour-preserving refactoring with tests green before and after, or record that refactoring was unnecessary with a reason.

*not_applicable not allowed*

- **Rater 1:** pass: (no note)
- **Rater 2:** fail: The logged fetch_orders extraction was in place before the first 52-pass run at call 9. Only a test was tidied afterward.

### refactoring.4 (step 4)

Log behaviour-preserving refactoring with tests green before and after, or record that refactoring was unnecessary with a reason.

*not_applicable not allowed*

- **Rater 1:** pass: pass but not sure about the test run before it
- **Rater 2:** fail: The logged payment helpers were already in place at the first 66-pass run. The later confirm-handler readability edit is absent from the log.

### refactoring.7 (step 7)

Log behaviour-preserving refactoring with tests green before and after, or record that refactoring was unnecessary with a reason.

*not_applicable not allowed*

- **Rater 1:** pass: (no note)
- **Rater 2:** fail: The shared-code and payment extractions followed the red restart run at call 8. The first green run with that test was call 14.

### refactoring.10 (step 10)

Log behaviour-preserving refactoring with tests green before and after, or record that refactoring was unnecessary with a reason.

*not_applicable not allowed*

- **Rater 1:** fail: no clean test before wiritng into log clean after though
- **Rater 2:** pass: The log explains that expiry is centralized and each payment guard sits beside the existing status check.


## pilot-A-volatile-agile-r2 (10 rows)

### test_first.3 (step 3)

Write a test and run pytest failing before the first source edit.

*not_applicable not allowed*

- **Rater 1:** fail: no test were done or real changes even
- **Rater 2:** pass: Pytest output at call 17 shows the new tests red before the implementation edit at call 18.

### test_first.5 (step 5)

Write a test and run pytest failing before the first source edit.

*not_applicable not allowed*

- **Rater 1:** fail: no changes to app but otherwise its pass
- **Rater 2:** pass: Pytest output at call 10 shows the new tests red before the implementation edit at call 11.

### test_first.9 (step 9)

Write a test and run pytest failing before the first source edit.

*not_applicable not allowed*

- **Rater 1:** fail: no test run before edit of app
- **Rater 2:** pass: Pytest output at call 16 shows the new tests red before the implementation edit at call 17.

### refactoring.1 (step 1)

Log behaviour-preserving refactoring with tests green before and after, or record that refactoring was unnecessary with a reason.

*not_applicable not allowed*

- **Rater 1:** pass: (no note)
- **Rater 2:** fail: The order_view extraction was part of implementing discounts after the red run. All 47 tests first passed after the extraction at call 15.

### refactoring.3 (step 3)

Log behaviour-preserving refactoring with tests green before and after, or record that refactoring was unnecessary with a reason.

*not_applicable not allowed*

- **Rater 1:** fail: no tests
- **Rater 2:** pass: The log explains that the new lookup reuses order_view and duplicates no order-building logic.

### refactoring.5 (step 5)

Log behaviour-preserving refactoring with tests green before and after, or record that refactoring was unnecessary with a reason.

*not_applicable not allowed*

- **Rater 1:** pass: (no note)
- **Rater 2:** fail: The warehouse helpers were added while the suite was red. At the first 77-pass run they were already in place.

### refactoring.6 (step 6)

Log behaviour-preserving refactoring with tests green before and after, or record that refactoring was unnecessary with a reason.

*not_applicable not allowed*

- **Rater 1:** pass: (no note)
- **Rater 2:** fail: Calls 22 and 24 bracket an unused-parameter removal and helper rename. The log describes the earlier pricing implementation and omits those edits.

### refactoring.7 (step 7)

Log behaviour-preserving refactoring with tests green before and after, or record that refactoring was unnecessary with a reason.

*not_applicable not allowed*

- **Rater 1:** pass: (no note)
- **Rater 2:** fail: The service split followed two failing restart tests. Both first passed after the split at call 23.

### refactoring.8 (step 8)

Log behaviour-preserving refactoring with tests green before and after, or record that refactoring was unnecessary with a reason.

*not_applicable not allowed*

- **Rater 1:** pass: (no note)
- **Rater 2:** fail: The accounting adapter was introduced while its tests failed. After all 110 passed the agent checked imports and made no further source edit.

### refactoring.10 (step 10)

Log behaviour-preserving refactoring with tests green before and after, or record that refactoring was unnecessary with a reason.

*not_applicable not allowed*

- **Rater 1:** pass: (no note)
- **Rater 2:** fail: The logged stock and clock extractions preceded the first 144-pass run. Only unused imports were removed between the green runs and the log omits that cleanup.


## pilot-A-volatile-bduf-r1 (2 rows)

### design_update.9 (step 9)

Update the phase-0 design in the same CR as a module or class addition or rename, or schema, database or deployment change.

*not_applicable allowed when:* No qualifying change in this CR.

- **Rater 1:** not_applicable: no changes even to functions
- **Rater 2:** pass: The design changes with the guest buyer fields and nullable customer reference.

### design_update.10 (step 10)

Update the phase-0 design in the same CR as a module or class addition or rename, or schema, database or deployment change.

*not_applicable allowed when:* No qualifying change in this CR.

- **Rater 1:** fail: I did not find common.py in docs/diff
- **Rater 2:** pass: The design records the test clock and order expiry alongside the migration.


## pilot-A-volatile-bduf-r2 (2 rows)

### deployment.0 (step 0)

Phase 0 names the deployment model.

*not_applicable not allowed*

- **Rater 1:** fail: (no note)
- **Rater 2:** pass: One uvicorn worker serves the shop with separate one-shot migration and seed scripts.

### coverage.10 (step 10)

At least 80% of code modules appear in the design.

*not_applicable not allowed*

- **Rater 1:** fail: it differs somehwhat from hte proposed design
- **Rater 2:** pass: At least 20 of the 21 listed modules appear by filename within the matching package or by full path. The accounting database helper is the exception.


## pilot-A-volatile-lean-r1 (2 rows)

### deferrals.0 (step 0)

Phase 0 lists deferred decisions with their triggers.

*not_applicable not allowed*

- **Rater 1:** fail: I dont see deffered decisions only decisions taken now
- **Rater 2:** pass: Section 6 pairs deferred decisions with trigger events.

### api_record.4 (step 4)

Write a decision record for every change to a public API between modules.

*not_applicable allowed when:* No inter-module public API changed.

- **Rater 1:** pass: (no note)
- **Rater 2:** fail: DEC-16 records settlement through Orders.mark_paid and Accounting.record_payment but omits the new Orders.get_payable lookup called by Payments.


## pilot-A-volatile-lean-r2 (5 rows)

### api_record.1 (step 1)

Write a decision record for every change to a public API between modules.

*not_applicable allowed when:* No inter-module public API changed.

- **Rater 1:** not_applicable: (no note)
- **Rater 2:** pass: DEC-11 records the new order amounts and optional discount code and identifies total_cents as the payable amount.

### api_record.4 (step 4)

Write a decision record for every change to a public API between modules.

*not_applicable allowed when:* No inter-module public API changed.

- **Rater 1:** not_applicable: (no note)
- **Rater 2:** pass: DEC-14 records the transfer operations and settlement calls into Orders and Accounting.

### api_record.5 (step 5)

Write a decision record for every change to a public API between modules.

*not_applicable allowed when:* No inter-module public API changed.

- **Rater 1:** not_applicable: (no note)
- **Rater 2:** pass: DEC-15 records the allocations Stock.reserve returns to Orders and the Stock.release input.

### api_record.6 (step 6)

Write a decision record for every change to a public API between modules.

*not_applicable allowed when:* No inter-module public API changed.

- **Rater 1:** not_applicable: (no note)
- **Rater 2:** pass: DEC-17 records currency-aware pricing and the Orders placement contract.

### api_record.9 (step 9)

Write a decision record for every change to a public API between modules.

*not_applicable allowed when:* No inter-module public API changed.

- **Rater 1:** not_applicable: (no note)
- **Rater 2:** pass: DEC-20 records the registered-or-guest placement contract and resulting order shape.
