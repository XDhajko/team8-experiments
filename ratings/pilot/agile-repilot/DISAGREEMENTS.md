# Agile re-pilot: rows to settle together (rater 1 and rater 2)

Agree on one rating per row, write it in that run's `consensus.csv` (blank rows only) with a short reason in notes. Agreed rows are prefilled.


## pilot-A-volatile-agile-r1

### refactoring.9 (step 9)

Log behaviour-preserving refactoring with tests green before and after, or record that refactoring was unnecessary with a reason.

- **Rater 1:** pass: Cleaned up guest handling in create_order and order_document with tests green before and after (109 passed), and logged it.
- **Rater 2:** fail: Call 44 simplified the guest fields after green, but the entry also credits this refactor with extracting order_document. That helper was already shared at the start of the step.


## pilot-A-volatile-agile-r2

### refactoring.6 (step 6)

Log behaviour-preserving refactoring with tests green before and after, or record that refactoring was unnecessary with a reason.

- **Rater 1:** pass: Refactored product response building into product_view and product_prices with tests green before and after (92 passed), and logged it.
- **Rater 2:** fail: The log credits the shared pricing code to the refactor. The product view and pricing changes were already implemented before call 10 went green. The later edit simplified the create_product response.

### refactoring.7 (step 7)

Log behaviour-preserving refactoring with tests green before and after, or record that refactoring was unnecessary with a reason.

- **Rater 1:** pass: Logged no refactoring needed in refactoring-log.md with a clear reason.
- **Rater 2:** fail: The log gives the service split and shared-helper moves as its reason. Those moves began at call 8 after three restart tests failed, and the suite first passed at call 19.
