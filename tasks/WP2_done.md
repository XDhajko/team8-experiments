# WP2 done

- Built the offline agent sandbox, host-side Git snapshots and restart, and disposable Docker evaluation. Evaluation runs ordered acceptance and infrastructure checks, returns original pytest node IDs, and resets SQLite and PostgreSQL state.
- Added the pinned shared images and variant build script. The evaluation selects the offline paylib version from the snapshot's lock file. For toy tests, prepare images with `harness/images/build.sh --shared-only`. The test command uses local images and isolated containers.
- `uv run pytest tests/harness -k "sandbox or evaluate"` passes all six tests. They cover fail-before/pass-after, repeatability, acceptance and infrastructure test order, the read-only hidden mount, filesystem and network isolation, Git restart, state reset, and the five-second evaluation timeout. The WP3 Experiment A skeleton also passed a Docker health smoke test.
- The full production image build still needs the WP4 variant lock files and both paylib wheels. The Experiment A variant image was built and verified separately.
