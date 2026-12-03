# WP7 done

Implemented the SQL, import boundary, complexity, size, and debt-status checkers. `run_all.structure` returns the frozen structure block for A and B. `run_all.b_block` supplies D1–D3 for the harness to combine with its separately scored security field.

`uv run pytest tests/checkers` passed all 28 tests. The fixtures verify each of the ten planted and ten clean cases per checker, check the exact complexity and line counts, and validate both structure shapes against the log schema. A read-only check on the five WP4 snapshots returned the expected debt items for C0, each single-debt variant, and C-debt.

Complexity and LOC cover Python files in the snapshot outside hidden directories. The empty B SQL denominator yields null. D2 reads `uv.lock` and treats absent paylib as resolved. D3 follows statically identifiable FastAPI routes and helper calls, so dynamic route registration and runtime call targets can be missed.
