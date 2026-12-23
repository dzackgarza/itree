# Quickstart: reduced work-package and harness tests

## Focused non-live checks

From repository root after `just test-prepare`:

```sh
just test-file tests/test_work.py test_work_package_recorded_cases
just test-file tests/test_harness.py test_harness_work_transport_boundaries
just test-file tests/test_harness.py test_harness_install_boundaries
just test-file tests/test_harness.py test_harness_process_evidence_boundaries
```

Recorded work-package scenarios and recorded/local harness scenarios run without
creating a GitHub repository and without GitHub credentials. Scenario names and
failure-class identifiers report exact mismatches; table rows count toward the ≤12
scenario bound.

## Required maintained live contract suite

The small live GitHub contract suite (`test_work_package_live_contracts`) is part
of the maintained acceptance boundary (CI/milestone) and fails explicitly if `gh`
authentication or the marked long-lived fixture is unavailable; it must not skip or
pass silently. It verifies exact fixture identity, #84 marker and fixed base
(including 101 ordered comments), reuses the fixture without deleting it, creates
and cleans only uniquely marked owned proof objects through existing client
operations, proves real pagination/relationship/publication/read-only behavior, and
performs the live uncertain-write readback scenario.

```sh
just test-file tests/test_work.py test_work_package_live_contracts
```

## Native harness acceptance

The packaged-CLI journey variants have a focused deterministic function runnable
without external models:

```sh
just test-file tests/test_harness_acceptance.py test_packaged_cli_work_package_journey_variants
```

The existing external native-model acceptance remains explicit opt-in:

```sh
ITREE_HARNESS_LIVE_ACCEPTANCE=1 just test-file tests/test_harness_acceptance.py test_real_native_harness_acceptance
```

Missing external provider/native harness prerequisites are explicit opt-in
environment outcomes, not passing acceptance.

## Preserved real contracts

```sh
just test-file tests/test_cross_repo_move.py
just test-file tests/test_maintenance_repos.py test_filter_uses_exact_marker_and_qualified_anchors
```

`test_cross_repo_move.py` stays unchanged; #84 marker/filter/anchors and production
mutation tests remain. Verify #86 engine/controller absence and record final
function/case/scenario and fixture-machinery line counts.
