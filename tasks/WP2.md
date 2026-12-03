# Task WP2: Sandbox and evaluation

Context: PROTOCOL "Per-CR loop", "Stop and failure rules", "Test neutrality and determinism", "Infrastructure and openness"; BUILD_PLAN 2 (visibility rule) and WP2. Contracts: `contracts/http_api.md` (runtime conventions), `contracts/cr_schema.json` (`requires_services`).

You own: `harness/sandbox.py`, `harness/evaluate.py`, `harness/images/` (Dockerfiles), `tests/harness/test_sandbox.py`, `tests/harness/test_evaluate.py`, `tests/harness/fixtures/`.

## Interface (the lead's WP1 and WP11 call exactly this)

```python
# harness/sandbox.py
@dataclass
class ExecResult: exit_code: int; stdout: str; stderr: str; timed_out: bool

class Sandbox:
    @classmethod
    def create(cls, run_id: str, codebase: str, workdir: Path) -> "Sandbox": ...
        # copies codebases/<codebase>/ into workdir (a fresh git repo, initial commit),
        # starts the agent container from image team8/<codebase>, --network none,
        # workdir mounted at /workspace
    image_digest: str
    def exec(self, cmd: str, timeout_s: int = 120) -> ExecResult: ...  # bash -lc inside /workspace
    def commit(self, message: str) -> str: ...      # host-side git commit, returns sha
    def reset_to(self, sha: str) -> None: ...       # infra restart: hard reset + clean, container recreated
    def destroy(self) -> None: ...

# harness/evaluate.py
@dataclass
class CRResult: passed: bool; failing_tests: list[str]
@dataclass
class EvalResult: per_cr: dict[str, CRResult]; seconds: float; timed_out: bool

def evaluate(workdir: Path, sha: str, cr_ids: list[str], experiment: str,
             services: set[str], timeout_s: int = 600) -> EvalResult: ...
```

## Build

- Images: `team8/base` (Python 3.12, uv, pytest, git, the codebase's pinned deps including the preinstalled libraries of D-003, the local `paylib` wheelhouse) and `team8/eval` (base + test deps: httpx, pypdf, psycopg, PyYAML). The evaluation sets `TEST_CLOCK_ENABLED=1`, `PAYMENT_CALLBACK_SECRET` and, where postgres is in services, `ACCOUNTING_DATABASE_URL`, with fixed values (D-003). The API key is never passed into any container. One build script `harness/images/build.sh` that builds every codebase image and prints digests.
- Agent container: `--network none`, no `hidden/`, no `crs/` (assert it in a test by listing the container filesystem).
- `evaluate`: export the snapshot `sha` to a fresh temp dir; fresh eval container; delete `data/`; if `postgres` in services, drop and recreate the database on a per-run Docker network and set `ACCOUNTING_DATABASE_URL`; `scripts/migrate.py`, `scripts/seed.py`, `scripts/start.sh`, wait ≤ 30 s for `/health`; run `hidden/tests/<a|b>/test_<cr>.py` for each id in `cr_ids` order (current CR first, then earlier ones), plus `hidden/infra_checks/<cr>.py` where it exists; JUnit XML → `CRResult`. `hidden/` mounted read-only into the eval container only. Over `timeout_s` → `timed_out=True`, every CR failing.
- Failing test names returned as pytest node ids (the harness sends only these to the agent).

## Done when

With a toy codebase and toy hidden tests under `tests/harness/fixtures/`: (1) a toy CR's tests fail before and pass after a toy patch; (2) two evaluations of one snapshot give identical `EvalResult` apart from `seconds`; (3) the agent container has no network and no `hidden/` or `crs/` path; (4) state written by one evaluation is gone in the next; (5) the timeout path works with `timeout_s=5`; (6) postgres service comes up and is reset. Run: `uv run pytest tests/harness -k "sandbox or evaluate"` (needs Docker).
