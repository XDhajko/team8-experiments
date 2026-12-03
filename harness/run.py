"""Execute one run-matrix row (WP11): baseline line, phase 0, the per-CR loop, logs, transcripts and checkpoints.

Per step (protocol "Per-CR loop"): fresh session -> agent works until done or a cap -> commit -> evaluate the
current CR and all earlier CRs -> if the current CR fails or an earlier passing CR regressed and no cap was hit,
the same session gets the failing test names (at most 2 rounds) -> one log line. The log line is the checkpoint:
a restarted run resumes at the first step without one. Infrastructure errors restart the step once from its
snapshot; a second one stops the run (RunBlocked) with its tokens kept, so it can be retried after a fix.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import re
import shutil
import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path

import jsonschema
import yaml

from checkers import cross_domain, run_all
from harness import evaluate as evaluation
from harness.agent_loop import BillingError, Caps, InfraError, Session
from harness.ledger import SessionLedger, SpendPaused, spend_add, spend_total
from harness.mock_client import MockClient, phase0_script, reference_script
from harness.sandbox import Sandbox
from harness.tools import SKIP_DIRS, Tools

REPO = Path(__file__).resolve().parents[1]
PROMPTS, CRS, HIDDEN = REPO / "prompts", REPO / "crs", REPO / "hidden"
LOG_SCHEMA = json.loads((REPO / "contracts/log_schema.json").read_text())
MANIFEST = json.loads((REPO / "contracts/codebase_manifest.json").read_text())
FEEDBACK_ROUNDS = 2
INFRA_ERRORS = (InfraError, RuntimeError, subprocess.SubprocessError, OSError)
PHASE0_DOCUMENT = {"phase0_bduf": "docs/design.md", "phase0_lean": "docs/architecture.md"}


class RunBlocked(Exception):
    """Second infrastructure error on the same step: fix the environment, then resume (protocol: within 12 h)."""


@dataclass
class RunConfig:
    root: Path                      # project root the paths are relative to: REPO, or REPO/mock for --mock
    spend_limit: float = 90.0
    mock: bool = False
    client: object = None           # anthropic.Anthropic for real runs
    caps: Caps = field(default_factory=Caps)
    sandbox_factory: object = Sandbox.create   # (run_id, codebase, workdir) -> fresh sandbox
    sandbox_attach: object = Sandbox            # (workdir, name, image_digest) -> sandbox on an existing workdir
    evaluate: object = evaluation.evaluate

    @property
    def spend_file(self) -> Path:
        return self.root / "results/state/spend.jsonl"


def _now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def _git(workdir: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(workdir), *args], capture_output=True, text=True, check=True).stdout


def load_cr(cr_id: str) -> dict:
    return yaml.safe_load((CRS / ("a" if cr_id.startswith("A") else "b") / f"{cr_id}.yaml").read_text())


def reference_patch(cr: dict, scenario: str) -> Path:
    base = REPO / cr["reference"]
    return base if base.is_file() else base.with_name(f"{base.stem}.{scenario}.patch")


def system_prompt(row: dict) -> str:
    text = (PROMPTS / "base.md").read_text().strip()
    if row["condition"]:
        text += "\n\n" + (PROMPTS / f"condition_{row['condition']}.md").read_text().strip()
    return text


def cr_message(cr: dict) -> str:
    # no CR id and no title: ids reveal the scenario (A05v), titles name the debt item ("Repay D1") (D-007)
    parts = [cr["text"].strip()]
    if cr.get("interface"):
        parts.append("## Interface\n\n" + cr["interface"].strip())
    if cr.get("contract"):
        parts.append("## Contract\n\n" + cr["contract"].strip())
    return "\n\n".join(parts)


def feedback_message(failing: list[str], timed_out: bool) -> str:
    if timed_out:
        return "The acceptance tests did not finish within 10 minutes."
    if not failing:
        return "The acceptance tests could not run: the system did not start or did not answer on /health."
    # test function names only: the file name (test_A05v.py) would reveal the CR id and scenario (D-007)
    names = dict.fromkeys(n.rsplit("::", 1)[-1] for n in failing)
    return "These acceptance tests fail:\n" + "\n".join(f"- {n}" for n in names)


# ---- snapshot measurements -------------------------------------------------------------------------------

def _changed_lines(workdir: Path, before: str, after: str) -> dict[str, set[int]]:
    out, path = {}, None
    for line in _git(workdir, "diff", "-U0", "--no-color", before, after, "--", "*.py").splitlines():
        if line.startswith("+++ "):
            path = None if line[4:] == "/dev/null" else line[6:]
        elif line.startswith("@@") and path:
            m = re.match(r"@@ -\S+ \+(\d+)(?:,(\d+))? @@", line)
            start, count = int(m[1]), int(m[2] if m[2] is not None else 1)
            out.setdefault(path, set()).update(range(start, start + count) if count else {start})
    return out


def diff_block(workdir: Path, before: str, after: str, experiment: str) -> dict:
    added = deleted = docs_added = docs_deleted = files = 0
    paths = []
    for line in _git(workdir, "diff", "--numstat", before, after).splitlines():
        a, d, path = line.split("\t", 2)
        a, d = (0, 0) if a == "-" else (int(a), int(d))
        files += 1
        paths.append(path)
        added, deleted = added + a, deleted + d
        if path.startswith("docs/"):
            docs_added, docs_deleted = docs_added + a, docs_deleted + d
    changed = _changed_lines(workdir, before, after)
    domains = set()
    for path, scan in cross_domain.scan(workdir).items():
        lines = changed.get(path.as_posix(), set())
        for fn, statements in scan.by_function.items():
            if any(fn.lineno <= n <= fn.end_lineno for n in lines):
                domains |= {d for s in statements for d in s.domains}
    if experiment == "B":
        packages = {k: v["package"] for k, v in MANIFEST["b_packages"].items() if isinstance(v, dict)}
        domains |= {k for k, pkg in packages.items() if any(p.startswith(pkg + "/") for p in paths)}
    app = workdir / "app"
    modules = sum(1 for p in app.rglob("*.py") if not SKIP_DIRS & set(p.relative_to(app).parts)) if app.is_dir() else 0
    return {"files_changed": files, "modules_changed": len(domains), "module_count": modules,
            "lines_added": added, "lines_deleted": deleted,
            "docs_lines_added": docs_added, "docs_lines_deleted": docs_deleted}


def b_block(workdir: Path, security_failed: bool | None) -> dict:
    block = run_all.b_block(workdir)
    if security_failed is None:  # not probed (baseline, phase 0, system never started): D2 status from the lock (D-009)
        block.update(security_check_failed=block["debt_status"]["D2"] == "present", security_check_source="fallback")
    else:
        block.update(security_check_failed=security_failed, security_check_source="probe")
    return block


# ---- the run ---------------------------------------------------------------------------------------------

class Run:
    def __init__(self, row: dict, cfg: RunConfig):
        self.row, self.cfg = row, cfg
        self.exp = row["experiment"]
        rid, results = row["run_id"], cfg.root / "results"
        self.log_path = results / f"{rid}.jsonl"           # contracts/log_schema.json, one line per session
        # the agent container can see its mount source path (/proc/self/mountinfo): keep it opaque
        self.workdir = results / "workspaces" / hashlib.sha256(rid.encode()).hexdigest()[:16]
        self.dir = results / "state" / rid                 # COMPLETE marker, pending attempts
        self.pause_file = results / "state" / "PAUSED"     # billing error anywhere: every run stops (D-008)
        self.transcripts = results / "transcripts" / rid
        self.harness_version = _git(REPO, "rev-parse", "HEAD").strip()
        self.system = system_prompt(row)
        self.sandbox = None

    # checkpoint state
    def _lines(self) -> list[dict]:
        if not self.log_path.exists():
            return []
        return [json.loads(l) for l in self.log_path.read_text().splitlines() if l.strip()]

    def _write_line(self, line: dict) -> None:
        jsonschema.validate(line, LOG_SCHEMA)
        with self.log_path.open("a") as f:
            f.write(json.dumps(line) + "\n")
            f.flush()
            os.fsync(f.fileno())

    def _identity(self, step_index, cr_id, kind, before, after) -> dict:
        r = self.row
        return {"run_id": r["run_id"], "experiment": r["experiment"], "group": r["group"], "scenario": r["scenario"],
                "rep": r["rep"], "step_index": step_index, "cr_id": cr_id, "step_kind": kind,
                "image_digest": self.sandbox.image_digest, "commit_before": before, "commit_after": after,
                "harness_version": self.harness_version}

    def execute(self) -> str:
        """Run every remaining step. Returns 'complete'; raises SpendPaused or RunBlocked."""
        lines = self._lines()
        try:
            if not lines:
                self._start()
            else:
                self._resume(lines)
            done_kinds = {(l["identity"]["step_kind"], l["identity"]["step_index"]) for l in self._lines()}
            if self.row["phase0"] and ("phase0", 0) not in done_kinds:
                self._step(0, None)
            for i, cr_id in enumerate(self.row["steps"], start=1):
                if not any(idx == i for _, idx in done_kinds):
                    self._step(i, cr_id)
            (self.dir / "COMPLETE").write_text(_now() + "\n")
            return "complete"
        finally:
            if self.sandbox:
                self.sandbox.destroy()

    def _start(self) -> None:
        if self.workdir.exists():  # crashed before the baseline line: nothing measured yet, start clean
            shutil.rmtree(self.workdir)
        for d in (self.dir, self.transcripts):
            d.mkdir(parents=True, exist_ok=True)
        if self.log_path.exists():  # an empty leftover from a crash during setup
            self.log_path.unlink()
        started = time.monotonic()
        self.sandbox = self.cfg.sandbox_factory(self.row["run_id"], self.row["codebase"], self.workdir)
        sha = _git(self.workdir, "rev-parse", "HEAD").strip()
        ts = _now()
        self._write_line({
            "identity": self._identity(0, None, "baseline", sha, sha),
            "request_settings": None, "usage": None, "outcome": None, "diff": None,
            "structure": run_all.structure(self.workdir, self.exp),
            "b": b_block(self.workdir, None) if self.exp == "B" else None,
            "timing": {"started_at": ts, "ended_at": _now(), "wall_seconds": round(time.monotonic() - started, 3)},
            "transcript_path": None,
        })

    def _resume(self, lines: list[dict]) -> None:
        base = lines[0]["identity"]
        self.sandbox = self.cfg.sandbox_attach(
            self.workdir, f"team8-agent-{os.urandom(6).hex()}", base["image_digest"])
        self.sandbox.reset_to(lines[-1]["identity"]["commit_after"])

    def _previously_passed(self) -> set[str]:
        for line in reversed(self._lines()):
            if line["transcript_path"] and line["identity"]["step_kind"] in ("feature", "repayment"):
                return set(json.loads((self.cfg.root / line["transcript_path"]).read_text())["passed_crs"])
        return set()

    def _client(self, cr: dict | None):
        if not self.cfg.mock:
            return self.cfg.client
        if cr is None:
            return MockClient(phase0_script(PHASE0_DOCUMENT[self.row["phase0"]]))
        return MockClient(reference_script(self.workdir, reference_patch(cr, self.row["scenario"])))

    def _step(self, index: int, cr_id: str | None) -> None:
        if self.pause_file.exists():
            raise SpendPaused(f"paused: {self.pause_file.read_text().strip()}")
        if spend_total(self.cfg.spend_file) >= self.cfg.spend_limit:
            raise SpendPaused(f"global spend reached ${self.cfg.spend_limit:.2f}")
        kind = "phase0" if cr_id is None else ("repayment" if cr_id.startswith("R-") else "feature")
        step_key = f"{index:02d}-{cr_id or 'phase0'}"
        cr = load_cr(cr_id) if cr_id else None
        user_text = (PROMPTS / f"{self.row['phase0']}.md").read_text().strip() if cr is None else cr_message(cr)
        earlier = list(self.row["steps"][: index - 1]) if cr_id else []
        prev_passed = self._previously_passed()
        before = _git(self.workdir, "rev-parse", "HEAD").strip()
        pending_path = self.dir / "pending" / f"{step_key}.json"
        # earlier attempts of this step: (kind, ledger); kind "infra" counts as a restart, "paused" does not
        pending = json.loads(pending_path.read_text()) if pending_path.exists() else []
        failed = [(p["kind"], SessionLedger(**p["ledger"])) for p in pending]
        failed_transcripts = []

        def keep_pending():
            pending_path.parent.mkdir(exist_ok=True)
            pending_path.write_text(json.dumps([{"kind": k, "ledger": vars(l)} for k, l in failed]))
        ts, started = _now(), time.monotonic()
        # D-015: services the CRs so far require (this one included) are the agent's from here to the end of the run
        self.sandbox.use_services({s for c in self.row["steps"][:index] for s in load_cr(c).get("requires_services") or []})

        while True:
            session = Session(client=self._client(cr), tools=Tools(self.sandbox), system=self.system, caps=self.cfg.caps)
            try:
                stop, rounds, ev = self._attempt(session, user_text, index, cr_id, earlier, prev_passed)
                break
            except BillingError as e:
                # credit or spend cap: not an infrastructure error, not a failed CR; the step reruns after a top-up
                spend_add(self.cfg.spend_file, self.row["run_id"], step_key, session.ledger.usd)
                failed.append(("paused", session.ledger))
                keep_pending()
                self.pause_file.write_text(f"{_now()} {self.row['run_id']} {e}\n")
                raise SpendPaused(f"billing error: {e}") from e
            except INFRA_ERRORS as e:
                spend_add(self.cfg.spend_file, self.row["run_id"], step_key, session.ledger.usd)
                failed.append(("infra", session.ledger))
                failed_transcripts.append({"error": f"{type(e).__name__}: {e}", **session.transcript()})
                if sum(k == "infra" for k, _ in failed) >= 2:
                    keep_pending()
                    self.sandbox.destroy()
                    raise RunBlocked(f"{self.row['run_id']} step {step_key}: second infrastructure error: {e}") from e
                self.sandbox.reset_to(before)  # fixed restoration: rebuild container from the snapshot

        spend_add(self.cfg.spend_file, self.row["run_id"], step_key, session.ledger.usd)
        for k, f in failed:
            session.ledger.absorb_failed(f, infra=k == "infra")
        after = self.sandbox.commit(f"step {index}")  # agent-visible via git log: nothing but the step number

        passed = {c for c, r in ev.per_cr.items() if r.passed} if ev else set()
        transcript_rel = f"results/transcripts/{self.row['run_id']}/{index}.json"
        (self.cfg.root / transcript_rel).write_text(json.dumps({
            "system": self.system, "user": user_text, "failed_attempts": failed_transcripts,
            "passed_crs": sorted(passed), **session.transcript()}, default=str))

        outcome = {"stop_reason": stop, "feedback_rounds": rounds, "cr_passed": None, "failing_tests": [],
                   "earlier_passing": 0, "earlier_total": 0, "delivered_so_far": 0,
                   "regressions": 0, "infra_restarts": sum(k == "infra" for k, _ in failed), "eval_seconds": 0.0,
                   "eval_timed_out": False,
                   "phase0_code_change": None if cr_id else any(
                       not p.startswith("docs/") for p in _git(self.workdir, "diff", "--name-only", before, after).split())}
        if ev:
            outcome.update({
                "cr_passed": cr_id in passed,
                "failing_tests": [t for r in ev.per_cr.values() for t in r.failing_tests],
                "earlier_passing": len(passed & set(earlier)), "earlier_total": len(earlier),
                "delivered_so_far": len(passed), "regressions": len((prev_passed & set(earlier)) - passed),
                "eval_seconds": round(ev.seconds, 3), "eval_timed_out": ev.timed_out})
        self._write_line({
            "identity": self._identity(index, cr_id, kind, before, after),
            "request_settings": session.request_settings(),
            "usage": {**session.ledger.as_log(session.tool_calls + sum(len(t["tool_events"]) for t in failed_transcripts)),
                      "clearings_count": session.clearings, "tokens_cleared": session.tokens_cleared},
            "outcome": outcome,
            "diff": diff_block(self.workdir, before, after, self.exp),
            "structure": run_all.structure(self.workdir, self.exp),
            "b": b_block(self.workdir, ev.security_check_failed if ev else None) if self.exp == "B" else None,
            "timing": {"started_at": ts, "ended_at": _now(), "wall_seconds": round(time.monotonic() - started, 3)},
            "transcript_path": transcript_rel,
        })
        if pending_path.exists():
            pending_path.unlink()

    def _attempt(self, session: Session, user_text: str, index: int, cr_id: str | None, earlier: list[str],
                 prev_passed: set):
        stop = session.run(user_text)
        if cr_id is None:  # phase 0 changes no code: nothing to evaluate
            return stop, 0, None
        rounds = 0
        while True:
            sha = self.sandbox.commit(f"step {index}")
            crs = [cr_id, *earlier]
            services = {s for c in crs for s in load_cr(c).get("requires_services") or []}
            ev = self.cfg.evaluate(self.workdir, sha, crs, self.exp, services, security_check=self.exp == "B")
            bad = [c for c in crs if not ev.per_cr[c].passed and (c == cr_id or c in prev_passed)]
            if not bad or stop != "done":
                return stop, rounds, ev
            if rounds == FEEDBACK_ROUNDS:
                return "feedback_exhausted", rounds, ev
            rounds += 1
            failing = [t for c in bad for t in ev.per_cr[c].failing_tests]
            stop = session.run(feedback_message(failing, ev.timed_out))
