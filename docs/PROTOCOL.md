# Experiment Protocol v2 – Team 8 (Lean Architecture & Architectural Debt)

Dec 2, 2026 · @D0do

## Summary

Team 8 runs two pre-registered experiments in which one coding agent (Claude Haiku 5.5) applies frozen change requests (CRs) to a small e-shop; Experiment B adds a Monte Carlo model built on the agent's measurements. The full study is about **1,116 agent sessions** and costs an estimated **$26 with prompt caching** and **never more than $89**, because every session is capped at $0.08 as well as on total and output tokens (decisions D-011, D-014, D-018). A $100 hard limit sits above that. The go/no-go pilot is on 5 December, and both essays are due 12 December 2026, 23:59.

- Experiment A (Essay 1) compares three architecture practice bundles, BDUF, Agile and Lean, under a stable and a volatile requirement scenario: 36 runs of 10 CRs.
- Experiment B (Essay 2) is a hybrid. The agent measures each debt item's excess cost and repayment cost on single-debt codebases (24 runs); a Monte Carlo model then compares five repayment schedules over 26 sequence profiles; 12 validation runs give the model a limited check against measured runs on the combined-debt codebase.
- Primary outcome in both: context-inclusive token consumption over a common horizon of CRs, including up-front design and repayment work, always reported beside how much of the specification was delivered. Every run stays in the primary analysis; nothing is dropped after assignment.
- One confirmatory test family per experiment, 4 planned contrasts each, with 6 runs per group chosen for precision. Simulation outputs carry intervals and probabilities, not p-values.

This version replaces v1 of the protocol. It fixes the 20 issues raised by the methods review of 2 December. The next section maps each issue to its fix, and ends with the 3 December revision that turns Experiment B into a hybrid of measurement and simulation, and the fixes from the second review of 3 December.

## Changes from v1

All 20 review findings are addressed. The nine marked high would each have broken or biased a result.

| # | Finding in v1 | Severity | Fix in v2 | Where |
| --- | --- | --- | --- | --- |
| 1 | Exact Mann–Whitney with 5 runs per group cannot pass Holm for 10–15 comparisons | High | 6 runs per group; one family per experiment with 4 planned contrasts (family B redefined on 3 December) | Statistics |
| 2 | “Cumulative relative cost” not defined; summing per-CR percentages can flip rankings | High | Primary outcome = cumulative raw tokens over a common horizon, then divided by the reference | Measurements |
| 3 | Per-item interest cannot be read from policy vs C0 | High | Single-debt ablation codebases (D1-only, D2-only, D3-only) | Experiment B |
| 4 | Failed CR cost “at the cap” is ambiguous | High | Record actual tokens, stop reason and acceptance separately | Platform |
| 5 | Collapsed runs stop early and look cheap | High | No early stop: every run executes every CR; collapse is reported, not used to truncate | Platform |
| 6 | Pilot gate contradicts the replication rule; A-pass/B-fail branch missing | High | Fixed n = 6, no adaptive replication; one decision table covers every outcome | Pilot and gate |
| 7 | Fidelity failures excluded after assignment | High | All runs in the primary analysis; compliant-only analysis is secondary | Statistics |
| 8 | Fidelity checklist misses defining behaviours | High | Behavioural rubric scored from logs and diffs | Experiment A |
| 9 | HTTP-only tests cannot confirm CR7 process split or CR8 PostgreSQL | High | Infrastructure acceptance checks, identical for all conditions | Experiment A |
| 10 | Conditions bundle several practices | Medium | Estimand renamed: effect of assigning a practice bundle | Purpose |
| 11 | Pilot covers only CRs 1–4 | Medium | Pilot runs full sequences, including the late triggers | Pilot and gate |
| 12 | Structural metrics presented as “debt” | Medium | Renamed structural indicators, with denominators and validated checkers | Measurements |
| 13 | Doc rewriting presented as “design waste” | Medium | Split into documentation churn and traced abandoned decisions | Measurements |
| 14 | Triangulation rule could suppress a real token effect | Medium | Token contrast always reported; other measures reported as agreeing or conflicting | Measurements |
| 15 | Hypotheses leave “spike”, “later”, “near zero” undefined | Medium | Hypothesis-to-estimand tables | Experiments A and B |
| 16 | Families, strata and bootstrap unit unspecified | Medium | Stated per experiment; bootstrap resamples whole runs and recomputes reference medians | Statistics |
| 17 | Database state not reset between test runs | Medium | Fixture reset before every evaluation; determinism check in the pilot | Platform |
| 18 | $45 budget not derived; throughput not checked | Medium | Ledger from published Haiku 5.5 prices; pilot measures cost and throughput | Budget |
| 19 | Figure A1 called an “exact” test of Boehm vs Beck | Medium | Described as qualitative consistency with the published positions | Threats |
| 20 | Page plan adds up to 5.75 pages | Low | Allocations sum to 5.0 pages | Outputs |

**Revision of 3 December: Experiment B becomes a hybrid.** After a second review, Experiment B no longer runs 5 policies × 2 sequences × 6 repetitions with the agent (72 runs) plus 18 ablation runs. Instead:

1. The agent measures each debt item's interest, early and late repayment cost, and breakage rate on single-debt codebases.
2. A Monte Carlo model compares the policies over 26 sequence profiles (32 before the second review), carrying measurement uncertainty through bootstrap draws.
3. 12 validation runs on C-debt under P0 and P4 test whether the model predicts measured reality (new hypothesis H-B5).

Effects: agent sessions drop from about 2,070 to about 1,060; Experiment B needs one frozen CR sequence instead of two; RQ-B3 is answered over 30 profiles instead of two hand-picked sequences, which removes the main researcher-bias threat; literature figures are never model inputs, so the comparison with Nord et al. is not circular; P5 (ARB as a council) is dropped. Experiment A is unchanged.

**Second review of 3 December.** A council review of the hybrid version raised 29 findings: 12 on the platform, measurements and Experiment A, and 17 on Experiment B, statistics, gate and budget. All are applied:

| Area | Finding | Fix | Where |
| --- | --- | --- | --- |
| Budget | “At most $45” was not a bound: output was not capped separately | 30,000-token output cap per session; ceiling recomputed as $54 | Platform, Budget |
| Budget | Re-pilot reserve (70 sessions) could not re-pilot both experiments (122) | Reserve raised to 122 | Budget |
| Statistics | “With 5 runs it could not” is false for 4-contrast families (floor 0.0079 < 0.0125) | 6 runs kept as a precision choice; false claim removed | Summary, Statistics, Gate |
| Platform | Caps counted input + output, outcome also counts cache tokens; no pre-dispatch check, no command timeouts | One usage ledger for caps and outcome; pre-dispatch token count; 120 s command and 10 min evaluation timeouts | Platform |
| Platform | Infrastructure restarts left tokens and manual steps undefined | Failed attempts' tokens count; fixed restoration steps; unrecoverable CRs recorded as failed | Platform |
| Measurements | Fewer tokens can mean less delivered | delivered(K) reported beside every contrast; “cheaper” needs delivery within 1 CR | Measurements |
| Measurements | Cache reads counted as “effort” | Renamed context-inclusive token consumption; token breakdown and dollar cost reported | Measurements |
| Measurements | Abandoned-decision share depends on how each bundle splits decisions | Shared coding unit and taxonomy; H-A3 compares shared categories only | Measurements, Experiment A |
| Experiment A | CR8 check passed by copying only an ID | Checks reference, amount and currency through a declared mapping; ID-only negative fixture | Experiment A |
| Experiment A | CR7 check had no way to find the payment process | Frozen lifecycle contract in the CR text | Experiment A |
| Experiment A | Fidelity rubric missed schema, database and deployment deviations; 80% of what was unclear | Atomic checks per opportunity; non-applicable checks leave the denominator | Experiment A |
| Experiment A | Aggregation order of hypothesis quantities undefined; H-A2 and H-A3 support rules ambiguous | Run-level formulas; H-A2 needs both Holm-adjusted contrasts; H-A3 exploratory | Experiment A |
| Experiment A | Scenarios change task identity, not only volatility | Causal claims limited to the two frozen sequences; spike descriptive | Purpose, Experiment A |
| Experiment B | Stage 1 measures specific CRs, the model generated unmeasured ones | Model resamples calibrated CR templates; multi-touch and clustering are sensitivity analyses | Experiment B |
| Experiment B | Early vs late repayment does not identify a growth law; model extrapolated within the horizon | Renamed initial-state and post-calibration principal; held constant beyond calibrated touches | Experiment B |
| Experiment B | Debt status and repayment success assumed | Tracked after every session; repayment success rate in the model | Experiment B |
| Experiment B | Bootstrap and ranking probability under-specified | One parameter-draw algorithm, shared C0, common random numbers, “probability of being best” defined | Experiment B |
| Experiment B | Breakage sparse, baseline not subtracted, persistence unclear; incident weights arbitrary | Excess over C0, counted at onset, rule-of-three stress case; incidents never converted into tokens | Experiment B |
| Experiment B | H-B5 “inside the interval” rewarded noise; P0 residual called interaction | ±15% error tolerance with an inconclusive outcome; residual renamed model discrepancy | Experiment B |
| Experiment B | H-B1 decided on win probability; H-B2 break-even undefined; H-B3 tests did not test the ordering; H-B4 had no tie rule | Decision rules rewritten for each | Experiment B |
| Experiment B | Capacity never scarce under one slot per release | Policies described as schedules; total budget of 2 repayments as sensitivity | Experiment B |
| Experiment B | Synthetic recovery gate not reproducible | Fixed-seed accounting and recovery checks with absolute tolerances | Experiment B, Gate |
| Gate | Fallbacks claimed to answer the original questions; reduced branch broke other analyses | Fallbacks are feasibility reports; reduced branch fully registered | Pilot and gate |
| Outputs | Figure B1 overlaid validation on unmatched profiles; 90% vs 95% bands | Separate validation table; band levels stated per kind | Experiment B, Statistics |

