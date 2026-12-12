# Lean Architecture and Architectural Debt: two pre-registered experiments with an AI coding agent

Team 8, Architektúra softvéru (FIIT STU), December 2026.

This repository holds the two experiments behind our two essays:

- **Experiment A** (essay 1): does Lean Architecture make change cheaper than Big Design Up Front (BDUF) or Agile with no up-front design?
- **Experiment B** (essay 2): when there is no time to repay all architectural debt, which debt should be repaid first, if any?

Everything here was pre-registered: the change requests, hidden tests, prompts, hypotheses and analysis code were frozen and tagged in git before the first real run. All results, including the ones that did not support our hypotheses, are reported below.

---

## The idea

We cannot hire dozens of development teams, so we use an AI coding agent (Claude Haiku 5.5) as a stand-in developer. It maintains a small e-shop through a fixed sequence of **change requests (CRs)**: short business-language tasks such as "add discount codes to orders". Each CR runs in a fresh session with no memory of earlier ones. Hidden tests then check whether the shop does what the CR asked.

We measure what each change costs in **tokens**: everything the agent reads and writes, including the design work before the first CR and every retry. Tokens are our proxy for developer effort. Between groups we vary only one thing: the **way of working** (A) or **when debt is repaid** (B). Model, shop, CRs, tests and limits are the same for everyone.

```mermaid
flowchart LR
    A["Snapshot the code"] --> B["Fresh agent session:<br/>prompt + CR text"]
    B --> C["Agent reads, edits,<br/>runs its own tests"]
    C --> D{"Agent says 'done'<br/>or hits a limit"}
    D --> E["Clean reset:<br/>fresh database, restart"]
    E --> F["Hidden tests:<br/>this CR + all earlier CRs"]
    F -->|"some fail<br/>(at most 2 retries)"| G["Agent sees only the<br/>names of failing tests"]
    G --> C
    F -->|"pass, or no<br/>retries left"| H["Log tokens and results;<br/>next CR"]
```

- The agent runs in a container with no internet access and never sees the hidden tests ([hidden/](hidden/)). The harness is in [harness/](harness/).
- Each session is capped at $0.08, 3,000,000 tokens, 60,000 output tokens and 80 tool calls. Every stop and its reason is logged.
- A failed CR is not fixed by us. The run continues with the next CR, as a real project would.

---

## Experiment A: Lean vs BDUF vs Agile

**Groups.** Each group gets the same system brief ([docs/brief.md](docs/brief.md)) and the same 10 CRs. Only a short "how this team works" block in the prompt differs, and it never names the methodology ([prompts/](prompts/)).

| Group | Before CR 1 ("phase 0") | During each CR |
|---|---|---|
| **BDUF** | Full design: modules, classes, tables, database, deployment | Follow the design and update it when the code deviates |
| **Agile** | No design document | Failing test first, then code, then a refactoring step |
| **Lean** | Only the stable part: domain, module boundaries, public APIs, plus a list of **deferred decisions** with their trigger events | Keep the boundaries; when a trigger arrives, decide then and write a decision record |

**Scenarios.** CRs 1–4 and 10 are shared. CRs 5–9 either extend the shop (**stable**) or overturn earlier assumptions and trigger Lean's deferred decisions, such as several warehouses, several currencies, payments as a separate process, or accounting in PostgreSQL (**volatile**). The CR texts are in [crs/a/](crs/a/).

**Design.** 3 groups × 2 scenarios × 6 repetitions = 36 runs of 10 CRs, 384 agent sessions. Two of us independently rated, by hand, whether every run actually followed its group's practices (fidelity): 35 of 36 runs did. The ratings are in [ratings/](ratings/).

### Result

![Cumulative tokens per group, stable and volatile](analysis/out/figure_a1.png)

Median total tokens over all 10 CRs, in millions (95% bootstrap interval):

