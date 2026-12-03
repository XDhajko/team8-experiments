# team8-experiments

Harness, codebases, change requests, checkers, Monte Carlo model and analysis for
Team 8's two pre-registered experiments. The specification is `docs/PROTOCOL.md`;
the build plan is `docs/BUILD_PLAN.md`. When they disagree, the protocol wins.

- `contracts/`: frozen interfaces every work package codes against (WP0).
- `codebases/`: what the agent under test may see. `hidden/`: what it must never see.
- `results/` is not committed; raw logs are published as a release archive.