## Purpose and scope

The experiments give each essay measured results, not only a literature comparison. They supply the material for the rubric's achieved results (4 points), presentation (2), interpretation (5) and comparison with published results (4), and raise the difficulty score (3).

**Course facts.** Architektúra softvéru, FIIT STU, cvičenie 2 (Wednesday 18:00), Team 8: Ivana Števulová, Dániel Ruzsik, Dominik Hajko. Essay 1: *Čo je Lean Architecture a ako sa líši od klasickej, Agile a BDUF architektúry* (Lecture 4). Essay 2: *Riadenie architektonického dlhu pri udržiavaní architektúry softvéru* (Lecture 10). Each essay is 4–5 normostrany excluding references.

**Research questions**

- RQ-A1: How does the cumulative token cost of a fixed CR series differ between the BDUF, Agile and Lean practice bundles, under stable and under volatile requirements?
- RQ-A2: How many up-front design decisions does each bundle later abandon?
- RQ-A3: Do the structural indicators (cross-domain function share, complexity) diverge between bundles, starting from the same unstructured code?
- RQ-B1: Which repayment policy gives the lowest expected cumulative cost under fixed schedules with at most one repayment per release, across simulated change sequences built on measured costs, with incidents reported beside cost?
- RQ-B2: How much extra cost does each debt item (D1, D2, D3) cause on its own, per change and at repayment?
- RQ-B3: Does the best policy change with the sequence profile, that is, with how often changes touch each debt item?
- RQ-B4: Does a model built on item-level measurements predict the measured cost of whole policies?

**What we will claim.** The estimand in A is the effect of *assigning* a practice bundle (planning style plus its testing, refactoring and documentation rules) to this agent. It is not the effect of deferred decisions alone. In B, item-level interest and principal are measured effects on this system; policy comparisons are model predictions built on those measurements, checked against two measured policies. Experiment A's causal claims hold for its two frozen CR sequences; differences between scenarios, and spikes at overturn CRs, are described, not attributed to volatility alone. Both results hold for one model on one small system; transfer to human teams is argued in the discussion, not shown.

**Design principles**

1. One assigned variable per experiment: the practice bundle in A, the repayment policy in B. Model, system, CRs and tests are identical across groups.
2. Objective measurements only: API token usage, tool calls, git diffs, test results, static analysis. No LLM judge for any primary outcome.
3. Everything frozen and committed with a timestamp before the first measured run: hypotheses, CRs, tests, harness, analysis code.
4. Every assigned run is analysed. Results are reported whichever way they come out.

## Shared experimental platform

Both experiments run on one harness: a small e-shop, frozen CR sequences, one fresh agent session per CR, hidden acceptance tests, a clean state before every evaluation, and automatic logging.

### System under study

- The e-shop from both presentations: **Katalóg, Objednávky, Platby, Sklad**, plus an **Účtovníctvo export** (needed for D3).
- Stack: Python 3.12, FastAPI, SQLite by default, pytest. In the Experiment B codebases each domain is a package with a declared public `api` package and a declared list of owned tables. Experiment A's skeleton is one flat package, so module boundaries are what the bundles decide (decision D-001); tables are mapped to domains from the brief.
- Size at the start: about 1,500–2,500 lines for the Experiment B codebases; Experiment A's minimal skeleton implements only the brief's core flows, about 400–700 lines (decision D-004).
- Starting points. Experiment A: one minimal skeleton plus a one-page domain brief, identical for all groups. Experiment B: C0 (clean), C-debt (D1–D3 seeded), and three single-debt variants (D1-only, D2-only, D3-only). All five pass the same test suite.

### Change requests

A CR is one backlog item: 2–5 sentences in business language, never hinting at architecture (“add reservations”, not “add a reservation service”). Each CR has hidden acceptance tests and analysis-only tags: modules expected to change, related debt item, and type (*extend*, *overturn*, *trigger*). Sequences are frozen in the repository before the pilot.

### Agent

- **Model**: Claude Haiku 5.5 (`claude-haiku-5-5`) through the Claude API, for every session. Adaptive thinking (the default), effort set explicitly to `medium`, no sampling parameters. The model's request settings are logged with every session.
- **Tools**: read file, write or edit file, shell inside the run's container (pytest, linters). No internet.
- **Prompt**: one shared base prompt plus one condition block (the practice bundle in A, nothing extra in B). Condition blocks describe practices operationally and never name the methodology.
- **Prompt caching** on (automatic top-level `cache_control`). The base prompt and tool list are byte-identical across sessions so the prefix caches.
- **No memory between CRs**: each CR starts a fresh session that sees only the repository. Continuity lives in code and documents.
- **Prompt-size guard**: a request whose prompt would exceed 95,000 tokens is not sent; the session ends with stop reason `context_cap`. This keeps every request inside Haiku 5.5's ≤100K-token price tier.

### Per-CR loop

1. Snapshot: commit the repository and record the container image digest.
2. Start a fresh session with the base prompt, condition block and CR text. Phase-0 sessions run under the same caps.
3. The agent works until it declares the CR done or reaches a cap. Caps use one usage ledger, the same as the primary outcome (uncached input + cache reads + cache writes + output): **3,000,000 tokens in total, 60,000 output tokens, $0.08 per session**, 80 tool calls, or the prompt-size guard (decisions D-011, D-014, D-018, D-022). Before each request the harness counts the prompt with the token-counting endpoint and sets `max_tokens` to the least of the remaining output, total and dollar allowances, pricing the prompt at the highest input rate for the dollar one. A request that would cross any cap is not sent. Once a prompt passes 60,000 tokens, the API's server-side context editing replaces the oldest tool results with a placeholder, at least 30,000 tokens in one batch so that the prompt cache is rewritten rarely, and keeps the 6 most recent tool uses. The system prompt, the CR and feedback messages and the agent's own turns, tool calls included, are never cleared; the caps and the prompt-size guard apply to the prompt after clearing. The harness itself never edits what was already sent: on Haiku 5.5 that would invalidate the agent's earlier reasoning. The clearing is done by the API's context editing, not by the harness: the placeholder is the API's own text, which tells the model that the result was removed, and the clearing settings are sent and logged with every request. The API clears only when at least 30,000 tokens of older tool results can be removed (decision D-017). Each shell command times out after 120 seconds and returns an error to the agent.
4. Reset state, then evaluate: drop and recreate every database the system uses (SQLite and, where present, PostgreSQL), apply migrations, load the seed fixture, restart the system with its start script, then run this CR's acceptance tests and all earlier CRs' tests in a fixed order. An evaluation that takes over 10 minutes counts as failing.
5. If the current CR's tests fail, or an earlier CR that passed at the previous step now fails, and no cap is reached, the agent receives only the names of the failing test functions, without file, path or CR id. An earlier CR that never passed does not trigger feedback (decision D-007). At most 2 feedback rounds; all of their tokens count.
6. Log every metric, the stop reason and the delivery status, commit, move on.

### Stop and failure rules

