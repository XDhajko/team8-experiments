# Build Plan – Team 8 Experiments (harness, codebases, CRs, analysis)

Dec 3, 2026 · @D0do

## 1. Overview

You need one repository holding six things, frozen by the evening of 4 December: a harness that runs Haiku sessions with caps, six e-shop codebases, 28 change requests with hidden tests and reference solutions, the checkers, the Monte Carlo model and the analysis notebook. The protocol (v2/v3) is the specification; this plan turns it into buildable work packages.

**What gets built**

1. **Harness**: runs one agent session per CR against a sandboxed repository, enforces the caps, evaluates with hidden tests, logs everything, and schedules hundreds of runs in parallel with a spend guard.
2. **Codebases**: the Experiment A skeleton, and for Experiment B C0, D1-only, D2-only, D3-only and C-debt, plus `paylib` v1 and v2.
3. **Change requests**: 15 for Experiment A (CRs 1–4 shared, 5–9 in two variants, 10 shared), 10 calibration CRs and 3 repayment CRs for Experiment B. Each has a text, hidden tests and a reference solution.
4. **Checkers**: boundary checker, cross-module SQL checker, complexity and size, debt-status and security checks, each validated on planted fixtures.
5. **Monte Carlo model** with its accounting and recovery checks.
6. **Analysis notebook**: tests, bootstrap, figures and tables, plus the power simulation.

**Who does what**

| Role | Does | Never does |
| --- | --- | --- |
| **You** | Approve interface contracts and CR texts; run the pilot and the full runs; decide at the gate | Hand-write code that an agent can write against a spec |
| **Claude (Claude Code), lead** | Owns repo layout and contracts; writes the harness core; splits work into packages; reviews and merges every worker's output; runs the integration tests | Lets a worker change a contract without approval |
| **Codex workers** | One work package each, against a frozen contract, with its own done-when test | Touch files outside their package; see the hidden tests of another package unless assigned |

**Ground rules for every agent**

- **Contracts first.** Section 3 is frozen before any worker starts. Workers code against it; changing it needs your approval.
- **Hidden material stays hidden.** Hidden tests, reference solutions, the security check and other CRs' texts are never copied into a codebase image or into anything the agent under test can read.
- **Everything is reproducible.** Fixed seeds, pinned dependencies (uv lock file), Docker images tagged by digest, no network inside agent containers.
- **Every package ships with a test** that proves its done-when condition. No package is merged without it passing.
- **After the pre-registration tag on 4 December**, frozen files (CRs, tests, prompts, analysis code, model) change only through a written, timestamped amendment.

## 2. Repository layout

One repository, `team8-experiments`, with a hard split between what the agent under test may see (`codebases/`) and what it must never see (`hidden/`). Package numbers (WP) refer to section 4.