| | BDUF | Agile | Lean |
|---|---|---|---|
| Stable | 5.83 (5.03–6.74) | **4.04** (3.56–4.60) | 4.95 (4.34–6.05) |
| Volatile | 8.36 (7.82–10.02) | **6.49** (5.99–7.67) | 8.28 (7.03–8.84) |

- **H-A1 and H-A2 are not supported.** We expected Lean to be cheapest when requirements change. Instead, Lean costs about the same as BDUF (ratio 0.99), and Agile is cheapest in both scenarios.
- Agile's lower cost did not come at the price of delivering less: only 3 of the 360 CRs failed, none of them in an Agile run.
- Agile's lead narrows after the volatile CRs 7–8, the two infrastructure changes (from 60% of the pooled median at CR 6 to 82% at CR 8), but it does not close.
- **Exploratory** (post hoc, D-034): a large part of BDUF's and Lean's extra cost is the agent re-reading its own design documents, about 21–30% of BDUF's input and 8–15% of Lean's, against 2–4% for Agile.

---

## Experiment B: which debt to repay first

We built three known debt items into the shop on purpose:

| Debt | What it is | Repayment CR |
|---|---|---|
| **D1** | Orders read the warehouse tables directly (no interface) | Add a stock interface and use it |
| **D2** | Payments use an outdated library (`paylib` 1) that loses support | Migrate to `paylib` 2 |
| **D3** | The accounting export is a standalone script with hard-coded SQL | Build a proper export module |

```mermaid
flowchart LR
    subgraph S1["Stage 1: measure with the agent"]
        C0["Clean shop (C0)"]
        D1["D1-only shop"]
        D2["D2-only shop"]
        D3["D3-only shop"]
    end
    S1 -->|"interest per change,<br/>cost to repay"| MC["Stage 2: Monte Carlo model<br/>of future releases"]
    MC --> P["Compare 5 repayment policies"]
    V["Validation: shop with all 3 debts,<br/>real agent, 2 policies"] -.->|"does the model<br/>predict reality?"| MC
```

1. **Stage 1.** The same 10 CRs ([crs/b/](crs/b/)) run on a clean shop and on three shops with one debt item each ([codebases/](codebases/)). The extra tokens on CRs that touch the debt are its **interest**; the repayment CR gives its **principal**.
2. **Stage 2.** A Monte Carlo model ([model/](model/)) uses these measurements to simulate future releases under five policies: P0 never repay, P1 technical risk first, P2 business impact first, P3 cheapest first, P4 combined.
3. **Validation.** The real agent runs a shop with all three debts under P0 and P4. The model's prediction must land within ±15% of what actually happened.

The pre-registered design had 6 repetitions per group (54 runs). Because those results were inconclusive, we pre-registered an extension to 12 repetitions (D-035) before running it. Both are reported; the n = 6 results stay primary.

### Result

![Expected cumulative tokens per repayment policy, model fitted on 12 runs](analysis/out-ext/figure_b1.png)

Interest, as the ratio of tokens on touching CRs in the debt shop to the clean shop (equivalent to no interest if the 90% interval lies within 0.80–1.20):

| | n = 6 (primary) | n = 12 (extension) |
|---|---|---|
| D1 | 1.01 (0.91–1.29) | **1.01 (0.92–1.10): no interest** |
| D2 | 0.95 (0.75–1.28) | 1.03 (0.92–1.27): unclear |
| D3 | 1.16 (0.93–1.56) | 1.04 (0.88–1.24): unclear |

