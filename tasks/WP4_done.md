# WP4 complete

C0 implements the WP3 HTTP contract in five SQLite-backed domain packages with
owned migrations. Three independently applicable Git patches seed direct stock
SQL in orders, paylib 1, and a standalone accounting export. The variant builder
applies those patches to C0 and materializes all four derived codebases.

Both paylib wheels are built reproducibly and included in every B codebase.
The host-side check inspects the installed library for callback signature
verification support. It fails on D2-only and C-debt.

`uv run pytest codebases/tests_b` verifies the Git diff stats and exact trees,
checks the manifest signatures and installed library, runs the same 102 visible
tests in each B codebase, and compares HTTP response bodies with WP3 byte for
byte using fixed timestamps. The comparison includes the CSV export.

C0 contains 1,502 lines across Python, SQL, shell scripts, and visible tests.