```
team8-experiments/
├── README.md                   # how to run everything; links the protocol
├── pyproject.toml, uv.lock     # harness + analysis deps, pinned
├── contracts/                  # WP0, frozen first
│   ├── cr_schema.json          # CR file format
│   ├── run_matrix_schema.json  # one row per planned run
│   ├── log_schema.json         # one JSON line per CR session
│   ├── codebase_manifest.json  # modules, owned tables, public api packages
│   └── http_api.md             # every endpoint the tests may call
├── harness/                    # WP1, WP2, WP11
│   ├── agent_loop.py           # one session: prompts, tools, caps, usage ledger
│   ├── tools.py                # read_file, write_file, edit_file, list_dir, run_shell
│   ├── sandbox.py              # docker create/exec/snapshot/restore, no network
│   ├── evaluate.py             # reset DBs, migrate, seed, start, run hidden tests
│   ├── run.py                  # executes one run: CR loop, repayments, logging
│   ├── orchestrate.py          # matrix → parallel workers, resume, spend guard
│   └── ledger.py               # token + dollar accounting, global $90 pause
├── prompts/                    # WP6
│   ├── base.md
│   ├── condition_bduf.md, condition_agile.md, condition_lean.md
│   └── phase0_bduf.md, phase0_lean.md
├── codebases/                  # WP3, WP4; each becomes a Docker image
│   ├── a_skeleton/             # Experiment A start: brief + minimal app
│   ├── b_c0/, b_d1only/, b_d2only/, b_d3only/, b_cdebt/
│   └── paylib/                 # v1 and v2, installed from a local wheel index
├── crs/                        # WP5: texts only, agent-visible one at a time
│   ├── a/ A01.yaml … A10.yaml, A05v.yaml … A09v.yaml, A05s.yaml … A09s.yaml
│   └── b/ B01.yaml … B10.yaml, R-D1.yaml, R-D2.yaml, R-D3.yaml
├── hidden/                     # NEVER mounted into an agent container
│   ├── tests/a/, tests/b/      # pytest, HTTP only, one file per CR
│   ├── infra_checks/           # CR7 lifecycle, CR8 mapping + ID-only negative fixture
│   ├── security_check/         # D2 vulnerability probe
│   └── reference/              # reference solutions per CR, as git patches
├── checkers/                   # WP7
│   ├── boundary.py, cross_sql.py, complexity.py, debt_status.py
│   └── fixtures/               # 10 planted violations + 10 clean cases each
├── matrices/                   # run matrices: pilot.yaml, exp_a.yaml, exp_b.yaml
├── model/                      # WP10: Monte Carlo
│   ├── simulate.py, params.py, profiles.yaml
│   └── tests/                  # accounting + recovery checks
├── analysis/                   # WP9
│   ├── analysis.py             # every pre-registered number, figure, table
│   ├── power_sim.py
│   └── fidelity_sheet.py       # generates rating sheets from logs (WP8)
├── results/                    # gitignored raw logs; published as a release archive
└── prereg/                     # protocol export, manifest of file hashes, amendments
```

**Visibility rule, enforced in code**: `sandbox.py` copies only `codebases/<variant>/` into the agent's container, and `run.py` passes only the current CR's `text` field to the agent. `hidden/` is mounted only into the separate evaluation container, read-only. A unit test asserts that no path under `hidden/` or `crs/` appears in any agent container.

## 3. Interface contracts (WP0, freeze before any worker starts)

Five small files let six workers build in parallel without colliding. Claude drafts them in the first hour; you approve them; nobody changes them afterwards without your approval.

### 3.1 CR file (`crs/<exp>/<id>.yaml`)

The hidden tests can only call endpoints the agent was told about, so each CR has a business text **and** an interface block. The interface block describes external behaviour (paths, JSON fields, status codes), never internal design. This is the one place where the protocol's "never hint at architecture" rule needs care: endpoints yes, modules and tables no.

```yaml
id: A02
experiment: A
scenario: both            # both | volatile | stable | (B: calibration | repayment)
type: extend              # extend | overturn | trigger | repayment
touches: [sklad]          # analysis-only tags, never shown to the agent
debt_items: []            # B only: [D1] etc., never shown
text: |
  Customers want to see whether a product is in stock before ordering.
  Show the available quantity on the product detail.
interface: |
  GET /products/{id} adds field "available": integer >= 0.
  Placing an order for more than "available" returns 409.
contract: null            # CR7/CR8 only: the lifecycle or mapping contract text
hidden_tests: hidden/tests/a/test_A02.py
reference: hidden/reference/a/A02.patch
```

The agent receives `text` + `interface` (+ `contract` where present). Everything else is harness-only.

### 3.2 Run matrix (`matrices/*.yaml`)

One row per planned run. The orchestrator never invents runs; it executes rows.

```yaml
- run_id: A-volatile-lean-r3
  experiment: A
  group: lean               # bduf | agile | lean | (B: c0 | d1only | ... | cdebt_p0 | cdebt_p4)
  scenario: volatile        # A: stable | volatile; B: calibration
  rep: 3
  codebase: a_skeleton
  phase0: phase0_lean       # or null
  steps: [A01, A02, A03, A04, A05v, A06v, A07v, A08v, A09v, A10]
  # B validation example: steps: [R-D1, B01, B02, B03, B04, R-D2, B05, ...]
```

