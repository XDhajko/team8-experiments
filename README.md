# Team 8 experiments: Lean Architecture and Architectural Debt

This repository holds both experiments for our two essays in Architektúra softvéru (FIIT STU):

- **Essay 1:** what Lean Architecture is and how it differs from classic, Agile and BDUF architecture. Tested by **Experiment A**.
- **Essay 2:** how to manage architectural debt while maintaining software. Tested by **Experiment B**.

This page explains in plain words what we test and how. It also tells the two reviewers what to do on **4 December, 14:00–17:00** ([jump to the review guide](#the-neutrality-review-4-december-1400-1700)).

The full, binding specification is [docs/PROTOCOL.md](docs/PROTOCOL.md). Every decision we made along the way, with its reason, is in [prereg/decisions.md](prereg/decisions.md). If this README and the protocol ever disagree, the protocol wins.

---

## The idea in one paragraph

We can't hire 36 developer teams, so we use an AI coding agent (Claude Haiku 5.5) as a stand-in developer. We give it a small e-shop and a fixed list of **change requests (CRs)**: short business-language tasks such as "add discount codes to orders". Each CR is done in a fresh session with no memory of earlier sessions. Hidden tests then check whether the shop does what the CR asked. We measure how many **tokens** (the agent's units of reading and writing) each change costs. Tokens are our stand-in for developer effort. The only thing we vary between groups is the **way of working** (Experiment A) or **when debt gets repaid** (Experiment B). Everything else is identical: model, shop, CRs, tests and limits.

Everything (CR texts, tests, prompts, hypotheses, analysis code) is frozen and tagged in git **before** the first real run. That is what "pre-registered" means: we can't adjust anything after seeing results.

---

## What happens for every single change request

```mermaid
flowchart LR
    A["Snapshot the code<br/>(git commit)"] --> B["Fresh agent session<br/>prompt + CR text"]
    B --> C["Agent reads, edits,<br/>runs its own tests"]
    C --> D{"Agent says<br/>'done'<br/>or hits a limit"}
    D --> E["Clean reset:<br/>fresh database, restart shop"]
    E --> F["Hidden tests run:<br/>this CR + all earlier CRs"]
    F -->|"some fail<br/>(max 2 times)"| G["Agent gets only the<br/>names of failing tests"]
    G --> C
    F -->|"pass, or no<br/>retries left"| H["Log tokens, cost,<br/>results; next CR"]
```

- The agent works in a locked container with **no internet**. It can never see the hidden tests (the `hidden/` folder).
- Each session has limits: $0.08, 2 million tokens, 60,000 output tokens, 80 tool calls, and a maximum prompt size. When a limit is hit the session stops, and the reason is recorded.
- A failed CR is **not fixed by us**. The run just continues with the next CR, as a real project would.
- **Every token counts**, including design work before the first CR and the retry rounds after failing tests.

---

## Experiment A: does Lean Architecture make change cheaper?

**The claim we test** (from our Lean presentation, slide 8): when requirements change, Lean's "domain up front, details later" keeps change cheaper than BDUF (everything designed up front), and avoids the slow decay of Agile with no design at all.

### Three groups (practice bundles)

Each group gets the same short system brief and the same 10 CRs. Only a small "how this team works" block in the prompt differs. It never names the methodology. You can read the blocks in [prompts/](prompts/).

| Group | Before CR 1 ("phase 0") | During each CR |
| --- | --- | --- |
| **BDUF** (also stands for classic) | Writes a full design: every module and class, database tables, database choice, deployment | Follows the design; any deviation means updating the design document in the same CR |
| **Agile** | Nothing; no design document | Writes a failing test first, then the code, then a refactoring step, logged every time |
| **Lean** | Writes only the stable part: domain model, module boundaries, public APIs, vocabulary, plus a list of **deferred decisions**, each with the event that triggers it. Database and deployment are deliberately left open | Keeps boundaries and APIs; when a trigger event arrives, makes that decision then and writes a short decision record |

### Two scenarios: stable vs volatile requirements

CRs 1–4 and 10 are the same in both scenarios. CRs 5–9 differ.

| # | Volatile scenario | Kind | Stable scenario |
| --- | --- | --- | --- |
| 1 | Discount codes on orders | extend | (same) |
| 2 | Stock availability on the product page | extend | (same) |
| 3 | Order history per customer | extend | (same) |
| 4 | Card and bank-transfer payment | extend | (same) |
| 5 | Products stocked in several warehouses | **overturn** | Product reviews |
| 6 | Prices in several currencies | **overturn** | Wishlist |
| 7 | Payments must restart independently of the shop | **trigger** | Invoice as PDF |
| 8 | Accounting entries in the company PostgreSQL database | **trigger** | Shipping cost by weight |
| 9 | Guest checkout without an account | **overturn** | Newsletter opt-in |
| 10 | Reserve products for 15 minutes during checkout | extend | (same) |

- **extend:** a new feature that fits existing assumptions.
- **overturn:** breaks an earlier assumption (e.g. "one warehouse").
- **trigger:** the moment one of Lean's deferred decisions has to be made (process separation, database choice).

```mermaid
flowchart TB
    subgraph G["3 groups"]
        BDUF
        Agile
        Lean
    end
    subgraph S["2 scenarios"]
        Stable["Stable: only extend CRs"]
        Volatile["Volatile: overturn + trigger CRs"]
    end
    G --> X["3 × 2 × 6 repetitions<br/>= 36 runs of 10 CRs"]
    S --> X
    X --> M["Measure: tokens per CR,<br/>delivered CRs, code structure,<br/>abandoned design decisions"]
```

**Main hypotheses:**
- **H-A1:** in the volatile scenario, Lean's total tokens at CR 10 are lower than both BDUF's and Agile's, without delivering noticeably fewer CRs.
- **H-A2:** in the volatile scenario, Lean's cost for the late CRs (5–10) is lower than BDUF's and Agile's.
- **Described, not tested:** in the stable scenario BDUF may be cheapest. That is the "up-front design pays off when nothing changes" side of the argument.

We also check **fidelity**: did each group really work its way (did BDUF update its design, did Agile write tests first)? Two of us rate this independently from the transcripts.

---

## Experiment B: which architectural debt should be repaid first?

**The question** (from our debt presentation, slide 2): when there isn't time to fix all debt, what should be fixed first?

We build three known debt items into the shop on purpose:

| Debt | What it is | When it costs extra | Repayment CR |
| --- | --- | --- | --- |
| **D1** | Orders read the warehouse database tables directly (no proper interface) | Every change to stock or warehouses must also touch orders | R-D1: add a stock interface and use it |
| **D2** | Payments use an old library (`paylib` 1) that loses support | Every payment change works around the clumsy old API; after end of support a security check fails | R-D2: migrate to `paylib` 2 |
| **D3** | Accounting export is a quick standalone script with hard-coded SQL | Only changes to the accounting format | R-D3: proper export module |

Experiment B runs in **two stages**:

```mermaid
flowchart LR
    subgraph S1["Stage 1: measure with the agent"]
        C0["Clean shop (C0)<br/>10 CRs"]
        D1["D1-only shop<br/>10 CRs + repay"]
        D2["D2-only shop<br/>10 CRs + repay"]
        D3["D3-only shop<br/>10 CRs + repay"]
    end
    S1 -->|"extra cost per change (interest),<br/>cost to repay (principal)"| MC["Stage 2: Monte Carlo model<br/>simulates thousands of<br/>change sequences"]
    MC --> P["Compare 5 repayment policies:<br/>never / risk first / business first /<br/>cheapest first / combined"]
    V["Validation: shop with all 3 debts,<br/>real agent, 2 policies"] -.->|"does the model<br/>predict reality?"| MC
```

1. **Stage 1 (agent measures):** the same 10 feature CRs run on a clean shop and on three shops that each have one debt item. The difference in tokens is the debt's **interest**: what it costs per change. Running the repayment CR, early and late, gives its **principal**: what it costs to fix.
2. **Stage 2 (simulation):** a small model uses these measured numbers to simulate thousands of possible future change sequences and compares five repayment policies. The result is which policy is cheapest, how sure we are (as a probability), and whether the answer changes with the kind of work coming up.
3. **Validation:** the real agent runs the shop with all three debts under two of the policies. We check whether the model's prediction matches what actually happened (within ±15%).

Its 10 calibration CRs are B01–B10 in [crs/b/](crs/b/). Each is tagged with the debt item it touches; two touch none, to check that untouched debt costs nothing.

---

## Timeline

```mermaid
gantt
    dateFormat YYYY-MM-DD
    axisFormat %d %b
    section Freeze
    Prompt approval at noon          :milestone, 2026-12-04, 0d
    Neutrality review (14-17)        :crit, 2026-12-04, 1d
    Freeze tag in git                :milestone, 2026-12-04, 0d
    section Runs
    Pilot (go / no-go gate)          :2026-12-05, 1d
    Full runs                        :2026-12-06, 2d
    section Writing
    Analysis and essays              :2026-12-08, 4d
    Essays due                       :milestone, 2026-12-12, 0d
```

The **pilot** (5 Dec) is a small rehearsal of 122 sessions. It has 7 pass/fail criteria: the harness works, most CRs can be delivered, the groups follow their rules, the infrastructure checks are passable, cost fits the budget, the model checks pass, and few sessions hit limits. The full runs start only if it passes. The total cost ceiling is $89.

---

## The neutrality review (4 December, 14:00–17:00)

### Why it matters

The hidden tests decide whether each CR "passed". If a test is unfair, for example if it only passes when the code is built one particular way, it secretly favours one group. That would bias the whole experiment. Our protocol therefore says two team members review every test before the freeze. After the freeze, nothing can change.

### What you need

- A browser with this repository open. You don't need to install or run anything.
- About **5–6 minutes per file**. There are 31 files; each reviewer goes through all of them **independently**. Don't compare notes until both of you are done.
- Your column in the review sheet: [hidden/REVIEW.md](hidden/REVIEW.md). Reviewer 1 is Ivana, Reviewer 2 is Dániel (swap if you agree otherwise).

### How to review one file

```mermaid
flowchart LR
    A["Open the CR text<br/>crs/a/A05v.yaml"] --> B["Open its test<br/>hidden/tests/a/test_A05v.py"]
    B --> C["Go through the<br/>5 questions below"]
    C --> D{"All OK?"}
    D -->|yes| E["Write 'Pass'"]
    D -->|no| F["Write 'Fix:' + one line<br/>naming the test function<br/>and the problem"]
```

Each CR file (`crs/a/*.yaml`, `crs/b/*.yaml`) has the CR's `text` (what the business wants) and its `interface` (the exact HTTP endpoints the agent was told to build). The matching test file is named in its `hidden_tests` field. Shared test helpers (the `shop` object the tests use) are in [hidden/tests/conftest.py](hidden/tests/conftest.py).

### The five questions for every test file

1. **Does it test only through the HTTP API?**
   Tests must call the shop's endpoints (`shop.get(...)`, `shop.post(...)`) and never import the shop's Python code or read its database. A test that reads a specific table or imports a module favours code organised that way.
   - OK: `shop.get(f"/stock/{product}")["quantity"] == 4`
   - Not OK: `from app.sklad.service import ...`, or SQL in the test

2. **Does it ask only for what the CR text and interface say?**
   Every assertion should follow from the CR's `text` or `interface`. If a test checks something the agent was never told (a field name, an order, an error code, a status), it fails agents unfairly. Hidden extra requirements are the most common problem.

3. **Is each test self-contained?**
   Each test creates its own products, customers and warehouses (with fresh names from `shop.name()`) and doesn't rely on another test running first or on leftover data.

4. **Does it always give the same result?**
   No dependence on the real clock, random values, timing or sleeps. Time-based features (15-minute reservations) must use the shop's test clock (`shop` advances it through `/test/advance-clock`), never real waiting.

5. **Will it still be valid after the later CRs?**
   Each test keeps running after every later CR of its sequence. So an early test must check its feature in a form that later, legitimate changes won't break. Example: A02 (stock availability) is checked again after A05v (several warehouses), so A02's test must accept "available" as the total over all warehouses and must not assume there is only one. Check the later CRs of the same sequence (listed in the tables above) when you judge this.

**Also flag** anything in a CR text that hints at architecture (e.g. "add a reservation *service*" instead of "add reservations"). CRs must speak business language only.

### Special files

- [hidden/infra_checks/A07v.py](hidden/infra_checks/A07v.py) and [A08v.py](hidden/infra_checks/A08v.py) are not HTTP tests. They check the infrastructure contracts of CR 7 (payments run as a separate process that can be killed and restarted) and CR 8 (accounting entries stored in PostgreSQL). They may use only what the CR's `contract` field states: the start script, the pid file, the table and column names, the mapping file. Check that they ask for nothing beyond that contract.
- [hidden/tests/conftest.py](hidden/tests/conftest.py) is the shared helper. Check that it only talks HTTP and gives every test fresh data.

### How to hand in

Write `Pass`, or `Fix: test_xyz – <problem>`, for every file in your column of [hidden/REVIEW.md](hidden/REVIEW.md). Send your column to Dominik (a message or a copy of the table is fine) by 17:00. He fixes what you flag. The freeze script then reruns every check automatically before the tag:
- every test fails on the original shop and passes on a reference solution
- the test suite gives identical results twice in a row

When in doubt, flag it. A false alarm costs a minute; a biased test can't be undone after the freeze.

---

## Repository map

| Folder | What is in it |
| --- | --- |
| [docs/](docs/) | The protocol (the binding specification) and the build plan |
| [prereg/](prereg/) | Decision log; after the freeze, the frozen protocol and a hash manifest of every file |
| [crs/](crs/) | Change requests: `a/` for Experiment A, `b/` for Experiment B (including repayments R-D1 to R-D3) |
| [hidden/](hidden/) | What the agent must never see: acceptance tests, infrastructure checks, reference solutions, the D2 security check |
| [codebases/](codebases/) | The starting shops the agent sees: the Experiment A skeleton and the five Experiment B variants (clean, all debts, one debt each) |
| [prompts/](prompts/) | The base prompt, the "how this team works" blocks and the phase-0 prompts |
| [harness/](harness/) | The code that runs the agent, containers, evaluation and logging |
| [checkers/](checkers/) | Static analysis: cross-domain SQL, complexity, debt status |
| [model/](model/) | The Monte Carlo model for Experiment B |
| [analysis/](analysis/) | Statistics, tables and figures |
| [matrices/](matrices/) | Which runs exist (groups × scenarios × repetitions) |
| [contracts/](contracts/) | Fixed interfaces between the parts above (log format, CR format, HTTP conventions) |
| [tests/](tests/) | Tests of the harness itself (not the hidden acceptance tests) |

Raw results (`results/`) are not committed. They will be published as a release archive with the essays.