- **H-B3 is not supported.** No debt item made changes measurably more expensive for the agent. At n = 12, D1 is shown to cost about the same as no debt.
- **The model's validation (H-B5)** was inconclusive at n = 6 and passed at n = 12: P0 −3.3%, P4 −7.5%. It still got the sign of the difference between the two policies wrong.
- **In the model, never repaying (P0) is cheapest in both profiles** (figure above). Repaying costs more in every release, because the principal is paid and no interest is saved. No policy is a clear winner in any of the 24 profiles of the sensitivity grid.
- The one cost the model does attribute to debt is security: P0 is the only policy with an expected security finding (D2's end of support).

---

## What this means

With an AI agent as the developer, up-front design documents cost more than they save. The agent re-reads them on every change, and the code is small enough to understand without them. By the same token, debt that a human would find costly to work around did not slow the agent down. These results hold for one small shop, one model and short change sequences. They do not show that architecture work is useless for human teams. The essays discuss these limits in detail.

---

## Pre-registration and changes

- **Tag `prereg-2026-12-04`** freezes the protocol, CRs, tests, prompts, hypotheses and analysis code before any real run. [prereg/manifest.json](prereg/manifest.json) holds the SHA-256 of every frozen file, and `scripts/freeze.py --verify` compares the tree against it.
- **Tag `results-primary-2026-12-07`** locks the primary results before the B extension was registered.
- **Every change after the freeze**, with its reason and date, is in [prereg/decisions.md](prereg/decisions.md) (D-001 to D-036). Examples: the token cap raised after the pilot (D-022), the Agile prompt amended after the fidelity pilot (D-031), the B extension (D-035) and its result (D-036). Exploratory analyses are labelled as such (D-034).
- [prereg/PROTOCOL.md](prereg/PROTOCOL.md) is the protocol as frozen, with the registered extension appended. [docs/PROTOCOL.md](docs/PROTOCOL.md) is the latest export of the team's working protocol, which also lists the amendments.

---

## Repository map

| Folder | Contents |
|---|---|
| [prereg/](prereg/) | Frozen protocol, hash manifest, decision log |
| [docs/](docs/) | Working protocol, the domain brief given to the agent, and [docs/build/](docs/build/): the build plan and the work packages used to build this repository |
| [crs/](crs/) | Change requests: `a/` for Experiment A, `b/` for Experiment B (with repayments R-D1 to R-D3) |
| [hidden/](hidden/) | What the agent never sees: acceptance tests, infrastructure checks, reference solutions, the D2 security check, the neutrality review of the tests |
| [codebases/](codebases/) | The starting shops: the A skeleton and the five B variants (clean, all debts, one debt each), plus `paylib` 1 and 2 |
| [prompts/](prompts/) | Base prompt, the per-group working blocks, phase-0 prompts |
| [harness/](harness/) | Runs the agent in containers, enforces caps, evaluates, logs, schedules runs within a spend limit |
| [checkers/](checkers/) | Static checks: cross-module SQL, module boundaries, complexity, debt status |
| [matrices/](matrices/) | Which runs exist: pilot, A, B, B extension |
| [ratings/](ratings/) | Human fidelity and design-decision ratings: both raters' sheets and the consensus |
| [analysis/](analysis/) | Statistics. Results: [RESULTS_SUMMARY.md](analysis/RESULTS_SUMMARY.md); outputs in `out/` (primary), `out-ext/` (B extension), `out-exploratory/` |
| [model/](model/) | Monte Carlo model; outputs in `out/`, `out-ext/` and one folder per registered sensitivity analysis |
| [contracts/](contracts/) | Fixed formats between the parts: log schema, CR schema, HTTP conventions |
| [tests/](tests/) | Tests of the harness, checkers and analysis (not the hidden acceptance tests) |

## Running it

```
uv sync
uv run pytest                                      # harness, checkers, analysis, model
uv run python -m analysis.analysis --ratings ratings/full/A-ratings.json --model model/out --out analysis/out
uv run python -m model.simulate results/B-*-r[1-6].jsonl --out model/out   # n = 6; B-*.jsonl for n = 12
```

Real runs need Docker, the images in `harness/images/` and an Anthropic API key in `harness/.env`. They are started with `uv run python -m harness.orchestrate matrices/<matrix>.yaml --spend-limit <USD>`; `--mock` runs the same pipeline against a scripted model at no cost. All runs together, pilots included, cost $27.99. The raw run logs and transcripts (`results/`) are not committed because of their size, so the analysis commands above need them in `results/`.