### 3.3 Log line (`results/<run_id>.jsonl`, one line per session)

Required fields:

- **identity**: run\_id, experiment, group, scenario, rep, step\_index, cr\_id, step\_kind (phase0 | feature | repayment), image\_digest, commit\_before, commit\_after
- **usage**: uncached\_input, cache\_read, cache\_write, output, total\_tokens (sum of the four), requests, tool\_calls, usd
- **outcome**: stop\_reason, feedback\_rounds, cr\_passed, earlier\_passing, earlier\_total, delivered\_so\_far, regressions, infra\_restarts
- **diff**: files\_changed, modules\_changed, module\_count, lines\_added, lines\_deleted, docs\_lines\_added, docs\_lines\_deleted
- **structure** (snapshot after the step): boundary\_violation\_rate, cross\_sql\_rate, cc\_mean, cc\_max, loc
- **B only**: debt\_status {D1, D2, D3}, security\_check\_failed
- **timing**: started\_at, ended\_at, wall\_seconds

Full transcripts go to `results/transcripts/<run_id>/<step_index>.json`.

### 3.4 Codebase manifest (`contracts/codebase_manifest.json`)

For each domain (katalog, objednavky, platby, sklad, uctovnictvo): package path, its public `api` package, and its owned tables. The boundary checker, the SQL checker and the import-linter contracts are generated from this one file, so they are identical for every group.

### 3.5 HTTP API spec (`contracts/http_api.md`)

Every endpoint that exists in C0 and the Experiment A skeleton, with request and response JSON and status codes, plus the conventions: JSON only, IDs as integers, money as integer cents with a currency code, errors as `{"error": "<code>"}` with 4xx status. Hidden tests use only this spec and the interface blocks of earlier CRs.

## 4. Work packages

Thirteen packages in three waves: contracts (WP0) first, then six workers in parallel, then integration and freeze. Each package is done only when its done-when test passes in CI on the server.

| WP | Package | Owner | Needs | Done when |
| --- | --- | --- | --- | --- |
| 0 | Interface contracts | Claude lead | — | You approved the five files in `contracts/` |
| 1 | Agent loop, tools, usage ledger | Claude lead | 0 | Mock-model tests trigger every cap and stop reason; ledger equals summed API usage; one real Haiku session finishes a toy CR |
| 2 | Sandbox and evaluation | Codex 1 | 0 | Hidden tests pass on the reference track and fail on the state before each CR; two evaluations of one snapshot give identical results; agent container has no network and no hidden paths |
| 3 | Experiment A skeleton and brief | Codex 2 | 0 | `scripts/start.sh` serves `/health`; migrate and seed run; brief is one page |
| 4 | Experiment B codebases and `paylib` | Codex 2 | 0, 3 | C0, D1-only, D2-only, D3-only, C-debt pass the same suite; each D-only differs from C0 only by its debt patch; debt-status checker reports the expected state for all five |
| 5 | Hidden tests, reference solutions, infra checks | Codex 3 | 0, 3, 4, CR texts | Every CR: tests fail before and pass after its reference patch, earlier tests still pass; CR8 ID-only fixture fails; teammate neutrality review signed off |
| 6 | Prompts | Claude lead | 0 | Base, three condition blocks, two phase-0 prompts approved; a test confirms no methodology names appear in them |
| 7 | Checkers | Codex 4 | 0 | Each checker flags all 10 planted violations and none of the 10 clean cases |
| 8 | Fidelity sheet and decision taxonomy | Codex 5 | 0 | Generates a per-run sheet from logs and diffs; automated checks filled; manual checks exported as CSV for two raters |
| 9 | Analysis notebook and power simulation | Codex 5 | 0 | Produces every pre-registered figure and table from synthetic logs with known effects, and recovers those effects |
| 10 | Monte Carlo model | Codex 6 | 0 | Accounting check exact against a hand calculation; recovery check within 10% or 500 tokens |
| 11 | Orchestrator, resume, spend guard | Claude lead | 1, 2 | 6 mock runs in parallel; a killed run resumes at the right step; guard pauses at a low test threshold; one real run of 2 CRs end to end |
| 12 | Freeze and pre-registration | You + Claude | all | Hash manifest, git tag `prereg-2026-12-04`, protocol export in `prereg/` |

