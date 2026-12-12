# Task WP5: Hidden tests, reference solutions, infrastructure checks

**CR texts in `crs/` approved by the owner on 3 Dec 2026.** Write the hidden tests now (they need only `contracts/http_api.md` and the interface blocks). Reference patches need the codebases: A tracks once WP3 is merged, the B track and repayments once WP4 is merged.

Context: PROTOCOL "Change requests", "Test neutrality and determinism", "Infrastructure acceptance checks (CR7 and CR8)", "Experiment B" (repayment CRs); BUILD_PLAN WP5. Contracts: `contracts/cr_schema.json`, `contracts/http_api.md`.

You own: `hidden/tests/`, `hidden/reference/`, `hidden/infra_checks/`, `hidden/validate_track.py`.

## Build

- CR texts are in `crs/` (approved). Read `prereg/decisions.md` D-003 (test clock, environment, per-track A10 patches).
- Answer to your A08v question (D-005): the protocol now follows the CR. `hidden/infra_checks/A08v.py` inspects the stored PostgreSQL records against the paid orders (plus the ID-only negative fixture); the export is covered by the ordinary HTTP tests of A08v and earlier CRs.
- Answer to your cumulative-tests question (D-006): yes. Earlier tests check their behaviour in the form that survives every later CR of the same sequence, accepting the later shape where a later CR changes an output; the later CR's tests enforce the new shape independently. WP3 is merged into main (merge main into your branch). WP4 is being reviewed; do the B reference patches after the lead merges it.
- 4–6 pytest tests per CR, HTTP only (`httpx` against `BASE_URL`), using only `http_api.md` and the `interface` blocks of this and earlier CRs. Never import application code. Each test creates its own data.
- Reference solution per CR as a git patch, applied in sequence: A volatile track and A stable track from `codebases/a_skeleton`; B track from `codebases/b_c0`. Repayment CRs R-D1..R-D3 are applied to the matching D-only codebase: tests check behaviour unchanged and `debt_signatures` resolved.
- `hidden/infra_checks/A07v.py` (lifecycle contract) and `A08v.py` (mapping contract, including the ID-only negative fixture, which must fail).
- `hidden/validate_track.py`: for every CR, its tests fail on the state before its patch and pass after; all earlier CRs' tests still pass.

## Done when

`uv run python hidden/validate_track.py --all` is green for both A tracks, the B track and the three repayments; the A08v ID-only fixture fails as required; neutrality review sheet `hidden/REVIEW.md` lists every test file for the two human reviewers.
