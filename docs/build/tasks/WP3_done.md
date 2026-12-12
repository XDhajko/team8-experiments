# WP3 complete

The Experiment A skeleton implements all 14 release-0 endpoints in one flat
FastAPI package with SQLite and the seven manifest tables. It includes the
runtime scripts, demo fixture, contract and brief copies, and locked packages.
The skeleton has 662 lines of Python including tests and scripts.

`uv run pytest` passed all 34 HTTP cases. They cover every endpoint and
documented error code, including stock rollback, a recorded card decline,
a successful retry, and the CSV bytes. Migration and seeding ran successfully.
The full suite also passed against the server launched by `scripts/start.sh`
using `BASE_URL`. The forbidden-term scan found no matches.

`tasks/WP3_questions.md` was already absent.