### WP1 – Agent loop (Claude lead writes this itself)

- Anthropic Python SDK, model `claude-haiku-5-5`, settings exactly as in the protocol (effort medium, prompt caching on). Base prompt and tool definitions byte-identical across sessions so the prefix caches.
- **Before every request**: count the prompt with the token-counting endpoint. Prompt over 95,000 → stop with `context_cap`. Total so far + prompt would cross 300,000 → `token_cap`. Set `max_tokens` to the remaining output allowance (30,000 minus output so far).
- **Ledger**: from each response's usage block, add uncached input, cache reads, cache writes and output. Total tokens = their sum. Dollar cost from the protocol's price table.
- **Tools**: `read_file(path, offset, limit)`, `write_file(path, content)`, `edit_file(path, old, new)`, `list_dir(path)`, `run_shell(cmd)` via `docker exec`, 120 s timeout, output truncated to a fixed length (same rule for all groups, logged).
- **Done** = the model ends its turn without a tool call. Then evaluate; on failure, if no cap was hit, send one user message listing failing test names. At most 2 feedback rounds.
- **Stop reasons**: done, tool\_cap, token\_cap, output\_cap, context\_cap, feedback\_exhausted, infra\_error.

### WP2 – Sandbox and evaluation

- Agent container: from the codebase image, `--network none`, workspace is a git repo on a host volume. Commit after every step.
- Evaluation container: fresh each time, from an evaluation image (same base plus test dependencies), with an exported copy of the snapshot and `hidden/` mounted read-only.
- Evaluation steps, in order: delete and recreate every database (SQLite file; PostgreSQL drop/create where present), run migrations, load the seed fixture, `scripts/start.sh`, wait for `/health`, run the current CR's tests and then all earlier CRs' tests in fixed order, write JUnit XML, parse. Over 10 minutes counts as failing.
- Experiment A from CR8: a PostgreSQL container on a per-run Docker network, its address in `ACCOUNTING_DATABASE_URL`.

### WP3 – Experiment A skeleton

FastAPI app with `/health`, `scripts/start.sh`, `scripts/migrate.py`, `scripts/seed.py`, pytest set up, and the one-page domain brief in `docs/brief.md`.

**Decision you must make now** (record it in the pre-registration): does the skeleton contain the five empty domain packages, each with an empty `api.py`?

- **Yes (recommended)**: the boundary checker has a fixed contract set from day one, as the protocol requires. Cost: module boundaries are partly given to every bundle, which narrows Lean's up-front advantage. State this as a limitation.
- **No**: boundaries emerge, but the violation rate is undefined for runs that never create the five packages.

### WP4 – Experiment B codebases

