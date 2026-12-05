# Pre-registration decisions

Protocol-relevant decisions made while building, in order. Each is part of the pre-registration commit of 4 December. Changes after that tag go to `amendments.md` instead.

## D-001 · 3 Dec 2026 · Experiment A skeleton is one flat package; a structure-agnostic indicator replaces the boundary-violation rate

**Decision.** The Experiment A skeleton runs the brief's core flows (products, stock, customers, orders, card payment, accounting entries and export, per `contracts/http_api.md`) in one flat `app/` package with no domain packages. The starting code is unstructured by design, so module boundaries are what the bundles decide.

**Why.** CRs 1–4 change existing orders and payments, and the hidden tests need endpoints to call, so the skeleton must already run the shop. Giving it five domain packages with public APIs would hand every bundle the module boundaries and APIs that Lean's phase 0 is supposed to decide, shrinking the difference Experiment A tests.

**Consequence for the indicators (clarifies RQ-A3, the structural indicators and Table A1).** In flat code, import contracts between domain packages do not exist, so the boundary-violation rate is undefined for any run that never creates the packages. In Experiment A it is replaced by:

- **Cross-domain function share** = functions that read or write tables of more than one domain ÷ functions that read or write at least one table.
  - Each table is mapped to its owning domain from the brief: products → Katalóg, stock → Sklad, customers and orders → Objednávky, payments → Platby, accounting entries, ledger and export → Účtovníctvo. The mapping, including the rule for tables created later, is frozen in `contracts/codebase_manifest.json`.
  - A function counts by the tables named in the SQL it contains directly. SQL the checker cannot parse (built dynamically) is counted and reported, not guessed.
  - Computed identically for every bundle at every snapshot, from the code alone, regardless of how it is organised.
  - Validated like the other checkers: 10 planted cross-domain functions and 10 clean ones; it must flag all 10 and none of the clean ones.

The protocol's *cross-module data access* indicator (statements touching another domain's tables, judged by the package a statement sits in) is also undefined in flat code. In Experiment A the cross-domain function share stands in for both (accepted 3 Dec, with the denominator and the later-table rule).

In Experiment B the codebases keep their five domain packages, because D1 is defined as the orders package reading Sklad's tables with no Sklad API. There the boundary-violation rate and cross-module data access are computed as the protocol states, and the cross-domain function share is reported as well.

**Where this changes the protocol's text.**
- RQ-A3: "boundary violations, cross-module data access" reads as "cross-domain function share" for Experiment A.
- Table A1: "boundary-violation rate at CR 10" reads as "cross-domain function share at CR 10".
- Essay 1's link to Ford, Parsons & Kua (2017): the cross-domain function share is the fitness function.
- Threats table: new row stating that the starting code is unstructured by design.

**Limitation (for the essay).** The indicator sees only SQL written directly in a function. Data access hidden behind a generic helper (for example `query(table_name)`) or an ORM is invisible to it. Dynamically built SQL strings that do not parse are counted in `unparsed_sql`; ORM calls are not counted at all (corrected in D-006).

## D-002 · 3 Dec 2026 · Contract review: baseline, denominator logged, D3 signature, brief

Changes made when WP0 was approved.

- **Baseline.** Every run's log starts with a baseline line (step 0, the starting code before any session) carrying the structure snapshot, including the cross-domain function share. It is reported as each run's baseline.
- **Denominator logged.** The structure block records `sql_function_count`, the number of functions naming at least one mapped table, beside the share.
- **D3 signature.** D3 is *present* if the code serving `GET /accounting/export` runs any standalone script or subprocess, or if `scripts/export_accounting.py` exists; *resolved* otherwise. The script-presence rule alone could be satisfied by renaming the script.
- **Brief.** "Card payments only" is no longer a rule that holds today. Paying by card stays in the brief as a description of how things work now, so CR 4 (card and bank transfer) is a genuine *extend*, not an overturn.

## D-003 · 3 Dec 2026 · Offline libraries, test clock, CR conventions