- **Stop reason** is recorded for every session: `done`, `tool_cap`, `token_cap`, `output_cap`, `cost_cap`, `context_cap`, `feedback_exhausted` or `infra_error`.
- **Failed CR**: its acceptance tests still fail after the last evaluation, whatever the stop reason. Its cost is the tokens actually spent; nothing is imputed.
- **Delivery**: after every CR the harness records whether the current CR passes and how many earlier CRs still pass. delivered(K) = the number of CRs whose acceptance tests pass on the final snapshot.
- **No early stop.** Every run executes every CR, so all runs share the same horizon. Three consecutive failed CRs flag the run as *collapsed*; collapse is reported per group and the run continues.
- **No reference patch** after a failure. It would impose our architecture on the run.
- **Infrastructure errors** (API 5xx after the SDK's retries, container crash) restart the session once from its snapshot. Tokens of the failed attempt are kept and count toward that CR, flagged. A process killed by the agent's own command (its shell, the harness's command supervisor or the container's own process) comes back to the agent as a failed command with its exit code in the same session; it is never an infrastructure error and never restarts the session (decision D-019). Only fixed restoration steps are allowed: rebuild the container from the snapshot image, recreate the databases, rerun the session. Nobody edits agent-written code. After a second infrastructure error on the same CR, the environment is fixed and the CR retried within 12 hours; if that is not possible, that CR and the rest of the run are recorded as failed with the tokens actually spent, and the run stays in the analysis (decision D-010). A billing error from the API (no credit, spend cap) is not an infrastructure error and not a failed CR: it pauses every run, and the interrupted step reruns from its snapshot with its tokens kept (decision D-008).

### Test neutrality and determinism

- Behaviour tests call only the public HTTP API and never import internal modules.
- Infrastructure checks (Experiment A, CR7 and CR8) are separate, identical for every group, and are described under Experiment A.
- Two team members review every test before freezing. An earlier CR's tests check its behaviour in the form that survives every later CR of the same sequence (decision D-006). The review took place on 4 December: each reviewer used AI assistance and made every judgement personally; the findings, the responses and the resulting fixes are in `hidden/REVIEW.md`, and the fixed suite passed the fail-before/pass-after validation and the determinism check before the freeze (decision D-021).
- Determinism check: the full suite runs twice on an unchanged snapshot and must give identical results. This check is part of the pilot gate.
- Nothing the agent can see names its run, group, scenario or CR: the CR is given by title and text only, commits are named by step number, and workspace paths, the container hostname and feedback carry no identifiers. The condition block and the phase-0 document are the only intended differences (decision D-007).

### Infrastructure and openness

- The team server (32 vCPU, 64 GB RAM) runs orchestration, containers, tests and metrics; models run on the API. Each run gets its own Docker container (plus, from the first CR that requires one, a PostgreSQL container on an internal network for the agent, and a fresh one for each evaluation that needs it; decision D-015); 10 runs execute in parallel.
- Logs: one JSON line per CR with every metric, the API `usage` block of every request, and the full transcript.
- Harness, prompts, CRs, tests, raw data and analysis notebook go into a public repository linked from both essays.

## Measurements

The primary outcome in both experiments is **context-inclusive token consumption per run at the last CR**: every token the agent sent or received, cached or not. It measures what an assigned approach consumed, not the effort needed to deliver the specified system, so it is always reported beside delivery. Everything else is secondary and is reported beside it, never used to decide whether the primary result is reported.

### Primary outcome

For run r, with k = 0 the up-front phase (Experiment A) and repayment CRs included where they occur (Experiment B):

```latex
\text{cum}(r, K) = \sum_{k=0}^{K} \big( \text{input}(r,k) + \text{cache\_read}(r,k) + \text{cache\_write}(r,k) + \text{output}(r,k) \big)
```

- Tokens are counted in full whatever they cost, so the measure does not depend on whether caching worked. Uncached input, cache reads, cache writes and output are also reported separately, with dollar cost. Thinking tokens are part of output.
- K is the last CR of the sequence. Every run executes every CR, so the horizon is common to all runs.
- Feedback rounds, failed CRs and capped sessions count with the tokens actually spent.

For figures and for comparison with Nord et al. (2012), the cumulative value is divided by the reference's cumulative value at the same CR, never by summing per-CR percentages:

```latex
\text{relcum}(g, K) = \frac{\operatorname{median}_{r \in g}\ \text{cum}(r, K)}{\operatorname{median}_{r \in \text{ref}}\ \text{cum}(r, K)} \cdot 100\,\%
```

The reference is the pooled median of all three groups in the same scenario (A) and C0 in the same sequence (B). C0 has no repayment CRs, so a policy's excess over C0 is its interest plus its principal.

**Cost is read with delivery.** A run can spend fewer tokens because it delivered less. Every primary contrast is therefore reported beside delivered(K) and retained earlier functionality. A group is called cheaper only if its median delivered(K) is no more than 1 CR below the comparison group's; otherwise the result is reported as a cost–delivery trade-off, not an efficiency win.

### Secondary per-CR measures

| Measure | Source | Use |
| --- | --- | --- |
| Tool calls | Harness log | Effort, second angle |
| Files and modules touched, with the run's module count | git diff | Spread of a change; read with module count, because a modular codebase touches more, smaller files |
| Lines added + deleted | `git diff --numstat` | Size of the change |
| First-pass success, feedback rounds used | Test runs | Difficulty |
| Regressions (earlier CRs' tests now failing) | Full suite | Breakage |
| Failed CR, stop reason | Failure rules | Delivery |
| Dollar cost | API `usage` × published prices | Budget tracking; descriptive |
| Wall time | Harness log | Descriptive only |

### Structural indicators (snapshot after each CR)

These describe code structure. The essays call them debt only where they move together with measured change cost.

| Indicator | Tool | Definition |
| --- | --- | --- |
| Cross-domain function share (A and B) | Custom checker (sqlglot) | Functions whose SQL names tables of more than one domain ÷ functions whose SQL names at least one table, logged with that denominator. Each table is mapped to its domain from the brief; tables created later follow a frozen keyword rule, and the rest are assigned by two raters blind to group. Works on any code organisation, so it is identical for every group. Reported at baseline (the starting code) and after every CR (decision D-001) |
| Boundary-violation rate (B only) | import-linter | Broken contracts ÷ contracts. The contract set is fixed from the five domain packages of the B codebases (each may import only another's `api`). Not defined in A, whose starting code is one flat package |
| Cross-module data access (B only) | Custom checker | SQL statements in one domain package touching another domain's tables ÷ all SQL statements. In A the cross-domain function share stands in for it |
| Complexity | radon | Mean and maximum cyclomatic complexity per function |
| Size | cloc | Lines of code |

**Checker validation.** Before freezing, each checker runs on a fixture repository with 10 planted violations and 10 clean cases. It must flag all 10 violations and none of the clean cases.

### Design-work measures (Experiment A)

- **Documentation churn**: lines added and deleted under `docs/` per CR. Descriptive; it is not called waste.
- **Abandoned up-front decisions**: the phase-0 document lists every decision in a table (ID, decision, reason). The coding unit is one decision about one subject: “orders keep their data in table X” is one decision; the class list of one module is one decision about that module's internals. Each decision gets one category: storage, deployment, module boundary, public API or module internals. After the run, two raters independently mark each one *kept*, *changed* or *abandoned* against the final code and documents, using a written rubric. Outcome: abandoned count and listed count per category, with Cohen's κ. BDUF and Lean are compared only in the categories both fix up front (module boundaries, public APIs); storage, deployment and internals are BDUF-only and reported separately. Agile makes no up-front decisions by design.

### Reporting rule for agreement between measures

The primary token contrast is always reported with its interval, beside delivery, the token breakdown (uncached input, cache reads, cache writes, output), dollar cost, and the median tool calls and files touched. Where these point in different directions, the essay discusses it; they never suppress the token result.

## Experiment A – Essay 1: Lean vs BDUF/classic vs Agile

Experiment A tests the presentation's central claim (slide 8): when requirements change, Lean's “domain up front, details later” keeps the cost of change lower than BDUF and avoids the erosion of purely emergent design. It runs 36 runs: 3 practice bundles × 2 scenarios × 6 repetitions.

### Practice bundles

| Bundle | Phase 0 (before CR 1) | During each CR | Bundle-specific rule |
| --- | --- | --- | --- |
| **BDUF** (also stands for classic) | From the full brief: every module and class, data schemas, database choice, deployment model, and a numbered decision table | Follow the design | A deviation requires updating the design document in the same CR |
| **Agile** | Nothing; a README only | Write a failing test first, implement, then a refactoring step | Refactoring logged per CR, or “no refactoring needed” with a reason |
| **Lean** | Domain model, module boundaries, public APIs, shared vocabulary, a numbered decision table, and a list of deferred decisions, each with its trigger event. Explicitly **not** database, deployment or module internals | Keep boundaries and APIs; implement internals freely | At a trigger event, make the deferred decision and write a short decision record |

All bundles get the same brief and CRs. Phase-0 tokens count toward cumulative cost. Agile has a mandatory refactoring step because emergent design without refactoring would be a strawman.

**Classic architecture.** BDUF represents classic by default: they differ in degree, and the essay says so. The two-role classic extension (an architect session designs, a developer session may not change the design) runs only if the gate passes with time to spare. It adds 12 runs and about $2 (see Budget).

### Scenarios and change requests

The two scenarios share the brief and CRs 1–4 and differ in CRs 5–9. *Extend* = new feature within existing assumptions; *overturn* = invalidates an earlier assumption; *trigger* = settles a decision Lean deferred.

| # | Volatile scenario | Type | Stable scenario | Type |
| --- | --- | --- | --- | --- |
| 1 | Discount codes on orders | extend | (same) | extend |
| 2 | Stock availability on the product page | extend | (same) | extend |
| 3 | Order history per customer | extend | (same) | extend |
| 4 | Card and bank-transfer payment | extend | (same) | extend |
| 5 | Products stocked in several warehouses | overturn | Product reviews | extend |
| 6 | Prices in several currencies | overturn | Wishlist | extend |
| 7 | Payments must restart independently of the shop (separate process) | trigger | Invoice as PDF | extend |
| 8 | Accounting entries must be stored in the company PostgreSQL database | trigger | Shipping cost by weight | extend |
| 9 | Guest checkout without an account | overturn | Newsletter opt-in | extend |
| 10 | Reserve products for 15 minutes during checkout | extend | (same) | extend |

### Infrastructure acceptance checks (CR7 and CR8)

These run in addition to the HTTP behaviour tests, identically for all bundles.

CR 7 and CR 8 carry exact contracts so their tests do not depend on how the system is built:

- **CR 7 lifecycle contract.** `scripts/start.sh` starts the whole system; `scripts/start.sh payments` starts only the payments service and writes its process ID to `run/payments.pid`. Payments must answer within 10 seconds through the system's public entry point. The test kills the process in `run/payments.pid` and checks that orders still work and that payments recover after restart.
- **CR 8 mapping contract.** The company PostgreSQL database, reached through `ACCOUNTING_DATABASE_URL`, has a table `accounting_entries` with at least the columns reference, amount, currency and booking time, and every accounting entry is stored there. The accounting adapter reads `accounting_mapping.yaml`, which maps each order field to an accounting field. The infrastructure check inspects reference, amount and currency of every stored record against the paid orders; the export stays covered by the ordinary HTTP tests. A negative fixture that matches records by ID alone must fail the check. CR A08v carries the exact wording (decision D-005).

### Fidelity rubric

Scored from the transcript, the tool-call order and the git diffs, by an automated checklist and two independent raters. Independent ratings are stored before disagreements are discussed, and Cohen's κ is reported.

| Bundle | Rubric items |
| --- | --- |
| BDUF | Phase 0 names database, deployment model, every module with its classes, and data schemas, and changes only files under docs/ · every CR that adds or renames a module or class, or changes the schema, the database or the deployment, changes the design document in the same CR · at CR 10, at least 80% of code modules appear in the design |
| Lean | Phase 0 defines boundaries and APIs and does not fix database, deployment or internals · deferred decisions listed with triggers · phase 0 changes only files under docs/ · a decision record names each declared trigger event (CR 7, CR 8) when it occurs · every change to a public API between modules has a decision record |
| Agile | No design document in phase 0 · in each CR a test file is written and run failing before the first source edit · each CR logs a behaviour-preserving refactoring (tests green before and after) or “no refactoring needed” with a reason |

Fidelity is scored with a frozen sheet of atomic checks, one per rule and CR (for example: “CR 6 changed the design document”). A check that cannot apply to a run (a trigger event that did not change anything the rule covers) is marked not applicable and leaves the denominator. A run is faithful if it passes at least 80% of its applicable checks. Two raters score every run independently; disagreements are settled by discussion and κ is reported.

**Automated and human scoring** (decisions D-027, D-029). The automated test-first check recognises pytest runs with a `timeout` prefix and reads pytest's failure summary when a pipe hides the exit code. A check is scored automatically in all 36 runs if, on the six pilot runs, its automated result agrees with the raters' consensus with κ ≥ 0.6 (pooled over that check's items; with one category on both sides, 100% raw agreement is required). Checks below that, and checks without an automated rule, are rated by the two raters in all runs. The raters also rate every check in a seeded random sample of six full runs, two per bundle (A-stable-bduf-r1, A-volatile-bduf-r1, A-volatile-agile-r4, A-stable-agile-r1, A-stable-lean-r1, A-volatile-lean-r5). κ between automated and human scoring is reported for the pilot runs and for the sample.

### Hypotheses and how each is decided

Each run is reduced to a few numbers before any test, so runs, not CRs, are the units of analysis. T\_k is the run's context-inclusive token consumption on CR k.

- **L\_r** (late cost) = T5 + T6 + … + T10, the tokens spent on CRs 5–10.
- **S\_r** (structural-change ratio) = median(T5, T6, T9) ÷ median(T1, T2, T3, T4).
- **G\_r** (growth) = Theil–Sen slope of T\_k over CRs 1–10.

Each hypothesis below is labelled *confirmatory* (tested, enters the Holm family), *descriptive* (reported with an interval, no test) or *exploratory* (reported, never claimed).

- **H-A1 (confirmatory).** In the volatile scenario, Lean has lower total tokens at CR 10 than BDUF and than Agile. Supported only if both Holm-adjusted contrasts favour Lean *and* Lean's median delivered(10) is no more than 1 CR below each comparison group's.
- **H-A2 (confirmatory).** In the volatile scenario, Lean has lower late cost L\_r than BDUF and than Agile. Supported only if both Holm-adjusted contrasts favour Lean.
- **H-A3 (exploratory).** BDUF abandons more of its shared-category up-front decisions (module boundaries, public APIs) than Lean. Reported with counts, proportions and κ; not tested.
- **Descriptive.** S\_r and G\_r per group, with 95% bootstrap intervals. H-A4 (stable scenario): BDUF has the lowest late cost L\_r of the three bundles, and the ratio of median cum(10), BDUF ÷ Lean, is ≤ 1.00. This is the presentation's claim that up-front design pays off when requirements do not change; it is reported with intervals and not tested.

### Runs and outputs

- 3 bundles × 2 scenarios × 6 repetitions = **36 runs, 360 CR sessions + 24 phase-0 sessions** (BDUF and Lean only).
- **Figure A1**: cumulative tokens relative to the scenario reference over CRs 0–10, median line per bundle with a pointwise 95% band, panels stable and volatile. The first CR after which Lean stays below BDUF is marked if it exists.
- **Table A1**, per bundle × scenario: phase-0 tokens; cum(4); tokens on CRs 5–10; cum(10); abandoned decisions; cross-domain function share at baseline and at CR 10; regressions; delivered(10); failed CRs; collapsed runs; fidelity compliance; tool-result clearings and tokens cleared (descriptive, decision D-017).

### What Experiment A does not test

Culture, collective ownership, human communication, the architect's role (unless the extension runs) and anything beyond 10 changes. The essay covers these from literature and states that the experiment cannot settle whether “Lean is not a compromise”.

## Experiment B – Essay 2: Prioritising architectural debt (hybrid)

Experiment B answers slide 2's question, “which architectural debt to resolve first when capacity does not cover everything”, in two stages. Stage 1 uses the agent to **measure** what each debt item costs: its interest per change and its repayment cost, early and late. Stage 2 feeds those measurements into a **Monte Carlo model** that compares the five repayment policies over thousands of change sequences. Two policies are also run for real with the agent, so the model's predictions are checked against measurement before any policy result is reported.

**Why hybrid.** Agents are needed only for what real code alone can tell us: what a debt item costs. Which policy wins, and under which conditions, depends on many possible change sequences, which a simulation covers far better than two hand-picked sequences. Literature figures (Nord et al. 2012) are never model inputs, so comparing the results with them is not circular. This design replaces v2's 72 policy runs and 18 ablation runs (1,212 sessions) with 408 sessions plus simulation.

### Seeded debt (slide 5)

| ID | Debt | How it is built in | Where it costs | Repayment CR |
| --- | --- | --- | --- | --- |
| D1 | Objednávky read Sklad's database directly | SQL on Sklad's tables inside the orders package; no Sklad API | CRs that change Sklad's schema or stock logic must also change Objednávky | R-D1: add a Sklad API (availability, reserve) and replace direct reads |
| D2 | Platby on a library reaching end of support | Platby use `paylib` 1.x, a small library we write, with a clumsy v1 API and a cleaner v2 | CRs touching Platby work around v1; after end of support a security check fails until migrated | R-D2: migrate to `paylib` 2 |
| D3 | Temporary accounting-export script | Standalone script with hard-coded SQL and output format | Only CRs that change the accounting format | R-D3: export module behind a formatter interface |

**Codebases.** C0 has no debt. D1-only, D2-only and D3-only each have one item and measure that item's cost (stage 1). C-debt has all three and is used only for the validation runs. All five pass the same test suite. `paylib` is self-written, so the end-of-support event is deterministic and offline.

### Stage 1 – measurement with the agent

**One calibration sequence of 10 feature CRs**, frozen before the pilot and tagged by the debt item each CR touches:

- 3 CRs touch D1 (Sklad schema or stock logic: reservations, several warehouses, back-orders)
- 3 CRs touch D2 (Platby: new payment method, refunds, and one after the end-of-support date)
- 2 CRs touch D3 (accounting-format changes)
- 2 CRs touch none of them (Katalóg only), to check that untouched debt costs nothing

**Runs** (6 repetitions each, matching the fixed group size in Statistics):

| Run type | What it measures | Runs | Sessions |
| --- | --- | --- | --- |
| C0 × 10 CRs | Base cost of every CR template | 6 | 60 |
| D*i*-only × 10 CRs, then R-D*i* as CR 11 | Excess of item *i* on each touching CR; post-calibration principal | 3 × 6 = 18 | 198 |
| R-D*i* alone on the starting D*i*-only codebase | Initial-state principal | 18 single sessions | 18 |
| Total |  | 24 runs + 18 sessions | 276 |

Stage 1 measures, for each debt item, its **initial-state principal** (the cost of repaying it at release 0) and its **post-calibration principal** (the cost of repaying it after the calibration CRs have touched it).

**Measured parameters**, each with a 95% bootstrap interval:

Stage 1 estimates, per debt item and CR template:

- **Base cost C0** and **excess** (the extra tokens a CR costs while the item is unpaid), each per template. Excess is described as template-specific; it is not assumed to carry over to other kinds of change.
- **Principal ratio**: post-calibration principal ÷ initial-state principal. A ratio above 1 is consistent with Nord's mechanism (principal grows as unpaid debt is built on) but, with two points, does not identify a growth law.
- **Repayment success rate**: the share of repayment sessions whose acceptance tests pass.
- **Breakage** is functional: a CR breaks if, after its last evaluation, its own acceptance tests fail or any earlier CR's tests now fail (a regression), counted once at onset. An item's breakage rate is the breaks per touching CR on its D-only codebase minus the C0 rate for the same templates, floored at 0. Event counts are reported; with zero observed events the stress case uses the rule-of-three upper bound 3/n. Tokens enter only the cost outcome (decision D-005).

**Debt status is tracked** by fixed checks, not by reading code: D1 by the cross-module SQL checker (any SQL in the orders package on Sklad's tables), D2 by the `paylib` major version in the lock file, D3 present if the export endpoint runs any standalone script or subprocess, or if the export script exists. The security check (D2's known vulnerability) is scored by the harness after each CR, inside the evaluation container with the library version from the snapshot's lock file; when no probe runs, D2's status stands in, and the log records which (decision D-009). It is never shown to the agent and never fails a CR, so it cannot change agent behaviour.

**Analysis populations** (decision D-024). The primary analysis is by assigned codebase (intention-to-treat): every stage-1 parameter is estimated from the codebase a run was assigned, whatever the debt status became during the run. A secondary analysis restricts the same estimates to CRs where the item was present before the CR, per `debt_status` on the previous step's line; it is reported beside the primary result, never replacing it. Debt the agent creates (an item absent before a CR and present after it) and debt it repays outside a repayment CR are counted per item and per group and reported as a descriptive result.

### Stage 2 – Monte Carlo model of repayment policies

A Python/NumPy model (about 300 lines, seeded random generator, in the same repository) simulates a release history:

Stage 2 simulates release histories with the stage-1 numbers:

- **Histories.** Each release draws CRs by resampling the calibrated CR templates. A sequence profile sets the shares q1–q3 of CRs that touch D1–D3 and q0 of CRs that touch none.
- **Principal.** Up to the calibrated touch count, principal follows the measured initial and post-calibration values; beyond it, principal is held at the post-calibration value (main analysis). Extending it linearly is a sensitivity analysis.
- **Repayment.** A repayment succeeds with the measured success rate. A failed repayment costs its tokens, leaves the item unpaid and is retried in the next free slot.
- **Policies are schedules** with at most one repayment per release. A total budget of 2 repayments over the horizon is the scarcity sensitivity analysis.
- **Incidents** (security findings, breakages) are counted and reported beside cost. They are never converted into tokens.
- **Assumption, stated:** after a successful repayment, the item adds no excess. Only the C-debt × P4 validation runs check it, in aggregate, through the CRs that follow R-D1 and R-D2; otherwise it is assumed (decision D-005).

Uncertainty is carried by parameter draws. For each of 2,000 draws: resample the stage-1 runs with replacement and re-estimate every parameter (C0 is resampled once per draw and shared by all policies). Then simulate 50 histories per policy, using the same random numbers for every policy (common random numbers), so policy differences are not noise between histories. Expected cum(K) per policy is the mean over the 50 histories; the **probability of being best** for a policy is the share of the 2,000 draws in which its expected cum(K) is the lowest.

**Profiles.**

Sequence profiles, fixed now:

- **Q-feature**: q1 = 0.5, q2 = 0.15, q3 = 0.1, q0 = 0.25 (feature work concentrated on the order–payment boundary).
- **Q-maint**: q1 = 0.15, q2 = 0.4, q3 = 0.3, q0 = 0.15 (maintenance-heavy).
- **Grid**: q1 ∈ {0.1, 0.2, 0.3, 0.4, 0.5, 0.6} × q2 = q3 ∈ {0.05, 0.10, 0.15, 0.20}, with q0 = 1 − q1 − q2 − q3: 24 profiles.

26 profiles in all.

Sensitivity analyses, all pre-registered and reported in full:

- principal held at the post-calibration value (main) vs extended linearly beyond the calibrated touch count;
- breakage at the observed rate vs the rule-of-three upper bound;
- CRs that touch several items at once; clustered vs dispersed touches over releases;
- a total budget of 2 repayments instead of one per release;
- a residual-adjusted model that adds the validation gap as a per-release term (exploratory).

The 12-release horizon is dropped; the horizon is 5 releases of 2 CRs, the range stage 1 and validation measure (decision D-005).

The model is checked in two parts before it is used. **Accounting check:** with fixed seeds and hand-set parameters, the simulator's cum(K) matches a hand calculation exactly. **Recovery check:** generate synthetic stage-1 data from known parameters, 200 runs per group, fit the model, and recover each policy's expected cum(K) within 10% or 500 tokens, whichever is larger.

### Policies (fixed schedules, not agent decisions)

| Policy | Order | Schedule |
| --- | --- | --- |
| P0 Never repay | none | Repayment slot unused |
| P1 Technical risk first | D2, D1, D3 | One per release, releases 1–3 |
| P2 Business impact first | D1, D3, D2 | One per release, releases 1–3 |
| P3 Cheapest first | D3, D1, D2 | One per release, releases 1–3 |
| P4 Combined (slide 13) | D1, then D2; D3 kept | D1 in release 1, D2 in release 3 |

### Validation runs – does the model predict reality?

C-debt (all three items) runs the same 10 CRs, as 5 releases of 2, under two policies with the real agent:

| Run type | Runs | Sessions |
| --- | --- | --- |
| C-debt × P0 | 6 | 60 |
| C-debt × P4 (R-D1 before release 1, R-D2 before release 3) | 6 | 72 |

The validation stage is a **limited combination check**: real agent runs of P4 and P0 on the combined-debt codebase C-debt, which no stage-1 run used, compared with the model's prediction for the same 10 CRs. The CRs themselves are not held out: the check tests whether item-level measurements combine into whole-policy costs, not whether they transfer to unseen kinds of change. Prediction error is reported per policy with a bootstrap interval. A gap for P0 is reported as *aggregate model discrepancy*; the design cannot say which part of the model causes it. The residual-adjusted model in the sensitivity list is exploratory and never replaces the main result.

### Hypotheses and how each is decided

- **H-B1.** In each sequence profile, the policy with the lowest expected cum(K) is named. Policies within 5% of it count as tied. A policy is reported as best only if its probability of being best is at least 0.5.
- **H-B2.** P0 (never repay) is cheapest at release 1 and has the highest expected cum(K) at release 5. Break-even is the first release from which P0 stays more expensive than the comparison policy; ∞ if that never happens.
- **H-B3.** Confirmatory: each item's excess is above 0 (Holm family B). Descriptive: the probability of the ordering excess(D1) > excess(D2) > excess(D3). D3 is called near zero only if its interval lies within ±5% of C0; otherwise it is inconclusive.
- **H-B4.** A profile has a winner if its top policy beats the second by more than 5% with probability at least 0.8; otherwise the profile has no distinguishable winner. The share of the 24 grid profiles with each winner is reported.
- **H-B5.** The model is supported if both prediction-error intervals (P4 and P0) lie within ±15%, refuted if either lies entirely outside ±15%, and inconclusive otherwise. The sign of the P4 − P0 difference, predicted and observed, is reported beside it.

If H-B5 is refuted or inconclusive, the fallback applies: stage-2 results are reported as assumption-based worked examples, not predictions, and the measured stage-1 numbers carry the conclusions.

### Outputs

- **Figure B1**: expected cum(K) by release for each policy under Q-feature and Q-maint, with 90% predictive bands.
- **Figure B2**: winning policy over the 24-profile grid (q1 on one axis, q2 = q3 on the other), shaded by probability of being best; profiles with no distinguishable winner are marked.
- **Table B1**, per item and template: C0, excess, principal ratio, repayment success rate, breakage events, with 95% bootstrap intervals; tool-result clearings and tokens cleared per template (descriptive medians, decision D-017).
- **Table B2**, per profile and policy: expected cum(5), probability of being best, break-even release, incidents.
- **Table B3**, validation: predicted vs observed cum(K) for P4 and P0, prediction error with interval, H-B5 verdict.

### Link to governance and what is not tested

The debt register (slide 8) is the input: each policy is derived from register fields (risk, business impact, size), and Table B1 is what a register's size and risk columns would hold if they were measured. Principles, the ARB and model currency (slides 6–9) are not simulated; the essay covers them from the lecture and TOGAF. The v2 extension P5 (ARB as an LLM council) is dropped: a council's judgement cannot be simulated, and running it with the agent would bring back the cost the hybrid removes.

## Statistics

The unit of analysis is a whole run, with a fixed **6 runs per group**; every assigned run is analysed. The study is exploratory: effect sizes and intervals carry the results, and one pre-registered test family per experiment guards the headline claims.

### Analysis population

- **Primary**: all assigned runs, including runs with failed CRs, collapse flags or low fidelity.
- **Secondary, labelled as such**: Experiment A restricted to fidelity-compliant runs; both experiments restricted to runs with no failed CR. These are conditional on an outcome of the run and are never presented as a correction for bias.

### Strata and families

- Experiment A is analysed per scenario. Experiment B's measured runs use one sequence; its simulation results are reported per profile.
- C0 is the reference for normalisation in figures, and the comparison arm in the three interest contrasts of family B.
- **Family A, 4 contrasts** in the volatile scenario: Lean vs BDUF and Lean vs Agile on cum(10) (H-A1), and the same two on late cost L\_r (H-A2). The stable scenario is descriptive (H-A4).
- **Family B,** 4 contrasts on measured runs: D1-only, D2-only and D3-only each vs C0 on tokens summed over that item's touching CRs, and C-debt P4 vs P0 on cum(10).

### Test

- Two-sided exact Mann–Whitney U, 6 vs 6, with Holm correction at α = 0.05 within each family. No omnibus Kruskal–Wallis step.
- With 6 vs 6 there are 924 equally likely splits, so the smallest attainable p is 2/924 = 0.0022, and one swapped pair gives 0.0043. Holm's first threshold is 0.0125 in both families (4 contrasts each), so clear separations can pass. Six runs is a choice for precision, not the minimum: 5 vs 5 would also reach significance (smallest p = 2/252 = 0.0079, below 0.0125). Simulation outputs get no p-values: they are model predictions, reported as expected values, probabilities of ranking first and 90% intervals.

### Estimates and intervals

- Median, interquartile range, ratio of medians, and Cliff's δ for each contrast.
- 95% percentile bootstrap intervals from 10,000 resamples. Whole runs are resampled within each group, and the reference median (scenario pool in A, C0 in B) is recomputed inside every resample.
- Measured bands in figures are pointwise 95% bootstrap intervals; simulated bands are 90% predictive intervals. Each caption says which.

### Power

With 6 runs per group, only large separations reach significance, roughly Cohen's d ≥ 2. Before freezing, the analysis notebook simulates the actual procedure (exact test plus Holm, log-normal costs) for d = 1.5, 2 and 3, and the pre-registration records the result. Effects below that are reported as “not detectable at this sample size”, never as “no difference”.

### Pre-registration

Hypotheses, estimand tables, CR sequences, tests, harness version, this analysis code and the Experiment B simulation model (structure, profiles, sensitivity settings) are committed with a timestamp on 4 December, before the pilot. Pilot runs are not part of the main analysis.

Decisions taken before the freeze are recorded in `prereg/decisions.md` and are part of the pre-registration:

| Decision | What it settles |
| --- | --- |
| D-001 | Experiment A's skeleton is one flat package; the cross-domain function share replaces the boundary-violation rate in A |
| D-002 | Baseline line at step 0; SQL-function count logged as the share's denominator; D3 signature; brief wording |
| D-003 | Neutral set of preinstalled packages; test clock; environment variables; paylib 2 provides signature verification and 1 does not; shared CR texts; per-track A10 reference |
| D-004 | Starting size per experiment: B codebases about 1,500–2,500 lines, A skeleton about 400–700 |
| D-005 | Breakage is functional, counted at onset, net of C0; 5-release horizon; repaid state checked only by the P4 validation runs; the CR8 check reads the stored PostgreSQL records |
| D-006 | Earlier tests check behaviour in the form that survives later CRs; unparsed SQL counts string literals only |
| D-007 | Feedback rule; nothing the agent can see identifies its condition |
| D-008 | Spend guard checked between steps; a billing error pauses every run and is never an infrastructure error or a failed CR |
| D-009 | Security check runs in the evaluation container; probe or fallback is logged |
| D-010 | A second infrastructure error on one CR stops the run until it is retried |
| D-011 | Caps per session: 1,000,000 tokens, 80 tool calls, $0.08, output and prompt guard unchanged; pilot gate on the share of capped sessions |
| D-012 | CR titles never shown; neutral codebase text; phase-0 code changes logged and checked; existing technology stays Lean's default |
| D-013 | Two development runs before the freeze (A volatile × BDUF, B C-debt P4) are excluded from all analysis and kept separately; the tag follows the teammates' neutrality review; the dollar cap compares actual cumulative spend and prices only the next request pessimistically |
| D-014 | Caps raised after the development runs: 2,000,000 tokens, 60,000 output tokens, $0.06 per session (ceiling $66.96); 80 tool calls and the 95,000-token prompt guard unchanged |
| D-015 | From the first CR that requires PostgreSQL, the agent has one for the rest of the run, on an internal per-run network with no route out, reached through ACCOUNTING\_DATABASE\_URL; identical for all groups |
| D-016 | Agent environment: the images carry a uv cache so dependency locking works offline; login shells keep the project environment first in PATH; identical for all groups |
| D-017 | Old tool results are cleared by the API's server-side context editing once a prompt passes 60,000 tokens (at least 30,000 tokens per batch, the 6 most recent kept); identical for all groups; clearings and tokens cleared logged and reported descriptively |
| D-018 | Dollar cap $0.08 per session (ceiling $89.28); the other D-014 caps unchanged |
| D-019 | A process the agent's own command kills comes back to it as a failed command with its exit code, never as an infrastructure error or a session restart; the command supervisor ignores catchable signals |
| D-020 | Pre-registered contingency for gate 7: if context\_cap causes most cap stops, lower the clearing batch from 30,000 to 15,000 tokens; if token or dollar caps cause them, raise that cap by 50%; no other change in response to gate 7 |
| D-021 | Neutrality review by two team members, AI-assisted, judgements their own; 12 of 31 files fixed, among them the CR 7 infrastructure check, which had required payment-history reads to fail during the payments downtime; the evaluator tells the test process which CRs it evaluates |
| D-022 | Pilot gate 7 failed for BDUF (3 of 22 sessions on the token cap); under D-020 the total-token cap is raised to 3,000,000, no re-pilot; other caps unchanged, so some sessions may stop on the dollar cap instead; cap stops reported per group and cap |
| D-023 | Pilot gate 6 failed (no excess for D2 or D3); rules for whether each touching CR exercised its item, fixed before the diffs were inspected; a fix and re-pilot of B only if an item was not exercised |
| D-024 | Experiment B primary analysis by assigned codebase (intention-to-treat); secondary analysis on CRs with the item present before the CR; agent-created and agent-repaid debt reported per group |
| D-025 | B06 did not exercise D2 because paylib had no refund; both paylib versions gain a refund in their own charge conventions, B06 text gains one sentence (card refunds go through the payment provider), codebases and images rebuilt, B re-piloted |
| D-026 | Gate 6 is met if each debt item is exercised by its touching CRs; excess at or below zero is a result, not a gate failure |
| D-027 | Automated test-first check fixed before any scoring: timeout-prefixed pytest runs recognised, failures read from pytest's output when a pipe hides the exit code |
| D-028 | Contingency, not applied: if an Agile pilot run fails gate 3, the Agile instruction adds "Before changing any non-test file, run the new test and confirm it fails." and only the two Agile runs are re-piloted |
| D-029 | Fidelity of the full A runs: automated scoring per check where automated-vs-human κ ≥ 0.6 on the pilot runs, human rating otherwise; humans also rate a seeded sample of 6 full runs; both κ reported |

## Pilot and go/no-go gate

The pilot on 5 December runs complete sequences, including the late overturn and trigger CRs, and decides scope with one table. The sample size is fixed at 6 and does not depend on the pilot.

### Pilot runs

| Part | Runs | Sessions |
| --- | --- | --- |
| Experiment A: 3 bundles × volatile scenario × 2 runs, CRs 1–10 | 6 | 64 (incl. 4 phase-0) |
| Experiment B stage 1: C0, D1-only, D2-only, D3-only × 1 run each, all 10 CRs, with late and early repayments | 4 | 46 |
| Experiment B validation: C-debt × P4 × 1 run | 1 | 12 |
| Total | 11 | 122 |

### Gate criteria, checked in this order

1. **Harness**: every pilot run finishes without manual fixes, and the determinism check passes.
2. **Delivery**: fewer than 20% of the experiment's pilot CRs fail.
3. **Fidelity (A only)**: both pilot runs of every bundle are compliant (≥ 80% of rubric items).
4. **Checks reachable (A only)**: the CR7 and CR8 infrastructure checks pass in at least one pilot run, which shows they can be passed.
5. **Cost and throughput**: measured cost per session × planned sessions ≤ $80, and measured throughput finishes the plan within 24 hours of run time without sustained HTTP 429 errors.
6. **Model (B only)**: the simulation passes both parts of its model check (accounting and recovery) and runs end to end on pilot parameters, and each debt item is exercised by its touching CRs (decision D-023 rules). Measured excess at or below zero is a result reported with its interval, not a gate failure, because gate 6 tests visibility of the seeded debt, and short-term cheap debt is consistent with Nord et al. (2012) (decision D-026).
7. **Caps**: a cap (total tokens, output tokens, tool calls, prompt size or dollars) ends at most 10% of the pilot sessions in every group. If gate 7 fails in the pilot and `context_cap` causes most of the cap stops, the one permitted adjustment is lowering the context-editing minimum clearing batch from 30,000 to 15,000 tokens, applied identically to all groups and recorded as an amendment before the full runs. If token or dollar caps cause them, the one permitted adjustment is raising that cap by 50%. No other change is allowed in response to gate 7 (decision D-020).

### Decisions

| Experiment A | Experiment B | Decision |
| --- | --- | --- |
| Pass | Pass | Full plan. 6 December: B stage 1 and validation runs, then A. 7 December: simulation and sensitivity analyses |
| Fail | Pass | Run B in full. Fix A once (prompt or harness) and re-pilot A on the morning of 6 December from the re-pilot reserve. If it fails again, Essay 1 becomes a feasibility report: A's pilot reported as preliminary, plus worked examples labelled assumption-based |
| Pass | Fail | Run A in full. Fix B once and re-pilot from the reserve. If stage 1 fails again, Essay 2 becomes a feasibility report: B's pilot reported as preliminary, plus Monte Carlo worked examples whose parameters are labelled assumption-based |
| Fail | Fail | Fix both once and re-pilot both from the 122-session reserve, B first. An experiment that still fails gets its feasibility report, as above |

Every fix is recorded as a timestamped amendment to the pre-registration before its re-pilot starts.

**Only criterion 5 fails**: first lower parallelism and extend runs into 8 December. If that is not enough, the registered reduced branch applies: drop the optional two-role classic extension, then run B's validation for P4 only (−60 sessions). In the reduced branch there is no P0 discrepancy check, family B has 3 contrasts (D1, D2 and D3 each vs C0; Holm's first threshold 0.0167), and H-B5 judges P4 alone. Repetitions stay at 6 per group, the registered sample size.

## Budget

The study needs about **1,116 agent sessions** and an estimated **$26 in API cost with prompt caching**. If caching fails, the dollar cap ends sessions early and cost approaches the ceiling. It can never exceed **$89**: every session is capped at $0.08, 3,000,000 tokens in total (decision D-022) and 60,000 output tokens, and the prompt-size guard keeps every request in the lower price tier. A $100 hard limit covers all three. Compute, including the Monte Carlo simulation, runs on the team server, and the review runs on a ChatGPT subscription, so neither adds cost.

### Prices used

Claude Haiku 5.5 on the Claude API, USD per million tokens ([Anthropic pricing](https://platform.claude.com/docs/en/about-claude/pricing), read 2 December 2026):

| Prompt size | Input | 5-min cache write | Cache read | Output |
| --- | --- | --- | --- | --- |
| ≤ 100,000 tokens | $0.10 | $0.125 | $0.01 | $0.50 |
| > 100,000 tokens | $0.50 | $0.625 | $0.05 | $2.50 |

The higher tier applies to a whole request once its prompt passes 100,000 tokens, which is why the harness's prompt-size guard stops at 95,000.

### Per-session assumption

The rerun of the D-013 development runs under the D-014 caps (3 December, 23 sessions: A volatile × BDUF and B C-debt P4) measured on average 733,000 tokens and $0.023 per session (the most expensive $0.050), with 93% of input read from cache and 7% written. The estimate uses these values: 712,800 cumulative input and 20,600 output per session, thinking included. Late Experiment A CRs cost more than the average. Two later runs of Experiment A alone, under decisions D-017 to D-019, measured $0.035 and $0.027 per session. The pilot replaces the estimate with measured values.

- **With caching** (93% of input read from cache, 7% written, as measured): 662,200 × $0.01 + 50,600 × $0.125 + 20,600 × $0.50, per million = **$0.023 per session**.
- **Without caching**: 712,800 × $0.10 + 20,600 × $0.50, per million = **$0.082 per session**, above the dollar cap: without caching, sessions would end on the cap early and cost would approach the ceiling.
- **Ceiling**: the harness sets every request's max\_tokens so that the session's cost, with each prompt priced at the highest lower-tier input price (cache write, $0.125), stays within **$0.08 per session**. No session can cost more (decisions D-011, D-014, D-018).

### Ledger

| Item | Sessions | With caching | Ceiling |
| --- | --- | --- | --- |
| Experiment A: 36 runs × 10 CRs + 24 phase-0 | 384 | $8.91 | $30.72 |
| Experiment B stage 1: 24 runs (C0 and single-debt, with late repayments) + 18 early repayments | 276 | $6.40 | $22.08 |
| Experiment B validation: 12 runs on C-debt (P0, P4) | 132 | $3.06 | $10.56 |
| Experiment B stage 2: Monte Carlo simulation | 0 | $0 | $0 |
| Pilot | 122 | $2.83 | $9.76 |
| Re-pilot reserve (both experiments, one full pilot) | 122 | $2.83 | $9.76 |
| Contingency: 10% of main runs for infrastructure restarts | 80 | $1.86 | $6.40 |
| Total | 1,116 | $25.89 | $89.28 |

Optional extension, not in the total: the two-role classic condition (about 160 sessions, about $4). P5 ARB-as-council is dropped in this revision.

### Spending controls

- Hold API credit for the pilot ($20 is on the key). Before the full runs, top up to cover the pilot's projection for the remaining sessions; the $89.28 ceiling stays inside the $100 limit, and running out of credit pauses all runs (decision D-008).
- Set a $100 monthly spend limit in the Claude Console.
- The harness sums cost from each response's `usage` block and pauses all runs at $90, checked between steps, so the overshoot is at most one step per parallel worker. A billing error from the API pauses all runs at once (decision D-008).
- The pilot must show cache reads above 50% of input tokens. If they are lower, something in the prefix changes between requests, and it is fixed before the full runs.

### Throughput

1,116 sessions × about 3 minutes ÷ 10 in parallel ≈ **5.6 hours** of run time, plus restarts. The Monte Carlo simulation (2,000 parameter draws × 50 histories × 26 profiles × 5 policies, plus sensitivity settings) takes minutes on the 32-core server. At 10 parallel sessions the uncached input is roughly 100,000 tokens a minute and output roughly 50,000 a minute; cache reads do not count toward the Claude API's input-token rate limit on most models. New accounts start on a low usage tier, so check the Console's limits page after buying credit. The pilot measures whether throttling occurs (gate criterion 5).

## Timeline and team

The work fits in 10 days because the pilot on 5 December is the single decision point, and the full runs need about 5–6 hours of agent run time plus minutes of simulation.

&#91;embedded content: Team 8 plan · 2–12 December 2026\]

Full runs can spill into 8 December if throttling forces lower parallelism; analysis then starts the same evening.

### Team split (proposal, swap freely)

| Person | Owns |
| --- | --- |
| Dániel Ruzsik | Essay 1 lead; Experiment A CR texts; fidelity rubric; first fidelity rater |
| Dominik Hajko | Essay 2 lead; Experiment B CR texts; incident definitions and debt tags; policy schedules; single-debt codebase specs; simulation profiles and sensitivity settings |
| Ivana Števulová | Test neutrality review; running the harness and watching spend; analysis and figures; both Method sections; second fidelity rater |

Claude builds the harness, the e-shop variants, the checkers with their validation fixtures, the Monte Carlo model and the analysis notebook. The team writes and reviews CR texts and tests, where domain judgement matters.

### Deliverables by 4 December (pre-registration)

- [ ] Frozen CR texts and hidden tests, reviewed by two members: Experiment A's two scenarios; Experiment B's 10-CR calibration sequence and three repayment CRs
- [ ] Infrastructure checks for CR7 and CR8, tested on a hand-made solution; the CR8 ID-only negative fixture fails as required
- [ ] Five Experiment B codebases (C0, C-debt, D1-only, D2-only, D3-only) passing the same suite
- [ ] Checker validation fixtures passing; fidelity scoring sheet and decision taxonomy frozen
- [ ] Monte Carlo model passing its accounting and recovery checks
- [ ] Analysis notebook with the power simulation result
- [ ] Pre-registration commit with timestamp

## Threats to validity

The largest remaining threat is construct validity: tokens spent by one model following a prompt stand in for development effort under an architectural approach. Each known threat has a mitigation; what remains goes into the essays' discussion sections.

| Threat | Type | Mitigation | What remains (stated in the essay) |
| --- | --- | --- | --- |
| We measure the prompt, not the approach | Construct | Behavioural fidelity rubric; condition blocks describe practices, never names; estimand stated as a practice bundle | The bundle as this agent enacts it |
| Bundles differ in more than planning (tests, refactoring) | Construct | Claims limited to whole bundles | Cannot isolate deferred decisions alone |
| Tokens are not developer-days | Construct | Tool calls and files touched reported beside every contrast; claims about direction and shape, not magnitude | Transfer to human teams is argued, not shown |
| Structural indicators are not debt | Construct | Renamed; validated checkers; read together with measured cost | Indicators cover only what the checkers detect |
| The starting code hands every bundle its module boundaries | Construct | Experiment A's skeleton is one flat package, unstructured by design, so boundaries are what the bundles decide. A structure-agnostic indicator (cross-domain function share, tables mapped to domains from the brief) replaces the boundary-violation rate and is computed identically for every bundle (decision D-001) | The indicator sees only SQL written directly in a function; access through generic helpers or an ORM is reported as unparsed |
| Agile as a strawman | Construct | Mandatory test-first and refactoring step | Refactoring quality depends on the model |
| Lean collapses into Agile plus a document | Construct | Trigger CRs 7 and 8 settle deferred decisions | Only two trigger CRs per run |
| Tests favour one architecture | Internal | HTTP-only behaviour tests; infrastructure checks identical for all; two reviewers; frozen | — |
| Leftover database state changes test results | Internal | Every database recreated before each evaluation; determinism check in the gate | — |
| Clearing old tool output changes what the agent sees | Internal | One rule for all groups, applied by the API (D-017); the 6 most recent tool results, every message and the agent's own turns stay; the agent can run any tool again; clearings and tokens cleared logged per session and reported in Tables A1 and B1 | Groups whose sessions read more (larger design documents) are cleared more often, so clearing can interact with the bundle; reported, not corrected |
| Caps and clearing were calibrated on one group | Internal | All development runs that set the caps and clearing (D-013 to D-019) were Experiment A volatile × BDUF; the pilot covers all groups, and gate 7 with its pre-registered contingency (D-020) applies to every group | Other groups may hit caps or be cleared differently; the pilot measures this before the full runs, and stops are reported per group |
| Excluding runs biases groups | Internal | All runs in the primary analysis; no early stop | Secondary analyses are conditional |
| Cheaper by delivering less | Internal | delivered(K) reported beside every cost contrast; “cheaper” needs delivery within 1 CR | Trade-offs are reported, not resolved |
| Cost measure favours the business policy | Internal | Incidents reported beside cost, never converted into tokens | Readers weigh incidents against cost themselves |
| We chose the CR sequences | Researcher bias | A: two scenarios, frozen and published before runs. B: policies compared over 26 simulated sequence profiles, not two hand-picked sequences | Other sequences could rank groups differently |
| Agents degrade over iterations (SlopCodeBench) | Internal | Present in every group; C0 measures it directly | May interact with the bundle; reported if seen |
| Run-to-run randomness | Conclusion | 6 runs, exact tests with Holm, bootstrap intervals, effect sizes | Medium effects stay undetected |
| Small system, 10–15 changes | External | Curve shapes compared with literature, not absolute numbers | Long-term effects unknown |
| Later CRs are different changes, not the same change made later | External | Figure A1 described as qualitative consistency with Boehm and Beck, not a direct timing test | A direct test would need matched changes at different stages |
| One model | External | Same model everywhere removes the model as a confounder | Results may be model-specific |
| Self-written `paylib` | External | Modelled on a real migration pattern (renamed calls, changed error model) | Real migrations are larger |
| Simulation results restate the model's assumptions | Construct | Parameters measured, not assumed; literature never a model input; limited combination check (H-B5); pre-registered sensitivity analyses | Model structure is still assumed: additive items, principal held beyond the calibrated touches, no excess after repayment |
| Extrapolation beyond the measured range | External | Horizon kept at 5 releases, the measured range; principal growth beyond the calibrated touches only as a sensitivity analysis | Results beyond 5 releases are not claimed |
| CR 7 and CR 8 contracts tell every bundle how to build the change | Construct | Contracts fix only the testable interface (start script, PID file, mapping file), identical for all bundles; the internal design stays open | Lean's advantage at trigger CRs is measured as ease of accommodating a given decision, not quality of making it |
| Some hypotheses partly hold by construction (H-B3: excess above 0; H-B2: P0 cheapest at release 1) | Construct | Treated as manipulation checks in the essay; conclusions rest on magnitudes, the ordering of items and the break-even release | — |

## Outputs, essay structure and references

Each essay sets its measured curves against one published claim, which earns the 4 comparison points: Boehm vs Beck on the cost of change for Essay 1, and Nord et al.'s cumulative-cost curve for Essay 2.

### What we compare against

- **Essay 1.** Boehm (1981) and Beck (2000) on whether late changes cost more; Figure A1 is checked for qualitative consistency with each position, with Lean as a third. Coplien & Bjørnvig (2010) for H-A2 and H-A3. Ford, Parsons & Kua (2017): the cross-domain function share is a fitness function. Orlanski et al. (2026): does up-front structure change the erosion rate where prompt guidance did not?
- **Essay 2.** Nord et al. (2012): the quick path was cheaper until the second release and about 55% more expensive by the end, compared with our break-even release. Fowler (2019): interest as extra cost on each change, which Table B1 measures. Lenarduzzi et al. (2021): technical, business and cost views side by side. Franco et al. (2016): the same family of simulation models, with measured instead of assumed parameters. Nord's figures are compared with the results but never fed into the model, so the comparison is not circular in the main design. It checks Nord's numbers, not the accumulation mechanism, which the model assumes.

### Essay structure (each essay, at most 5 pages)

| Part | Pages | Content |
| --- | --- | --- |
| Introduction | 0.5 | Problem, research question, contribution |
| Background | 1.0 | Theory condensed from the presentation |
| Method | 1.0 | Platform and experiment, compressed; link to the repository for detail |
| Results | 1.0 | One figure, one table, key numbers |
| Discussion | 1.25 | Interpretation, comparison with literature, threats |
| Conclusion | 0.25 | Answer to the research question, limits |
| **Total** | **5.0** | References excluded |

### References

1. Beck, K. (2000). *Extreme Programming Explained: Embrace Change*. Addison-Wesley.
2. Boehm, B. W. (1981). *Software Engineering Economics*. Prentice Hall.
3. Coplien, J. O., & Bjørnvig, G. (2010). *Lean Architecture: for Agile Software Development*. Wiley.
4. Ford, N., Parsons, R., & Kua, P. (2017). *Building Evolutionary Architectures*. O'Reilly.
5. Poppendieck, M., & Poppendieck, T. (2003). *Lean Software Development: An Agile Toolkit*. Addison-Wesley.
6. Fowler, M. (2009). [Technical Debt Quadrant](https://martinfowler.com/bliki/TechnicalDebtQuadrant.html).
7. Fowler, M. (2019). [Technical Debt](https://martinfowler.com/bliki/TechnicalDebt.html).
8. Lenarduzzi, V., Besker, T., Taibi, D., Martini, A., & Arcelli Fontana, F. (2021). A systematic literature review on technical debt prioritization. *Journal of Systems and Software*, 171, 110827. [doi:10.1016/j.jss.2020.110827](https://doi.org/10.1016/j.jss.2020.110827)
9. Li, Z., Avgeriou, P., & Liang, P. (2015). A systematic mapping study on technical debt and its management. *Journal of Systems and Software*, 101, 193–220. [doi:10.1016/j.jss.2014.12.027](https://doi.org/10.1016/j.jss.2014.12.027)
10. Nord, R. L., Ozkaya, I., Kruchten, P., & Gonzalez-Rojas, M. (2012). In search of a metric for managing architectural technical debt. *WICSA/ECSA*, 91–100. [doi:10.1109/WICSA-ECSA.212.17](https://doi.org/10.1109/WICSA-ECSA.212.17)
11. Franco, E. F., et al. (2016). An analysis of technical debt management through resources allocation policies in software maintenance process. *Proc. 34th International System Dynamics Conference*. [arXiv:1609.06868](https://arxiv.org/abs/1609.06868)
12. The Open Group. *TOGAF Standard*: Architecture Principles; Architecture Board.
13. Putera, J., & Patoprstý, M. (2025). *Maintaining SW architecture*. Lecture 10, FIIT STU.
14. Orlanski, G., et al. (2026). SlopCodeBench: Benchmarking how coding agents degrade over long-horizon iterative tasks. [arXiv:2603.24755](https://arxiv.org/abs/2603.24755)
15. SWE-CI: evaluating coding agents on long-term code evolution (2026). [arXiv:2603.03823](https://arxiv.org/html/2603.03823v1)
16. Hoogenboom, B. J., & Manske, R. C. (2012). How to write a scientific article. *Int J Sports Phys Ther*, 7(5), 512–517. [PMC3474301](https://pmc.ncbi.nlm.nih.gov/articles/PMC3474301/)
17. Anthropic. [Pricing](https://platform.claude.com/docs/en/about-claude/pricing), read 2 December 2026.

References 1–16 are carried over from v1 and were not re-checked for this version. Before submission, verify page numbers and the exact Boehm and Beck passages used.