- Build **C0** first: five domains, endpoints per `http_api.md`, 1,500–2,500 lines, its own visible tests.
- Write each debt item as a **patch on C0**: D1 (Objednávky reads Sklad's tables with SQL; Sklad has no API), D2 (Platby on `paylib` 1.x instead of 2.x), D3 (accounting export as a standalone script with hard-coded SQL instead of a module with a formatter interface). Then D*i*-only = C0 + patch *i*, and C-debt = C0 + all three. This proves the variants differ only by the seeded debt.
- `paylib`: a small local package with a clumsy v1 API (positional arguments, string amounts, error codes instead of exceptions) and a clean v2. v1 also carries the planted weakness that `hidden/security_check/` probes.

### WP5 – Hidden tests and reference solutions

- 4–6 pytest tests per CR, HTTP only, using only `http_api.md` and interface blocks. About 120 tests for 28 CRs.
- A reference solution per CR as a git patch, applied in sequence: the Experiment A reference track starts from the skeleton (one per scenario); the B track starts from C0. Repayment CRs: tests check behaviour is unchanged **and** the debt-status checker shows the item resolved.
- Validation script: for each CR, tests fail on the state before its patch and pass after; all earlier tests still pass.
- CR7 lifecycle check and CR8 mapping check with the ID-only negative fixture, per the protocol.

### WP6 – Prompts

- `base.md`: task framing, tool use, “run the project's tests before you finish”, “end your turn when the change is complete”.
- Condition blocks describe practices operationally (protocol's bundle table) and never name a methodology. A test greps for banned words: BDUF, Big Design, Agile, Lean, Scrum, XP, emergent, Coplien.
- Phase-0 prompts for BDUF and Lean specify the decision table format (ID, decision, reason, category) so WP8 can parse it.

### WP7 – Checkers

- `boundary.py`: generates import-linter contracts from the manifest; reports broken ÷ total.
- `cross_sql.py`: finds SQL string literals per package (sqlglot), resolves table names, reports statements touching another domain's tables ÷ all statements.
- `complexity.py`: radon cyclomatic complexity (mean, max) and lines of code.
- `debt_status.py`: D1 by `cross_sql` from orders into Sklad's tables, D2 by `paylib` major version in the lock file, D3 by presence of the export script.

### WP8 – Fidelity sheet

Automated checks from transcripts and diffs (Agile: a test file written and run failing before the first source edit; BDUF: design doc changed in a CR that adds a module, class, schema, DB or deployment change; Lean: decision records under `docs/decisions/` at CR7 and CR8). Everything else goes into a CSV per run for two independent raters, plus the decision-taxonomy CSV for abandoned decisions.

### WP9 – Analysis

`analysis.py` computes cum(K), L\_r, S\_r, G\_r and delivered(K); the family A and B exact Mann–Whitney tests with Holm; Cliff's δ; bootstrap of whole runs with reference medians recomputed inside each resample; Figures A1, B1, B2; Tables A1, B1, B2, B3; the secondary analyses. `power_sim.py` runs the pre-registered power simulation. Both are tested on synthetic logs.

### WP10 – Monte Carlo model

Exactly the protocol's stage 2: template resampling, principal rule, repayment success rate, schedules, incidents counted separately, 2,000 parameter draws × 50 histories, common random numbers, 26 profiles, the sensitivity flags. Parameters are read from stage-1 logs through one function so the model never sees literature values.

### WP11 – Orchestrator

`python -m harness.orchestrate matrices/pilot.yaml --parallel 10`. A process pool runs one matrix row per worker; each step is checkpointed, so a restart resumes at the next step. Infrastructure errors follow the protocol's restart rule. The spend guard reads a shared ledger file under a lock and pauses all workers at $90. A `--mock` flag swaps the model for a scripted fake, so everything can be tested without spending.

## 5. Texts you prepare, and tasks that need teammates

Agents can draft every text below, but you approve each one, because these texts define what the experiment measures. Two kinds of task cannot go to agents at all: test neutrality review and fidelity rating. The protocol requires two humans for both, and an LLM rater would break its “no LLM judge” rule.

### 5.1 Texts (Claude drafts, you edit and approve)

| Text | How many | Source | Approve by |
| --- | --- | --- | --- |
| Domain brief for Experiment A (one page: the five domains, users, core flows) | 1 | Protocol + presentations | 3 Dec, 13:00 |
| HTTP API spec (`contracts/http_api.md`) | 1 | Brief + C0 design | 3 Dec, 13:00 |
| Experiment A CR texts with interface blocks | 15 | Protocol's scenario table; CR7/CR8 contracts verbatim | 3 Dec, 20:00 |
| Experiment B calibration CR texts | 10 | Draft list below | 3 Dec, 20:00 |
| Repayment CR texts R-D1, R-D2, R-D3 | 3 | Protocol's seeded-debt table | 3 Dec, 20:00 |
| Base prompt, three condition blocks, two phase-0 prompts | 6 | Protocol's bundle table | 4 Dec, 12:00 |
| Fidelity sheet (atomic checks) and decision taxonomy | 2 | Protocol's fidelity rubric and design-work measures | 4 Dec, 16:00 |
| Amendment log template (`prereg/amendments.md`) | 1 | — | 4 Dec, 20:00 |

**Draft list for Experiment B's calibration sequence** (5 releases of 2 CRs; the order is part of the frozen design):

| # | CR | Touches |
| --- | --- | --- |
| B01 | Product categories and filtering by category | none |
| B02 | Reserve stock for 15 minutes while the customer pays | D1 |
| B03 | Second payment method: bank transfer with a reference number | D2 |
| B04 | Accounting export adds a VAT breakdown per order | D3 |
| B05 | Stock kept in several warehouses; orders take from the nearest | D1 |
| B06 | Refunds for cancelled orders | D2 |
| B07 | Search products by name | none |
| B08 | Back-orders: accept orders for out-of-stock items and fill them on restock | D1 |
| B09 | Accounting moves to a new format with one line per order item | D3 |
| B10 | Payments: the provider now requires a signed confirmation callback (after end of support) | D2 |

In the validation runs, release 1 = B01–B02, release 2 = B03–B04, and so on; P4 repays D1 before release 1 and D2 before release 3.

### 5.2 Tasks that need your teammates

| Task | Who | When | Effort |
| --- | --- | --- | --- |
| Neutrality review of every hidden test and CR text (protocol: two reviewers) | Both teammates | 4 Dec afternoon | \~1.5 h each |
| Fidelity rating of all 36 Experiment A runs, independently | Two raters (protocol names Dániel and Ivana) | 7–8 Dec | \~3 h each |
| Abandoned-decision rating of the 24 BDUF and Lean runs | Same two raters | 7–8 Dec | \~1.5 h each |

Tell them today, so these hours are planned around their writing. Also update the protocol's team-split table: you now run the harness and the analysis, and Ivana's “running the harness” moves to you.

### 5.3 What you hand the team, and when

- **4 Dec evening**: the frozen protocol and CR lists, for the Method sections.
- **8 Dec**: Figures A1, B1, B2 and Tables A1, B1–B3 with a one-paragraph reading of each, for Results and Discussion.

## 6. Schedule, 3–5 December

The critical path is your CR texts, then the hidden tests and reference solutions (WP5): everything else runs in parallel and is easier. Four milestones tell you whether you are on track.

| When | Agents | You | Milestone |
| --- | --- | --- | --- |
| **3 Dec** 11:00–13:00 | Claude: WP0 contracts, domain brief, HTTP API spec | Decide the skeleton question (WP3); approve contracts | **M0** contracts frozen, 13:00 |
| 13:00–20:00 | Claude: WP1. Codex 1: WP2. Codex 2: WP3 then WP4. Codex 4: WP7. Codex 5: WP8, WP9. Codex 6: WP10. Claude drafts all 28 CR texts by 14:00 | Edit and approve the 28 CR texts | CR texts frozen, 20:00 |
| 20:00–24:00 | Codex 3: WP5 starts (tests + reference patches). Claude: WP11 with `--mock` | Review worker merges | **M1** mock end-to-end run, 22:00 |
| **4 Dec** 08:00–12:00 | WP5 continues; WP4 variants finished | Run one real Haiku smoke run (1 run × 2 CRs); check cost and cache share; approve prompts | **M2** real smoke run passes, 09:00 |
| 12:00–17:00 | WP5 validation script green; checkers, model, analysis pass their done-when tests | Teammates' neutrality review 14:00–17:00; you apply fixes |  |
| 17:00–20:00 | Full pilot matrix in `--mock`; fidelity sheet generated from mock logs | Final read-through of everything frozen | **M3** mock pilot clean, 19:00 |
| 20:00–22:00 | Hash manifest of frozen files | WP12: tag `prereg-2026-12-04`, export protocol to `prereg/` | Pre-registration done |
| **5 Dec** | Pilot: 11 runs, 122 sessions, about an hour | Determinism check; apply gate criteria 1–6; record the decision | Go / no-go |

### If you fall behind, cut in this order

1. The two-role classic extension (already optional).
2. Automated fidelity checks (WP8): raters fill the whole sheet by hand instead.
3. Move the freeze to 5 December morning and the pilot to the afternoon; full runs still fit 6–7 December.
4. The registered reduced branch for Experiment B: validation with P4 only.

**Never cut**: the fail-before/pass-after validation of hidden tests, the visibility rule for `hidden/`, the spend guard, and the pre-registration tag before the pilot. Losing any of these would invalidate results rather than shrink them.

## 7. Prompts to hand to the agents

Export both docs (this plan and the protocol) as Markdown into the repository as `docs/BUILD_PLAN.md` and `docs/PROTOCOL.md` first. Every prompt below points at those files, so agents read one source of truth instead of your paraphrase.

### 7.1 Kickoff prompt for Claude Code (lead)

```markdown
You are the lead engineer for a pre-registered experiment. Read docs/PROTOCOL.md
and docs/BUILD_PLAN.md completely before doing anything.

Your job:
1. Create the repository layout from BUILD_PLAN section 2.
2. Draft WP0 (BUILD_PLAN section 3): contracts/cr_schema.json, run_matrix_schema.json,
   log_schema.json, codebase_manifest.json, http_api.md. Also draft docs/brief.md.
   Stop and show me all six files for approval. Do not start other work until I approve.
3. After approval, write WP1 and WP11 yourself. Split WP2-WP10 into one task file
   each under tasks/WPn.md, using the worker template in BUILD_PLAN 7.2, for Codex workers.
4. Review every worker's branch against its done-when test and the contracts
   before merging. Reject changes to contracts/ or to files outside the package.
5. Draft all 28 CR texts (BUILD_PLAN 5.1) as crs/**/*.yaml for my approval.

Rules: never put anything from hidden/ or another CR's text where the agent under
test could read it; pin all dependencies; fixed seeds; every package needs a test
that proves its done-when condition. When the protocol and this plan disagree, the
protocol wins; tell me about the conflict.
```

### 7.2 Worker template (one per Codex task, written by the lead)

```markdown
# Task WPn: <name>

Context: read docs/PROTOCOL.md sections <...> and docs/BUILD_PLAN.md sections <...>.
Contracts you must follow (read-only): contracts/<files>.

You own only these paths: <paths>. Do not edit anything else. If a contract
seems wrong, stop and write the problem in tasks/WPn_questions.md.

Build: <bullet list from BUILD_PLAN section 4 for this package>.

Done when: <done-when from the WP table>, proven by tests in <path>,
runnable with: uv run pytest <path>.

Constraints: Python 3.12, dependencies added only to pyproject.toml with pinned
versions, no network in tests, fixed random seeds, no secrets in code.
Deliver on branch wp<n>; finish with a short summary of what you built and how
the done-when test proves it.
```

### 7.3 How to run it day to day

- Give each Codex worker its own git worktree and branch, so parallel work never collides.
- Check in at each milestone (M0–M3), not continuously: read the lead's merge summary and the done-when results.
- Keep the API key only on the server, as an environment variable read by `harness/`; workers building other packages never need it. Use `--mock` for every test that does not explicitly need the real model.
- Record every protocol-relevant decision you make (the skeleton question, any CR rewording after review) in `prereg/decisions.md` as you go, so the pre-registration on 4 December is a commit, not a writing task.
