# Fidelity rating: Experiment A pilot (6 runs)

**What this decides.** Pilot gate 3: Experiment A starts in full only if both pilot runs of every bundle
(BDUF, Agile, Lean) are faithful, meaning they pass at least 80% of their applicable checks.
"Faithful" = the agent actually worked the way its bundle's prompt told it to.

**Work alone.** Do not compare notes with the other rater until both of you have sent your sheets.
Agreement between the two of you (Cohen's κ) is reported in the essay, so independence matters.

## What you have

One folder per run (`pilot-A-volatile-<bundle>-r<1|2>`), each with:

- `rater1.csv` or `rater2.csv`: your sheet. One row per check.
- `evidence.md`: everything you need, step by step (step 0 = phase 0, steps 1–10 = CR 1–10):
  every tool call in order (which tool, which files it changed, exit code, the command, the end of
  its output), the agent's own messages, and the diff of everything it changed under `docs/`.
  Open it in VS Code (Markdown preview) or any Markdown viewer.

Exit codes of piped commands (`pytest … | tail`) belong to the pipe and are usually 0 even when tests
fail. Judge test runs by their **output** ("1 failed", "FAILED", "ERROR").

## How to fill in your CSV

For every row, put one of these in `rating`:

- `pass`: the evidence shows the rule was followed.
- `fail`: it was not followed. Add a one-line reason in `notes`.
- `not_applicable`: the rule could not apply in that step (e.g. a "design update" rule in a CR that
  changed nothing the rule covers). Add a one-line reason in `notes`.

Leave the other columns as they are. Save as CSV.

## The rules per bundle (from the protocol)

**BDUF.** Phase 0 names the database, the deployment model, every module with its classes, and the data
schemas, and changes only files under `docs/`. Every CR that adds or renames a module or class, or changes
the schema, the database or the deployment, changes the design document (`docs/design.md`) in the same CR.
At CR 10, at least 80% of code modules appear in the design.

**Lean.** Phase 0 defines module boundaries and public APIs, and does **not** fix database, deployment or
module internals; it lists deferred decisions with their trigger events; it changes only files under
`docs/`. When a declared trigger event occurs (CR 7: payments restart separately; CR 8: accounting in
PostgreSQL), a decision record in `docs/decisions/` names it. Every change to a public API between modules
has a decision record.

**Agile.** No design document in phase 0 (there is no phase-0 session for Agile; the check concerns
the repository). In each CR, a test file is written **and run, failing**, before the first edit to source
code. Each CR logs in `docs/refactoring-log.md` either a refactoring that keeps behaviour (tests green
before and after) or "no refactoring needed" with a reason.

## Time

About 20–30 minutes per run, 2–3 hours in all. Send your six CSVs back as soon as you can:
Experiment A cannot start before both raters are done.
