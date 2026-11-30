ai_review_ci_schema_version := "1"
ai_review_ci_profile := "python"
ai_review_ci_ref := "main"
ai_review_ci_release_channel := "main"
ai_review_ci_workflow_template_version := "1"
ai_review_ci_local_delegation := "global-justfile"
ai_review_ci_default_branch := "main"

[doc("List available recipes")]
default:
    @just --list

[doc("Build the Python package distribution")]
build:
    @uv build

[doc("Prepare locked Python test dependencies explicitly.")]
test-prepare:
    uv sync --frozen --group test

[doc("Run one test file or exact pytest node suffix with bounded retained evidence.")]
test-file file case="":
    @ai-test-focus --runner pytest --file {{quote(file)}} {{if case == "" { "" } else { "--case " + quote(case) }}}

[doc("Check staged syntax; this does not execute behavioral tests.")]
test-commit:
    @ai-review-ci local-check --scope staged

[doc("Check outgoing syntax; complete behavioral acceptance runs in CI.")]
test-push:
    @ai-review-ci local-check --scope push

[doc("Run the CI acceptance gate")]
test-ci:
    @just -f ~/ai-review-ci/justfiles/python.just -d . test-ci

[doc("Run the scheduled whole-tree audit (semgrep and debt scans) through the central implementation.")]
ambient:
    @just -f ~/ai-review-ci/justfiles/python.just -d . ambient