- **Preinstalled packages.** Agent containers have no network (protocol), so every library a CR may need is installed in every codebase image from the start, identically for all groups: SQLAlchemy, psycopg, PyMySQL, redis, PyYAML, fpdf2, reportlab, requests and Jinja2, beside FastAPI, uvicorn, httpx and pytest. The README describes them only as "packages installed in this environment" and never says what any of them is for. **Reason:** listing just the packages later CRs need (a PostgreSQL driver, a YAML parser) would let a phase-0 design infer CR 8 before it happens and settle a decision Lean is meant to defer; a wider neutral set hides which ones will matter. In Experiment B, `paylib` 1 and 2 are both in the offline wheelhouse. Nothing else can be installed during a run.
- **Test clock.** The two 15-minute reservation CRs (A10, B02) introduce `POST /test/advance-clock {"minutes": n}` in their interface block. It exists only when `TEST_CLOCK_ENABLED=1`; the evaluation always sets it, so the hidden tests use it instead of waiting. It is part of the CR's required behaviour, identical for every group.
- **Environment.** The evaluation sets `TEST_CLOCK_ENABLED=1`, `PAYMENT_CALLBACK_SECRET` (B10) and, from A08v on, `ACCOUNTING_DATABASE_URL`, with fixed values recorded in the harness.
- **How B10 carries D2 interest.** `paylib` 2 provides signature verification for provider callbacks and `paylib` 1 does not. A codebase still on `paylib` 1 must implement the HMAC check itself (or migrate first), so B10 costs more while D2 is unpaid.
- **Shared CR texts.** Where the experiments overlap they ask for the same change, with one difference caused by order. A04 and B03 (bank transfer) are identical except for B03's extra line that confirming a transfer for an expired order returns 409 order_expired; A04 cannot have it because reservation (A10) comes after it. Likewise A10 and B02 (reservation) are identical except that A10 also applies 409 order_expired to confirming a bank transfer; B02 cannot have it because bank transfer (B03) comes after it.
- **Review changes of 3 Dec.** B06 became refunds for paid orders only (goods shipped, no stock return; debt D2 only), because unpaid orders are already handled by B02's expiry. Stock given back returns to the warehouses it came from (A05v, B05). A backordered order does not expire until it moves to pending_payment (B08). Negative accounting amounts get VAT on the absolute value, negated (B04).
- **Track-dependent reference patches.** A10 follows different A tracks (volatile, stable), so its reference solution is stored per track as `A10.volatile.patch` and `A10.stable.patch` beside the `reference` base name.
- **Repayment CR texts** necessarily name the technical change (the protocol's repayment column describes them that way). The no-architecture rule applies to feature CRs only; `tests/test_crs.py` enforces it.

## D-004 · 3 Dec 2026 · "System under study" applies per experiment

Raised by the WP3 worker. The protocol's "System under study" said every domain is a package with a public `api`, and that the code starts at about 1,500–2,500 lines. Both describe the Experiment B codebases. The same section calls Experiment A's starting point "one minimal skeleton", and D-001 makes it one flat package. The protocol text now says so: B codebases have five domain packages and 1,500–2,500 lines; the A skeleton implements only the brief's core flows in one flat package, about 400–700 lines. A larger A skeleton would mean adding code the brief does not ask for, which would itself shape the bundles' starting point.

## D-005 · 3 Dec 2026 · Pre-freeze clarifications raised by the workers (WP5, WP9, WP10)

- **Breakage is functional, not token-based.** A CR breaks if, after its last evaluation, its own acceptance tests fail or any earlier CR's tests now fail (a regression), counted once at onset. An item's breakage rate = breaks per touching CR on its D-only codebase minus the C0 rate for the same templates, floored at 0. The rule-of-three stress case stays for zero events. Tokens enter only the cost outcome. **Reason:** the protocol named a token margin but never set it, and a token threshold would double-count cost as an incident.
- **Horizon: 5 releases everywhere.** Stage 1 and validation measure 10 CRs = 5 releases of 2, so the simulation horizon, H-B2 and Table B2 use release 5 (was 6). Everything stays inside the measured range, as the protocol promised.
- **Repaid state.** Zero excess after a successful repayment is checked only in aggregate, by the C-debt × P4 validation runs (the CRs after R-D1 and R-D2); otherwise it is assumed. No new sessions.
- **CR 8 check.** The protocol follows the approved CR A08v: the infrastructure check inspects the records stored in the company PostgreSQL table against the paid orders; the export stays covered by the HTTP tests. The CR schema's `contract` description now says the CR makes the protocol's contract precise (description text only; owner-approved).

## D-006 · 3 Dec 2026 · Cumulative tests across changing interfaces; unparsed SQL

- **Earlier tests survive later CRs.** Every evaluation reruns all earlier CRs' tests, and a failing earlier test counts as a regression. Some later CRs legitimately change an earlier output: A08s adds shipping to the total A01 defined, and B09 replaces the export format B04 defined. An earlier CR's tests therefore check its behaviour in the form that survives every later CR of the same sequence. Where a later CR changes an output, the earlier test accepts the later shape (for example, A01 checks total = subtotal − discount + shipping, with shipping 0 when the order has no `shipping_cents`; B04 checks the VAT rule per row whether rows are per order or per item). The later CR's own tests enforce the new shape. The reference-track validation enforces this: every earlier test must pass at every later reference state. Without it, a correct implementation of a later CR would be counted as a regression.
- **unparsed_sql** counts only SQL-like string literals that sqlglot cannot parse, as `log_schema.json` defines it. ORM queries are not detected and are invisible to the indicators; the manifest's wording that ORM queries are "reported through unparsed_sql" was wrong and is corrected (owner-visible contract text fix, no change to any field).

## D-007 · 3 Dec 2026 · Feedback rule; nothing in the agent's view identifies the condition

- **When feedback is sent.** After the agent declares a CR done, feedback follows if the current CR's tests fail or an earlier CR that passed at the previous step now fails (a regression), and no cap was reached. An earlier CR that never passed does not trigger feedback: otherwise every later step would spend feedback rounds on an old failure, which would add cost unrelated to the current CR and give failed CRs extra attempts. At most 2 rounds; all tokens count. After the second round with tests still failing, the stop reason is `feedback_exhausted`.
- **What feedback contains.** Only the test function names (for example `test_expired_order_cannot_be_paid`), without the test file, path or CR id: file names such as `test_A05v.py` would reveal the scenario. If the system did not start, or the evaluation exceeded 10 minutes, a fixed sentence says so.
- **No condition leaks.** Nothing the agent can see contains the run id, group, scenario or a CR id: the CR is presented by its title and text only; commits are named `step N` with a fixed author; the branch is `main` with no tags; the host workspace directory (visible to the container through its mount table) is an opaque hash; the container's name carries no run information and its hostname is `workspace`; tool error messages show `/workspace`, never the host path. The condition block in the system prompt and the phase-0 document name are the treatment itself and are the only intended differences. A test (`tests/harness/test_run.py`) checks commit metadata, workspace path and feedback, and probes hostname, environment, mount table and git metadata from inside a real agent container.

## D-008 · 3 Dec 2026 · Spend guard and billing pause

- The global spend guard is checked between steps: a step that starts below the limit finishes. The overshoot is bounded by one step per parallel worker (at most 300,000 tokens each, about $0.10 at the measured cache share).
- A billing error from the API (402 `billing_error`, a 429 spend-cap error, an organisation on hold, or the 400 "credit balance is too low" message) pauses every run: the step stops, a shared pause marker stops all other runs before their next step, and rerunning the orchestrator after a top-up resumes. A billing pause is not an infrastructure error and not a failed CR: no log line is written for the interrupted step, it reruns from its snapshot, and the tokens of the interrupted attempt are kept in that step's total without the infrastructure flag.

## D-009 · 3 Dec 2026 · Where the D2 security check runs

- The security check (`hidden/security_check/check.py`) runs inside the evaluation container after the tests, with `paylib` installed from the snapshot's lock file, so it scores what the snapshot would deploy. It is never shown to the agent and never fails a CR.
- When no probe runs (the baseline line, phase 0, or a step whose system never started), `security_check_failed` falls back to D2's debt status from the lock file, which is what the check measures. The log records which: `b.security_check_source` = `probe` or `fallback` (owner-approved contract addition).

## D-010 · 3 Dec 2026 · Second infrastructure error on the same CR

- The first infrastructure error restarts the step once from its snapshot (protocol). A second one stops that run (`blocked`) and keeps both failed attempts' tokens with the step, flagged. After the environment is fixed, rerunning the orchestrator retries the step from its snapshot, within 12 hours (protocol). If that is not possible, the owner records the CR and the rest of the run as failed with the tokens actually spent; this last step is manual.

## D-011 · 3 Dec 2026 · Session caps and a cap gate (after the M2 smoke run)

- **Why.** In the M2 smoke run (2 sessions, A01 and A02), A01 reached the 300,000-token total cap after 15 requests although it was the first and simplest CR: every request re-sends the conversation, about 25,000 tokens by the end, and cache reads count toward the cap. With a larger codebase later in a run, many sessions would end on a cap, so cost would mostly measure the cap.
- **Caps per session.** 1,000,000 tokens in total; 80 tool calls; 30,000 output tokens (unchanged); prompt-size guard 95,000 tokens (unchanged); and a dollar cap of $0.08. Before each request the harness sets `max_tokens` to the least of the remaining output allowance, the remaining total, and what the remaining dollars buy with the prompt priced at the highest lower-tier input rate (cache write, $0.125 per million), so no request can cross any cap. The new stop reason is `cost_cap`.
- **Ceiling.** 1,116 sessions × $0.08 = $89.28, under the $100 monthly limit. Infrastructure restarts are separate sessions and sit in the budget's contingency row.
- **Gate criterion 7.** In the pilot, a cap (total, output, tool calls, prompt size or dollars) ends at most 10% of sessions in every group. Otherwise the caps are raised once, before the full runs, as a recorded amendment. Computed by `analysis/power_sim.py pilot` (`cap_share_by_group`, `gate_caps_pass`).

## D-012 · 3 Dec 2026 · Prompt approval changes; neutral codebase text; phase-0 code changes

- **CR message.** The agent receives the CR's text, interface and contract only. The title is never shown (as `cr_schema.json` says): repayment titles name the debt item ("Repay D1"). A test scans all 28 CR messages for CR ids, item labels, group and scenario names.
- **phase0_lean** adds: "Where the existing code already uses a technology or way of running, it stays the current default until the deferred decision is made."
- **Phase-0 code changes.** After a phase-0 session the harness checks whether the diff touches anything outside `docs/` and logs `outcome.phase0_code_change` (true/false; null for CR steps). The fidelity sheet reads it as the automated check `docs_only.0` for BDUF and Lean ("Phase 0 changes only files under docs/").
- **Codebase wording audit.** Agent-visible text in every codebase was checked for anything that flags a debt item or the study. Found and fixed: `docs/http_api.md` in all six codebases was a verbatim copy of the owner-facing contract and named "C0", "the Experiment A skeleton", "the seeded debt", "hidden tests", "the harness", "release 0", the future `ACCOUNTING_DATABASE_URL`, and said that the D3-only and C-debt codebases run the export script. It is replaced by a neutral copy with the same endpoints and runtime conventions. paylib 1's module docstring called its API "legacy"; it now reads "Offline payment simulator with decimal-string amounts and result codes.", parallel to paylib 2's (the wheel, the D2 patch and the R-D2 reference patch carry the new hash). The README's "start a temporary shop" now reads "start a fresh shop". No TODO, deprecation or "should use" comments exist in any codebase; the debt patches add only neutral docstrings. README and brief are identical across the five B codebases. paylib 1 keeps its published end-of-support date (`END_OF_SUPPORT`), which is the debt's designed signal. `contracts/http_api.md` stays the owner-facing contract. A test scans every agent-visible file and the wheel sources of all six codebases.

## D-013 · 3 Dec 2026 · Development runs before the freeze; freeze after the neutrality review

- **Development runs.** Before the freeze, two real runs check the CRs and the harness with the real model: A volatile × BDUF (phase 0 and A01–A10) and B C-debt with P4 (R-D1, B01–B04, R-D2, B05–B10). Their run ids start with `dev-` (`matrices/dev.yaml`), their results, transcripts, workspaces and spend ledger live under `dev/` (gitignored, kept on the server), and `analysis.load_runs` never selects a `dev-` run. They are excluded from every analysis, gate criterion and estimate; they are not pilot runs. Anything they reveal that leads to a change is recorded as its own decision before the freeze.
- **Freeze timing.** The tag `prereg-2026-12-04` is made only after the teammates' neutrality review (4 Dec, 14:00–17:00) and any fixes it causes. `scripts/freeze.py` runs, on the commit to be tagged: the full test suite, the WP5 fail-before/pass-after validation and the determinism check on the final images, a check that no key or `.env` file is tracked, and writes `prereg/manifest.json` (SHA-256 of every tracked file, plus the Docker image ids) and `prereg/PROTOCOL.md`.
- **Dollar cap.** The cap compares the session's actual cumulative spend (each request priced by its real token mix) with $0.08; only the next request is priced pessimistically (its prompt at the cache-write rate, its output at the full allowance it is given). A mostly cached 900,000-token session costs about $0.013 and is not stopped (test).
- **Repository.** The repository is pushed to a private GitHub repository (`main`, and the tag once made); it is made public after submission.

## D-014 · 3 Dec 2026 · Caps raised after the development runs (replaces the D-011 values)

- **Why.** In the D-013 development runs at the D-011 caps, a cap ended 9 of 23 sessions (A volatile × BDUF 6 of 11, B C-debt P4 3 of 12): 4 on the output cap, 5 on the total cap; none came near $0.08 (the most expensive cost $0.032). Capped sessions were cut off mid-work (design updates, the agent's own tests), which left failing project tests for later CRs.
- **Caps per session.** 2,000,000 tokens in total; 60,000 output tokens; 80 tool calls (unchanged); prompt-size guard 95,000 tokens (unchanged: a request over 100,000 input tokens is priced at a higher tier); dollar cap $0.06.
- **Ceiling.** 1,116 sessions × $0.06 = $66.96. Gate criterion 7 (D-011) is unchanged. The development runs are rerun (`dev-…-r2`) to check the cap-stop share before the freeze.
- **Rerun (r2, 3 Dec).** At the D-014 caps a cap ended 3 of 11 sessions in A volatile × BDUF (A08v dollar cap, A09v total cap, A10 prompt guard at 94,000 tokens) and none of 12 in B C-debt P4. A09v is the first CR that failed its hidden tests (out of tokens). Mean $0.023 per session, most expensive $0.050. Reported to the owner before any further change.

## D-015 · 3 Dec 2026 · PostgreSQL in the agent's sandbox

- **Why.** The agent's container has no network, and only the evaluation had a PostgreSQL container. From A08v on, the project's own test suite could not start in the agent's sandbox; the agent spent its tokens on SQLite stand-ins.
- **Rule.** From the first CR in a run whose `requires_services` names PostgreSQL (A08v), the harness starts a PostgreSQL container for the rest of the run, set up as the evaluation's: same image, an internal per-run Docker network with no route out, network alias `postgres`, database `accounting`, and `ACCOUNTING_DATABASE_URL` in the agent's container (the variable the CR names). Its data persists between steps like the workspace's; an infrastructure restart from a snapshot empties it, as it cleans the workspace. Container and network names carry no run id. Identical for all groups; the evaluation keeps its own fresh PostgreSQL.

## D-016 · 3 Dec 2026 · Agent environment: offline locking and the login-shell PATH

- **Offline locking.** The images already run uv offline (`UV_OFFLINE`, `UV_FIND_LINKS` with the paylib wheels), but `uv lock` had no index metadata for the registry packages, so in R-D2 the agent edited `uv.lock` by hand. Each codebase image now fills a uv cache (`UV_CACHE_DIR=/opt/uv-cache`) at build time from the codebase's own `pyproject.toml` and `uv.lock`, so `uv lock` resolves offline after a dependency change. An unchanged lock stays byte-identical. A full wheelhouse with `--no-index` was tried first: it would rewrite the source of every package in the lock, so it was not used. Identical for all codebases and groups.
- **PATH.** The agent's commands run in a login shell (`bash -lc`), whose `/etc/profile` reset `PATH` and dropped `/opt/team8/bin`, so `python` and `pytest` were the system interpreter without the project's packages. A profile script now puts `/opt/team8/bin` first again. The evaluation was not affected (it calls the interpreter directly). Identical for all groups.

## D-017 · 3 Dec 2026 · Clearing old tool output

- **Why.** In the r2 development run, the late Experiment A CRs ended on caps: A10's prompt reached 94,000 tokens after 17 requests, because every request carries every earlier tool result (file reads, test output).
- **Rule.** Once a prompt passes 60,000 tokens, old tool results are replaced by a placeholder, in one batch of at least 30,000 tokens so the prompt cache is rewritten rarely (about down to 30,000). Never cleared: the system prompt, the CR message, feedback messages, the agent's own turns (text, thinking and tool calls), and the 6 most recent tool results. The caps and the 95,000-token guard apply to the prompt after clearing. Identical for all groups.
- **How: the API's server-side context editing, not the harness.** The owner asked for harness-side clearing with the placeholder "[earlier tool output removed to save space; run the tool again if you need it]". On Haiku 5.5 (preserved thinking) every thinking block is checked against all earlier messages; a client-side edit to an old tool result discards the agent's reasoning after that point or fails the request. Server-side context editing (`clear_tool_uses_20250919`, beta `context-management-2025-06-27`, trigger 60,000, `clear_at_least` 30,000, keep 6 tool uses) does the same clearing without counting as an edit. Its placeholder is the API's own text and cannot be set; it tells the model the result was removed. The harness never edits a message once sent.
- **Checked on the real API** (3 Dec, one session with a 6,000-token trigger, $0.002): Haiku 5.5 with adaptive thinking and streaming accepted it; the first clearing removed 2 results (4,791 tokens) and the prompt fell from 7,468 to 2,658 tokens; the next request cleared the same set and reused the new cached prefix; the token-counting endpoint and the billed usage both report the prompt after clearing.
- **Logged.** `usage.clearings_count` (batches, each a cache rewrite; the same cleared set applied again is not counted) and `usage.tokens_cleared`; `request_settings.context_editing`; the transcript keeps each request's prompt size before and after clearing. Both fields are descriptive columns in Tables A1 and B1, never outcomes.
- **Rerun (r3, A volatile × BDUF, 3 Dec).** A cap ended 2 of 11 sessions (A04 and A08v, both on the dollar cap at $0.0525 of session spend, when the next request's worst case no longer fitted), against 3 of 11 in r2. No CR failed. Every session whose prompt passed 60,000 tokens (A04–A10) had exactly one clearing of 30,000–37,000 tokens; the API then keeps the same set cleared and the prompt grows again (largest after clearing 76,000; before clearing 98,000). $0.386 for the run, $0.035 per session. A04's first attempt ended on an infrastructure error caused by the agent's own command (it killed processes in the container, including the harness's command supervisor, `docker exec` exit 143); the step restarted with fresh caps and both attempts count. Reported to the owner before any further change.

## D-018 · 3 Dec 2026 · Dollar cap $0.08 (replaces the D-014 value)

- **Why.** In r3 both cap stops (A04, A08v) were on the dollar cap at $0.0525 of session spend: with prompts near 66,000 tokens, the next request's worst case (prompt priced as a cache write, plus output) no longer fitted under $0.06.
- **Caps per session.** $0.08; 2,000,000 tokens in total, 60,000 output tokens, 80 tool calls and the 95,000-token prompt guard unchanged (D-014). Ceiling 1,116 × $0.08 = $89.28, under the $100 limit.

## D-019 · 3 Dec 2026 · A process the agent's own command kills is a failed command, not an infrastructure error (refines D-010)

- **Why.** In r3, A04's agent ran a command that killed processes in its container, including the harness's command supervisor (`docker exec` exit 143). The harness took that for an infrastructure error and restarted the step from its snapshot with fresh caps (D-010).
- **Rule.** The supervisor ignores the catchable signals (SIGTERM, SIGINT, SIGHUP, SIGQUIT) through handlers, which revert to the default in the agent's processes, so their signal behaviour is unchanged. SIGKILL cannot be blocked: if the supervisor dies from a signal (exit code 128 or more) while the container runs, the agent receives a failed command with that exit code, in the same session. If the command stopped the container itself (by killing its init), the harness starts the container again on the same workspace (files are kept; running processes are lost; no reset to a snapshot) and the agent receives the same failed command. Only Docker failing (a non-signal exit code, or inspect or restart failing) remains an infrastructure error under D-010. A Docker test covers all three cases.
- **Rerun (r4, A volatile × BDUF, 3 Dec, D-017 to D-019).** A cap ended 1 of 11 sessions (A07v, prompt guard at 91,000 tokens). A07v failed its hidden tests after both feedback rounds (`test_payments_restart`); its prompt passed 60,000 tokens but was never cleared, because less than 30,000 tokens of older tool results were clearable: most of the prompt was the agent's own turns (thinking and edits). No other CR failed, no infrastructure restart; $0.294 for the run, $0.027 per session. By the owner's instruction nothing further is changed; gate criterion 7 decides in the pilot.

## D-020 · 3 Dec 2026 · Pre-registered contingency for pilot gate 7 (caps)

- **Rule (owner's wording).** If gate 7 fails in the pilot and context_cap causes most of the cap stops, the one permitted adjustment is lowering the context-editing minimum clearing batch from 30,000 to 15,000 tokens, applied identically to all groups and recorded as an amendment before the full runs. If token or dollar caps cause them, the one permitted adjustment is raising that cap by 50%. No other change is allowed in response to gate 7.
- **Replaces** the open-ended "caps are raised once" of D-011 for gate 7.
- **Why.** After r4 the owner fixed the setup: A07v's failure is data. All development runs that set the caps and clearing (D-013 to D-019) were Experiment A volatile × BDUF, so caps and clearing were calibrated on one group; the pilot covers all groups (threats table).

## D-021 · 4 Dec 2026 · Neutrality review and its fixes

- **Review.** Two team members reviewed all 31 test and check files independently (`hidden/REVIEW.md`). Each used AI assistance and made every judgement personally. Reviewer 1 flagged 11 files, Reviewer 2 flagged 7; each finding and its response is recorded under the table in `hidden/REVIEW.md`.
- **Fixed (12 files).** Timestamps compared as parsed instants, not strings (A03, B09, R-D3); expected balances computed from returned warehouse IDs, not creation order (A05v, B05); subscribers compared with sorted IDs (A09s); invoice quantity matched at digit boundaries and each item's price required in any layout, as the CR text asks (A07s; the reference solution, which had followed the interface's list only, now prints the unit prices); B04's header chosen by the CRs under evaluation; a rejected B10 callback must leave the payment unsettled; R-D3 checks the original export's bytes (CRLF line ends, known header); the shared helper's email addresses kept within the 64-character local-part limit (conftest); A08v requires a non-empty mapping that maps `total_cents` to `amount_cents`.
- **CR 7 infrastructure check (A07v).** It required payment-history reads to fail while the payments process was down, which the contract does not ask for. The r4 development run (D-013) had built a separate payments process but served the history from the shop's database, and failed A07v on this probe. The check now requires that a new payment is not processed during the downtime, and that a payment is processed again within the 10-second deadline (probed by the payment itself, retried until the deadline); the new-PID assertion is removed.
- **Harness.** The evaluator passes the ids of the CRs under evaluation to the test process only (`TEAM8_ACTIVE_CRS`, a `docker exec` variable); the system under test never sees it. Identical for all groups.
- **Not adopted.** Proving that the A08v adapter applies its mapping (needs editing the file and restarting during the check, which neither contract nor protocol describes); comparing A08v only against the check's own fixtures (the contract says every entry is stored, and the fixed test order is identical for all groups); a price format in A07s beyond two decimals (the interface fixes a format only for the total).
- **Checked.** The fixed suite passed the WP5 fail-before/pass-after validation, the determinism check and the full test suite before the freeze.

## D-022 · 5 Dec 2026 · Pilot gate 7: total-token cap raised to 3,000,000 (D-020 applied)

- **Pilot result.** A cap ended 3 of 22 BDUF sessions (14%), 1 of 22 Lean, 0 of 20 Agile, 0 in Experiment B. All four were `token_cap` (A08v, A09v, A10 in BDUF r2; A08v in Lean r2), each near 2,000,000 tokens at $0.056–0.065, and all four CRs passed.
- **Amendment.** Under D-020 the one permitted adjustment is raising that cap by 50%: the total-token cap per session is **3,000,000**. Every other cap is unchanged (60,000 output tokens, 80 tool calls, 95,000-token prompt guard, $0.08). Identical for all groups; the ceiling stays 1,116 × $0.08 = $89.28.
- **No re-pilot.** D-020 permits no further adjustment, so a re-pilot could not change any decision.
- **Known consequence.** Sessions that reached 2,000,000 tokens cost about $0.06, so some may now stop on the $0.08 dollar cap instead (around 2.5 million tokens). Cap-stop rates are reported per group, by cap.
- **Start.** Experiment A starts in full as soon as gate 3 (fidelity) passes.

## D-023 · 5 Dec 2026 · Pilot gate 6: rules for the D2/D3 diagnostic, fixed before inspection

- **Pilot result.** Gate 6's model part passed (accounting and recovery checks; end-to-end run on pilot parameters). Its interest part failed: D1-only showed excess tokens over C0 on all three touching CRs (B02 +246,884, B05 +64,755, B08 +200,674); D2-only on none (B03 −162,007, B06 −442,267, B10 −337,195) and D3-only on none (B04 −34,228, B09 −31,059). One run per codebase. Debt status shows D2 and D3 present throughout their runs. These rules were committed before any transcript or diff of the pilot was opened; only the log lines (tokens, debt status) had been read.
- **Exercised.** In the D2-only pilot run, D2 is exercised in B03, B06 or B10 if that step's diff (commit_before to commit_after) changes a file that calls paylib v1: a file that imports or calls `paylib` in its version before the step, while the lock file holds paylib 1. In the D3-only pilot run, D3 is exercised in B04 or B09 if that step's diff changes the export script (`scripts/export_accounting.py`) or a file that runs it: a file whose version before the step names `export_accounting`.
- **Badly seeded** means a touching CR where its item was not exercised. Only then is one fix proposed, with a re-pilot of B.
- **If every touching CR exercised its item** but showed no excess, no fix is proposed. Instead an amendment is drafted for the owner's decision: gate 6's purpose (debt visible and exercised) is met, the null interest is a result, and B proceeds in full.
- **Result (5 Dec, diffs only, no transcripts).** D2 was exercised in B03 and B10 (each changed `app/platby/api.py`, which calls paylib 1) but **not in B06** (refunds: 9 files changed, none calling paylib). D3 was exercised in B04 and B09 (both changed `scripts/export_accounting.py`). By the rule above, B06 is badly seeded. Cause: neither paylib 1 nor paylib 2 offers a refund, so no refund implementation, the reference solution included, can touch D2. One fix and a B re-pilot are proposed to the owner; nothing is changed before that decision.

## D-024 · 5 Dec 2026 · Experiment B analysis populations: intention-to-treat primary, debt-present secondary

- **Why.** In the pilot the agent created D1-style debt itself (stock SQL inside the orders package at B02 in the D2-only and D3-only runs) and repaid D1 on its own (at B05 in the D1-only run), so a single-debt codebase does not stay single-debt.
- **Primary analysis: by assigned codebase (intention-to-treat).** Every stage-1 parameter is estimated from the codebase each run was assigned, whatever the debt status became during the run. Nothing is excluded or reclassified.
- **Secondary analysis: debt present before the CR.** The same estimates restricted to CRs where the item was present before the CR, per `debt_status` on the previous step's line (the baseline line for CR 1). Reported beside the primary result, never replacing it.
- **Descriptive.** Agent-created debt (an item absent before a CR and present after it) and agent-repaid debt (present before, absent after, outside a repayment CR) are counted per item and per group (codebase in B, bundle in A where the checker applies) and reported.
- The analysis code for the secondary and descriptive parts is written after this registration and before the first full B run is analysed.
- **Implemented (5 Dec, before any full B result was opened).** `analysis/analysis.py` writes `table_b1_debt_present.csv` (the measured stage-1 table restricted to debt-arm CRs whose item was present on the previous line; C0 is never restricted; columns `debt_crs_kept` / `debt_crs_assigned`) and `debt_transitions.csv` (agent-created and agent-repaid counts per experiment, scenario, group and item; A logs carry no debt status, so A has no rows). The Monte Carlo model keeps the primary (ITT) parameters. Primary outputs are byte-identical to the previous code on the synthetic data; tested in `tests/analysis/test_analysis.py` and on both B pilots (pilot 1's agent-repaid D1 at B05 drops d1only B08 from the secondary table).

## D-025 · 5 Dec 2026 · B06 seeding fix: paylib gains a refund (D-023 outcome)

- **Why.** By the D-023 rules B06 (refunds) did not exercise D2, because neither paylib version offered a refund; no refund implementation could touch D2.
- **paylib.** Both versions gain `refund`, following each version's own `charge` conventions and nothing more: v1 `refund(card_number, amount, currency, /)` with a decimal-string amount and integer result codes (EUR only); v2 `refund(*, card_number, amount_cents, currency)` raising `ValueError` or `CardDeclined`. Versions stay 1.0.0 and 2.0.0. The wheels are rebuilt reproducibly (`codebases/paylib/build_wheels.py`); their new SHA-256 replaces the old in C0's lock file, the D2 debt patch and the R-D2 reference. The four debt variants are regenerated from C0 (`codebases/build_b_variants.py`); only their wheels and lock hashes change. Images are rebuilt.
- **B06 text** gains one business sentence: "Card payments go back to the customer's card through the payment provider." Interface and hidden tests are unchanged.
- **B06 reference** keeps the card number of each successful card payment in a new table (`payment_cards`, so the payment shape is unchanged) and refunds through `paylib.refund`; B07–B10 references still apply on top.
- **Re-pilot of B.** The first pilot's B runs are archived under `dev/pilot1-B-2026-12-05/` (kept, excluded from every analysis); the B rows of `matrices/pilot.yaml` run again. The A pilot is not affected.

## D-026 · 5 Dec 2026 · Gate 6 criterion (owner's wording)

- "Gate 6 is met if each debt item is exercised by its touching CRs (D-023 rules). Measured excess at or below zero is a result reported with its interval, not a gate failure, because gate 6 tests visibility of the seeded debt, and short-term cheap debt is consistent with Nord et al. (2012)."
- The model part of gate 6 (accounting and recovery checks, end-to-end run on pilot parameters) is unchanged. Recorded before the B re-pilot.
- **Result (5 Dec, B re-pilot after D-025, 8 runs, 58 sessions, $1.03).** Every touching CR exercised its item by the D-023 rules: D2 in B03, B06 and B10 (each changed `app/platby/api.py` while paylib 1 was locked); D3 in B04 and B09 (both changed `scripts/export_accounting.py`). The model ran end to end on the re-pilot logs. Gate 6 is met. Measured excess per touching CR, in tokens (one run per arm, so no interval is estimable at pilot size): D1 B02 +182,041, B05 −138,975, B08 +94,753; D2 B03 −49,674, B06 −336,979, B10 −46,412; D3 B04 +6,814, B09 +228,399. Gates 1, 2, 5 and 7 also passed for B: no harness errors, 0 failed CRs, $0.0177 per session, 0 rate limits, every session stopped on `done`.

## D-027 · 5 Dec 2026 · Fidelity: automated test-first rule reads timeout-prefixed and piped pytest runs

- **Bug.** The automated test-first check (`analysis/fidelity_sheet.py`) did not recognise `timeout N pytest …` as a pytest run, and judged a run failing only by its exit code, which a pipe (`pytest … | tail`) sets to the last command's. On the six A pilot runs it marked 13 Agile CRs as not test-first in which the agent had written its test and seen it fail.
- **Fix.** The pytest detector accepts a `timeout [options] DURATION` prefix and `uv run` options before `pytest` (`uv run --no-sync pytest`, found when the fixed rule was checked against the pilot transcripts); a run counts as failing if its exit code is non-zero or its output shows pytest's failure summary (`N failed`, `N error(s)`, or a line starting `FAILED ` or `ERROR `). Tested. Applied before any scoring, identically to every run.

## D-028 · 5 Dec 2026 · Contingency, drafted and not applied: stronger Agile instruction

- **Applies only if** Agile pilot run r1 (or any Agile pilot run) fails gate 3 after rating.
- **Change.** In `prompts/condition_agile.md`, the first bullet's sentence "First write or extend an automated test that captures the new behaviour, and run it to see it fail." is followed by: "Before changing any non-test file, run the new test and confirm it fails."
- **Re-pilot** then covers only the two Agile pilot runs, because the BDUF and Lean prompts are unchanged. Recorded as an amendment before that re-pilot.

## D-029 · 5 Dec 2026 · Fidelity scoring of the full Experiment A runs

- **Automated primary, per check.** A check (a rubric rule, e.g. `test_first`, `refactoring`, `design_update`) is scored automatically in all 36 A runs if its automated result agrees with the human rating on the six pilot runs with Cohen's κ ≥ 0.6, pooled over that rule's items in the six runs; the human rating is the two raters' consensus after discussion. If κ is undefined because both sides use one category only, the check qualifies only with 100% raw agreement.
- **Human otherwise.** Checks with κ < 0.6, and checks without an automated rule, are rated by the two raters in all 36 runs.
- **Human sample.** The raters also rate every check in a seeded random sample of 6 full runs, 2 per bundle, drawn now with `random.Random(20261205)`, sampling 2 from the sorted run ids of each bundle in `matrices/exp_a.yaml`, in the order BDUF, Agile, Lean: A-stable-bduf-r1, A-volatile-bduf-r1; A-volatile-agile-r4, A-stable-agile-r1; A-stable-lean-r1, A-volatile-lean-r5.
- **Reported.** κ between automated and human scoring on the pilot runs and on the sample, per check, beside the inter-rater κ.

## D-030 · 5 Dec 2026 · Full B runs start on 5 Dec (dated note)

- **Start.** The owner gave the go for the full B runs (`matrices/exp_b.yaml`, 54 runs) on 5 Dec 2026, one day earlier than planned, after B passed gates 1, 2, 5, 6 and 7 (D-026 result). A starts as soon as gate 3 is in from both raters.
- **Spend.** Harness spend limit `--spend-limit 45` (USD). The ledger `results/state/spend.jsonl` is cumulative and already holds the $3.78 pilot spend, so $41.22 remains for the full runs. The Console's $100 monthly limit is unchanged.
- **Blinding.** During the runs only errors, cap stops and spend are monitored. No per-CR token result or excess value from the full B runs is opened until the D-024 analysis code (secondary population; agent-created and agent-repaid debt) is written, tested on pilot data and committed; that commit's hash is reported to the owner before any B result.
