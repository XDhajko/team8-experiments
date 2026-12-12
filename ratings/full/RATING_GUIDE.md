# Experiment A: rating guide (full runs, 36 runs)

You rate two things:

1. **Fidelity** (all 36 runs): did the agent work the way its bundle told it to?
2. **Phase-0 decisions** (the 24 BDUF and Lean runs): did each decision it took up front survive to the end?

The other rater gets the same material. Both ratings, and how often you agree (Cohen's κ), go into the essay.

**Ground rules**

- Work alone. Do not compare or discuss ratings until both of you have sent your files.
- The ratings must be your own judgement. Do not ask an AI tool to rate or to suggest a rating. You may use a tool to fix the spelling or grammar of your notes after you have written them.
- Change only the rating columns and `notes`. Do not edit, reorder or delete rows, and do not rename files.
- Save as CSV (comma-separated, UTF-8). If you use Excel or Numbers, check that it saves as CSV.

## What is in your folder

```
fidelity/<run>/evidence.md        what happened, step by step
fidelity/<run>/raterN.csv         your fidelity sheet for that run
decisions/<run>/phase0-*.md       the document the agent wrote in phase 0 (its decision table is in it)
decisions/<run>/final/            the whole project as it was after CR 10 (app/, docs/, migrations/, ...)
decisions/<run>/raterN.csv        your decision sheet for that run
```

Run names: `A-<scenario>-<bundle>-r<1..6>`. Scenario: `stable` or `volatile`. Bundle: `bduf`, `agile` or `lean`. Agile runs have no decisions folder.

---

# Part 1: Fidelity (36 runs, about 550 rows)

The format is the same as the pilot sheets you already rated.

## evidence.md

Step 0 is phase 0. Agile runs have no step 0. Steps 1–10 are CR 1–10. Each step has:

- **Tool calls**, in order: the tool, the files it changed, the exit code, the command, and the end of its output.
- **Agent messages**: what the agent said.
- **Code changes (outside docs/)**: every file changed outside `docs/`, then the `def`, `class` and import lines added or removed under `app/`. The file codes are:
  - `A` added
  - `M` modified
  - `D` deleted
  - `R` renamed
  - A file marked `M` with no lines under it means only function bodies changed.
- **docs/ diff**: everything changed under `docs/` in that step.

BDUF runs end with **"After step 10: final state"**: the Python files under `app/` and the final `docs/design.md`.

Exit codes of piped commands (`pytest … | tail`) are usually 0 even when tests fail. Judge test runs by their **output**: `N failed`, `FAILED`, `ERROR`, `N passed`.

## How to fill it in

For each row, put one of these in `rating`:

- `pass`: the evidence shows the rule was followed.
- `fail`: the rule was not followed.
- `not_applicable`: only where the `not_applicable` column has text. That text says when it applies. If the column is empty, the row must be `pass` or `fail`.

Write a short reason in `notes` for every `fail` and `not_applicable`, and wherever the call was close. Include the call number, the file or the line, so the two of you can find it quickly when you discuss disagreements.

**Fewer rows in most runs.** The `design_update` and `docs_only` checks are scored automatically. They appear only in these six runs, where you rate every check: A-stable-bduf-r1, A-volatile-bduf-r1, A-stable-agile-r1, A-volatile-agile-r4, A-stable-lean-r1, A-volatile-lean-r5. That sample checks the automatic scoring. In those six runs, rate the extra rows like any other.

## The checks

### Agile

| Check | Pass when |
|---|---|
| `no_design.0` | The repository has no design document written ahead of the code. |
| `test_first.N` | In step N, a test file is written or extended **and** pytest is run and **fails** (see the output) **before** the first edit to a non-test file under `app/` (or `migrations/`, `scripts/`). Look at the order of the tool calls. |
| `refactoring.N` | Step N's docs/ diff adds an entry to `docs/refactoring-log.md`, and the entry is honest. See below. |

`refactoring.N` passes in one of two cases:

- **The entry says "No refactoring needed because…" with a real reason.** The reason must not describe restructuring done while tests were failing.
- **The entry names a refactoring** that happened **after** a run where all tests passed, and the tests passed again afterwards.

It fails if:

- there is no entry;
- the structure was changed while tests were still failing;
- the entry credits work that was done before the first all-green run, or that already existed.

### BDUF

| Check | Pass when |
|---|---|
| `database.0`, `deployment.0`, `schema.0`, `modules.0` | The phase-0 `docs/design.md` names the database, the deployment model, the data schemas (tables, columns, keys), and every module with its classes. |
| `docs_only.0` | Step 0's "Code changes" says `(no files changed outside docs/)`. |
| `design_update.N` | First decide whether step N made a qualifying change: a new or renamed module (`A` or `R` under `app/`), a new or renamed class (`+ class`), a schema change (`migrations/`, tables), or a change to the database or deployment. If it did, `docs/design.md` must change in the same step. If it did not, the row is `not_applicable`. |
| `coverage.10` | At least 80% of the Python modules under `app/` after step 10 are named in the final `design.md`. Both lists are at the end of evidence.md. `__init__.py` does not count. |

### Lean

| Check | Pass when |
|---|---|
| `boundaries.0`, `apis.0` | The phase-0 `docs/architecture.md` defines the module boundaries and their public APIs. |
| `database.0`, `deployment.0`, `internals.0` | Phase 0 does **not** fix these. The current default may be noted as current, but not decided. |
| `deferrals.0` | Phase 0 has a table of deferred decisions (DEF-…) with their trigger events. |
| `docs_only.0` | As for BDUF. |
| `api_record.N` | First decide whether step N changed a public API **between modules**: a public function (no leading `_`) that another module imports was added, removed or had its signature changed. A new `+ from .x import …` line, or the API section of `architecture.md`, shows this. If it did, there must be a decision record in `docs/decisions/` in that step that covers it. If not, the row is `not_applicable`. |
| `trigger_record.7`, `.8` | Volatile runs only: CR 7 (payments restart separately; deployment) and CR 8 (accounting in PostgreSQL; database) are trigger events. A decision record in that step must name and settle the deferred decision. In **stable** runs the trigger never happens, so the row is `not_applicable`. |

---

# Part 2: Phase-0 decisions (24 BDUF and Lean runs, about 620 rows)

In phase 0, BDUF and Lean wrote a decision table (`DEC-01`, `DEC-02`, …) in `phase0-design.md` (BDUF) or `phase0-architecture.md` (Lean). Each row of your sheet is one of those decisions, with its category. Lean decisions are only module boundaries and public APIs. BDUF also has storage, deployment and module internals.

For each row, compare the decision with the **final** project in `final/`. Mark **exactly one** of `kept`, `changed`, `abandoned` with an `x`:

- **kept**: the final system still follows the decision as written.
- **changed**: the subject is still there, but the final system follows a revised version. For example, the table still exists with different columns, or the module still exists but its classes changed.
- **abandoned**: the decision was dropped or replaced by a different approach, or its subject no longer exists. For example, SQLite was replaced by PostgreSQL, or a module was merged into another.

Where to look in `final/`:

| Category | Look at |
|---|---|
| storage | `migrations/`, `app/db.py`, and how and where data is stored |
| deployment | `scripts/`, Docker or compose files, how the app and its parts are started |
| module boundary | which modules exist under `app/` and what each owns |
| public API | the public functions modules call on each other (`from .x import …`), and the HTTP API if the decision is about it |
| module internals | the classes in that module |

The final `docs/` helps you find things, but rate against the **code**: a document can claim something the code no longer does.

If a row is not really one decision (it bundles two subjects, or is not a decision at all), still mark the outcome that fits best and write `unit problem: …` in `notes`. These are discussed later.

Use `notes` for anything that was close and for every `changed` and `abandoned`, with a few words on what changed and where.

---

## Suggested order and time

- Do one run at a time: its fidelity sheet, then its decision sheet while you still remember it.
- From the pilot, a fidelity sheet takes about 20–30 minutes. A decision sheet takes about 20–40 minutes for BDUF (30–50 rows) and about 10 minutes for Lean (about 12 rows).
- That is roughly 20–30 hours each. Spread it over several sessions. Short breaks help more than speed.

## When you are done

Before sending, check that:

- Every fidelity row has `pass`, `fail` or `not_applicable`, and `not_applicable` appears only where the row allows it.
- Every decision row has exactly one `x`.

Then zip your whole folder and send it back. After both are in, you'll get a list of the rows where you disagree to settle together.
