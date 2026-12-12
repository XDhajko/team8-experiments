# WP5 complete

- Added 122 HTTP tests across the 28 CR files, two infrastructure checks, and 29 sequential reference patches, including separate A10 patches for the two A tracks.
- `uv run python hidden/validate_track.py --all` passed for both A tracks, B calibration, and all three D-only repayments. The validator requires an acceptance failure before each feature patch and cumulative success after it. Repayment checks require HTTP behavior to pass on both snapshots and the WP7 debt status to change from present to resolved.
- A07v verifies payment recovery through the public entry point and order availability while the payment process is down. A08v compares PostgreSQL records with paid orders and rejects ID-only fixtures with wrong references, amounts, or currencies.
- The two human neutrality reviews remain open. Every test file is listed in [the review sheet](../hidden/REVIEW.md).
