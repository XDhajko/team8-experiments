# WP10 done

Implemented the stage-1 JSONL parameter loader, five-release Monte Carlo model,
five policies, 26 profiles, registered sensitivity switches, and CSV reports for
Figures B1/B2 and Tables B1/B2/B3.

`uv run pytest model/tests` passed all nine tests. The accounting test checks
the exact release totals for every policy and checks retry, capacity, incidents,
and the principal extension. The recovery test fits synthetic logs with 200
runs per stage-1 group and compares all five policies at every release against
independently calculated expectations for Q-feature and Q-maint. A full-size
CLI smoke run on synthetic logs produced all five CSVs.

Measured CSVs and the study's validation verdict await stage-1 and validation
logs. The model README records the implementation choices for the sensitivity
analyses and how simulated retries enter the validation comparison.
