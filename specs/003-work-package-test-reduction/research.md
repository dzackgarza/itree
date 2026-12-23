# Research decisions and baseline failure-class map for test reduction

## Baseline measurements at `aa08ea5a19c1f3ed403878f35b7e1f4553b4c2fd`

| Item | Count/lines |
| --- | ---: |
| `tests/test_work.py` | 1,406 lines, 33 test functions, 41 collected cases |
| `tests/test_harness.py` | 1,516 lines, 20 test functions, 24 collected cases |
| **Target surface** | **53 functions, 65 collected cases** |
| `tests/test_harness_acceptance.py` | 850 lines, 1 existing opt-in function; currently native-harness/install evidence (external claude/codex/opencode runs, install/remove lifecycle, prepared/chunk/receipt observation parsing), NOT yet a packaged-CLI read/produce/consume/interrupt/recover journey |
| `tests/test_work_package_pacing.py` | 28 lines, 1 function / 3 cases |
| `tests/test_controller_namespace.py` | 107 lines, 3 functions / 3 cases |
| `tests/controller_probe/shared_execution.py` | 18 lines, worker probe 1 function / 2 cases when invoked |
| `tests/conftest.py` fixture controller | 687 lines |
| `tests/fixtures/work-package/setup.py` transaction engine | 2,369 lines |
| `tests/fixtures/work-package/README.md` | 52 lines |
| `tests/test_cross_repo_move.py` | 93 lines, 2 functions / 2 cases (preserve unchanged) |
| `tests/test_maintenance_repos.py` | 176 lines, 4 functions / 4 cases (preserve #84 semantics) |

Target: **≤5 test functions, ≤6 collected cases, and ≤12 named maintained
end-to-end scenarios total** across `test_work.py` + `test_harness.py`. This is
stricter than 10% (5/53 = 9.4%; 6/65 = 9.2%). Fixture self-tests are deleted with
their machinery and not counted. A "scenario" means one maintained end-to-end
input/run family with its assertions; table rows count as scenarios; loops that
enumerate the removed baseline matrices or 1:1 renamed rows are forbidden. Grouped
scenarios must collapse multiple baseline failure classes into shared real-output
assertions.

## #86 shared boundary required by this assignment

The assignment covers #86's removal of `tests/fixtures/work-package/setup.py` and
`tests/conftest.py` transaction machinery (pacing/scheduler, concurrent comment
jobs, phase operation ids, journal, uncertain-write discovery, partial-family
reconstruction, recovery/resume), plus recorded authentic read-only replay through
the existing `GhBoundary` substitute-`gh`/local-HTTP boundary and one long-lived
marked live fixture (`{owner}/itree-work-package-fixture`, fixed base including a
101-comment pagination issue) with owned per-run proof object cleanup through
existing `GithubApi`/`gh` operations. Existing production mutation tests remain.
Delivery must verify the engine is absent and all failure classes remain observable.

## Selected surviving surface and bounded scenario plan

| Surviving function | File | Named maintained scenarios (counts toward ≤12 total) |
| --- | --- | --- |
| `test_work_package_recorded_cases` | `tests/test_work.py` | 1 `W-SUCCESS-PROVENANCE` (one full recorded managed package with rich citations: content, layout/offsets/render order, governing docs, refs/tags/blobs, external exact/media/aliases/empty delimiters, one-hop/no-recursion, dedup provenance, entry-point parity, local decoys); 2 `W-LAYOUT-FAILURES` (invalid layout kinds grouped sweep + parent cycle readable exit 2); 3 `W-READ-FAILURES` (missing issue/comment/governing/malformed JSON/page/shape/base64/citation failures/invariant exit classes with failed vs readable-partial vs no-package assertions); 4 `W-DISPOSITIONS` (unsupported/failed sources, non-commit/missing refs, absent governing doc, truncated external, bare refs, typed reasons) |
| `test_work_package_live_contracts` | `tests/test_work.py` | 5 `L-PAGINATION-RELATIONSHIP` (real 101-comment order/DB IDs + native parent/child + mid-page body/label edit isolation/restore on long-lived marked fixture); 6 `L-PUBLICATION-NOWRITE` (fresh-process new comment with original body stable + changed-live-content new invocation package_sha256/SHA and old-invocation immutable stream-to-receipt behavior + read-only/no-forbidden-write trace across entry points); 7 `L-UNCERTAIN-WRITE` (real planned milestone write interrupted/uncertain client outcome, live readback actual remote state, indeterminate classification, owned `delete_milestone` cleanup) |
| `test_harness_work_transport_boundaries` | `tests/test_harness.py` | 8 `H-TRANSPORT-SUCCESS` (prepare bounded metadata, exact chunk reconstruct/sha/receipt, interleave/ids); 9 `H-TRANSPORT-FAILURE` (read/usage/deadline/manifest-id failures, premature/modified/replayed no-receipt, interruption/recovery, pure selection no unrelated fixture) |
| `test_harness_install_boundaries` | `tests/test_harness.py` | 10 `H-INSTALL-PACKAGE` (rendered wheel/launcher/distribution metadata, linked install/repeat, upstream update/remove lifecycle, packaged extension surface); 11 `H-INSTALL-FAILURE` (modified-owned/midwrite/unsafe-link no/partial effects) |
| `test_harness_process_evidence_boundaries` | `tests/test_harness.py` | 12 `H-PROCESS-EVIDENCE-STATIC` (slow/nested watchdog termination/reap + provider comparison reordered/compacted/spilled + canonical manifest sealing/verify + illegal work/evidence mypy --strict errors) |

Total: 5 functions, 5 collected cases (≤6), 12 named scenarios (≤12). If a
surviving function needs one unavoidable parametrize split, total collected cases
may reach 6 but not exceed it. T001 also updates `tests/test_harness.py`'s
`test_harness_only_gate` selection/fixture-dependency assertions to the new
`test_work.py` function/recorded/live helper names so no removed pytest nodeid or
fixture is selected. The existing opt-in
`test_harness_acceptance.py::test_real_native_harness_acceptance` remains the
external native-model path; T003 adds a focused deterministic packaged-CLI
`test_packaged_cli_work_package_journey_variants` in that file runnable through
the focused recipe without external models. Neither is counted in the five-function
target-file count; they are the extended native acceptance path. Table
rows/scenarios are capped and grouped; no 33+20 baseline function list or per-row
copy is allowed.

## Baseline failure-class map

### `tests/test_work.py` baseline functions → grouped scenario

| Baseline function(s) | Distinct failure classes | Replacement scenario(s) |
| --- | --- | --- |
| `test_public_command_recovers_the_selected_live_contract` | Public `work` selected/roadmap content/sections/comments/ancestors | `W-SUCCESS-PROVENANCE`; live cross-check |
| `test_all_comment_pages_preserve_every_body_and_identifier_in_order` | Real >100 pagination preserves bodies/DB IDs in order; live body edit pollution; malformed page failure | `L-PAGINATION-RELATIONSHIP`; malformed page in `W-READ-FAILURES` |
| `test_managed_and_legacy_layout_indexing_preserves_body_bytes` | Managed/legacy/fenced layout exact bytes | `W-SUCCESS-PROVENANCE` assertions across three layout shapes |
| `test_invalid_layout_returns_readable_content_and_exit_two` (6 kinds) | Duplicate/nested/unknown/partial/reordered/unterminated readable content exit 2 no complete marker | `W-LAYOUT-FAILURES` grouped invalid-kind assertions |
| `test_native_parent_cycle_returns_readable_ancestors_and_exit_two` | Parent cycle readable ancestors/content exit 2 | `W-LAYOUT-FAILURES` recorded cycle; live non-cycle relationship in `L-PAGINATION-RELATIONSHIP` |
| `test_unreadable_selected_issue_exits_three_without_package` | Failed selected issue read exit 3 no package | `W-READ-FAILURES` |
| `test_required_comment_read_failure_exits_three_without_package` | Required comment read failure exit 3 no package | `W-READ-FAILURES` |
| `test_internal_invariant_failures_are_not_reclassified_as_transport_errors` | Invariant error exit 1 AssertionError not transport read failure | `W-READ-FAILURES` |
| `test_all_public_entry_points_emit_the_same_live_package` | Installed/module/direct-cli/direct-main parity + decoy exclusion | `W-SUCCESS-PROVENANCE` entry-point assertions |
| `test_governing_documents_use_the_resolved_default_branch` | Governing docs resolved default-branch role/content | `W-SUCCESS-PROVENANCE` |
| `test_exact_source_content_and_complete_ref_provenance` | Exact pinned/branch/tag/slash/cited issue/comment provenance | `W-SUCCESS-PROVENANCE` |
| `test_external_text_is_exact_and_alias_deduplication_preserves_identity` | External markdown/plain/html exact bytes, alias/query/fragment identity, media type | `W-SUCCESS-PROVENANCE` |
| `test_every_unsupported_or_failed_source_has_a_typed_outcome` | Inaccessible/redirect/invalid-encoding/binary/media/ambiguous/unknown/not_found/directory/pull reasons + bare ref | `W-DISPOSITIONS` |
| `test_citation_resolution_is_limited_to_selected_issue_one_hop` | One-hop citation scope excludes ancestor/other issue; decoys excluded | `W-SUCCESS-PROVENANCE` |
| `test_fresh_process_sees_new_live_comment_with_identical_original_body` | Real publication visible fresh process; original body unchanged | `L-PUBLICATION-NOWRITE` |
| `test_read_only_execution_preserves_local_and_github_state` | Read-only preserves local decoys/checkout and live GitHub state | `W-SUCCESS-PROVENANCE` local; `L-PUBLICATION-NOWRITE` remote |
| `test_annotated_tags_resolve_to_commits_and_retain_all_identities` | Annotated tag dereference/branch-tag identity; ambiguous annotated failure | `W-SUCCESS-PROVENANCE`; ambiguity in `W-DISPOSITIONS` |
| `test_issuecomment_subanchors_do_not_fall_back_to_issue_body` | Comment subanchor exact selection; malformed anchor invalid | `W-SUCCESS-PROVENANCE`; malformed in `W-DISPOSITIONS` |
| `test_encoding_none_large_text_uses_the_actual_git_blob` | >1 MiB encoding-none blob exact content/provenance | `W-SUCCESS-PROVENANCE` |
| `test_blob_directories_and_issue_pull_requests_are_unsupported` | Directory/submodule/pull-through-issues unsupported kinds | `W-DISPOSITIONS` |
| `test_renderer_places_section_index_before_comments` | Render section order | `W-SUCCESS-PROVENANCE` |
| `test_punctuation_and_section_indexes_reference_exact_body_ranges` | Exact line/byte start/end offsets | `W-SUCCESS-PROVENANCE` |
| `test_links_inside_fetched_sources_are_not_recursed` | Fetched nested link not followed | `W-SUCCESS-PROVENANCE` |
| `test_citation_transport_and_parse_failures_have_typed_outcomes` (4) | Citation runtime/shape/content/owner typed failures | `W-READ-FAILURES` / `W-DISPOSITIONS` grouped typed outcomes |
| `test_all_entry_points_have_zero_remote_mutations_and_read_only_graphql` | All entry points read-only GraphQL no mutating methods/no remote or local mutation | `L-PUBLICATION-NOWRITE` over entry points; recorded trace shape in `W-READ-FAILURES` where applicable |
| `test_selected_and_ancestor_content_emits_once_with_all_citation_provenance` | Dedup once emission with requested/canonical/alias/emission provenance | `W-SUCCESS-PROVENANCE` |
| `test_malformed_selected_issue_json_exits_three` | Malformed selected JSON/page shape exit 3 not AssertionError | `W-READ-FAILURES` |
| `test_governing_document_shape_failure_exits_three` | Governing shape failure exit 3 | `W-READ-FAILURES` |
| `test_incomplete_external_body_is_inaccessible` | Incomplete/truncated HTTP body inaccessible | `W-DISPOSITIONS` |
| `test_empty_query_and_fragment_delimiters_remain_distinct` | Trailing `?`/`#` identity preserved | `W-SUCCESS-PROVENANCE` |
| `test_non_commit_tag_targets_are_typed_unsupported` | Lightweight/annotated tree tags unsupported; absent governing doc typed not_found | `W-DISPOSITIONS` |
| `test_malformed_governing_base64_exits_three` | Malformed base64 governing content exit 3 | `W-READ-FAILURES` |
| `test_missing_full_sha_commit_is_not_found_and_noncommit_is_unsupported` | Missing full-SHA commit not_found; non-commit tags unsupported | `W-DISPOSITIONS` |
| Uncertain/interrupted production writes requiring actual remote evidence | Existing production uncertainty class | `L-UNCERTAIN-WRITE` live readback scenario; existing `test_gh_transport.py`/`test_milestone*.py` remain |

### `tests/test_harness.py` baseline functions → grouped scenario

| Baseline function(s) | Distinct failure classes | Replacement scenario |
| --- | --- | --- |
| `test_rendered_wheel_uses_its_console_launcher_without_source_imports` | Clean wheel console launcher/distribution metadata/no source imports/extension path/module-only rejection | `H-INSTALL-PACKAGE` |
| `test_explicit_ids_interleave_and_changed_live_content_is_fresh` | Invocation id isolation/interleave; live change fresh package sha/invocation while old invocation streams immutable original bytes; unknown/missing id/premature finish; cleanup | `H-TRANSPORT-SUCCESS`/`H-TRANSPORT-FAILURE`; changed-live-content fresh-SHA + old-invocation immutability explicitly in `L-PUBLICATION-NOWRITE` |
| `test_marker_packages_reconstruct_every_byte` | Marker/legacy chunk reconstruction exact output/sha/receipt counts | `H-TRANSPORT-SUCCESS` |
| `test_read_and_usage_failures_preserve_public_process_semantics` | Invalid readable exit 2/stdout; missing issue exit 3; malformed ref usage exit 2 | `H-TRANSPORT-FAILURE` |
| `test_prepare_emits_only_bounded_metadata_before_chunks` | Prepare bounded metadata/no full package | `H-TRANSPORT-SUCCESS` |
| `test_invalid_deadline_is_a_usage_failure` | Nonpositive deadline usage failure JSON | `H-TRANSPORT-FAILURE` |
| `test_manifest_identity_must_match_requested_invocation` | Requested invocation id must match manifest id | `H-TRANSPORT-FAILURE` |
| `test_modified_and_premature_streams_have_no_receipt` | Premature finish/modified chunk/replay fail/remove state, no receipt | `H-TRANSPORT-FAILURE` |
| `test_real_linked_install_preserves_and_repeats_every_surface` | Linked install preserves existing files, renders all surfaces, idempotent repeat, no leftovers | `H-INSTALL-PACKAGE` |
| `test_manifest_and_upstream_install_update_remove_lifecycle` | Extension add/update/remove lifecycle/registry/installed yaml/preserved settings/external skills | `H-INSTALL-PACKAGE` |
| `test_modified_owned_artifact_stops_before_any_write` | Modified owned artifact stops before writes | `H-INSTALL-FAILURE` |
| `test_midwrite_collision_reports_actual_prefix_and_untouched_suffix` | Midwrite collision confirmed/failed/untouched exact/no partial files | `H-INSTALL-FAILURE` |
| `test_unsafe_linked_target_fails_before_writes` | Missing/unsafe symlink target fails before writes | `H-INSTALL-FAILURE` |
| `test_real_slow_endpoint_is_terminated_and_reaped` | Slow HTTP work terminated at deadline, process group reaped, timed_out outcome | `H-PROCESS-EVIDENCE-STATIC` |
| `test_packaged_extension_has_one_shared_upstream_surface` | Packaged extension commands/event/initialize contract | `H-INSTALL-PACKAGE` |
| `test_provider_comparison_requires_every_chunk_in_order` | Provider JSON text leaves match chunks in order; missing/reordered/compacted/spilled | `H-PROCESS-EVIDENCE-STATIC` |
| `test_canonical_manifest_hash_omits_self_and_verifies_artifacts` | Canonical manifest bytes/hash excludes self; verify artifact directory | `H-PROCESS-EVIDENCE-STATIC` |
| `test_external_watchdog_kills_nested_process_group_and_reaps` | External watchdog kills nested group TERM/KILL, reaps, no remaining children | `H-PROCESS-EVIDENCE-STATIC` |
| `test_harness_only_gate_does_not_create_unrelated_work_package` (5) | Pure/collection/deselected selections create no live fixture/controller state | `H-TRANSPORT-FAILURE` lightweight no-unrelated-fixture assertion; T001 updates its selected `test_work.py` nodeid/fixture names |
| `test_illegal_work_and_evidence_states_are_static_errors` | `mypy --strict` rejects illegal work/evidence states | `H-PROCESS-EVIDENCE-STATIC` |

## Preserved real tests and counts

- `tests/test_cross_repo_move.py` (2 functions/2 cases): unchanged; real GitHub
  cross-repo sub-issue contract against persistent anchors with cleanup/refusal.
- `tests/test_maintenance_repos.py` (4 functions/4 cases): #84 marker/filter/anchors
  preserved; recorded/long-lived fixture creation uses same marker helpers.
- Production mutation tests (`test_gh_transport.py`, `test_milestone*.py`) remain.

## Count/fixture-machinery reporting

Baseline fixture machinery in scope: setup.py 2,369 + conftest.py 687 + fixture
README 52 + pacing/controller self-tests 135 + controller probe 18 = 3,261 lines.
Final delivery records exact per-file/total before/after; requires clear decrease
and no replacement fake-project manager/scheduler/engine.
