# AdaptOrch GitHub Action

Use [AdaptOrch PESCO-LITE PR Guard](https://github.com/marketplace/actions/adaptorch-pesco-lite-pr-guard)
to review structural changes in a pull request. Start with the read-only workflow
below. It needs no AdaptOrch account or model credentials. See the
[setup guide and next steps](https://adaptorch.com/ai-pr-review/?utm_source=github&utm_medium=docs&utm_campaign=pr_checks#github-review).

## Read-only pull request check

Save this as `.github/workflows/adaptorch.yml` on the default branch, then
open a pull request. The full history makes the base commit available.

```yaml
name: AdaptOrch PR Guard
on:
  pull_request:
permissions:
  contents: read
jobs:
  guard:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          fetch-depth: 0
          persist-credentials: false
      - id: guard
        uses: dmae97/adaptorch-action@877e349bb33ff952f2b407a1bbd4ae086ded8f5c # v1.2.0
        with:
          comment-on-pr: 'false'
```

Open the job summary to inspect risk, suggested review steps and alerts.
The action flags possible secret changes and reports edits to source files
without corresponding test-file changes. It does not run your tests by default.
Keep normal test jobs in place. Run an optional `check-command` only in an
environment suitable for executing the checked-out code.

For a sticky PR comment, grant `pull-requests: write` and turn on `comment-on-pr`
only where the token has permission. Fork PRs may have read-only tokens.
Use `sarif-file` or `receipt-file` to write a new file locally. Uploading an
artifact or a code scanning result requires a separate step.

## Optional hosted run

Only for a trusted workflow, store an [AdaptOrch service key](https://adaptorch.com/app/api-keys)
as `ADAPTORCH_API_KEY` in GitHub Actions secrets. This action no longer accepts
provider credentials. Hosted submissions can consume quota. Verify your plan
supports the requested task before submitting it.

```yaml
name: Hosted AdaptOrch run
on: workflow_dispatch
permissions:
  contents: read
jobs:
  hosted:
    runs-on: ubuntu-latest
    steps:
      - id: adaptorch
        uses: dmae97/adaptorch-action@877e349bb33ff952f2b407a1bbd4ae086ded8f5c # v1.2.0
        with:
          api-key: ${{ secrets.ADAPTORCH_API_KEY }}
          prompt: Give a concise checklist for reviewing a Python release.
          verification: report
```

## Supply CI context or a run specification

Pass a workspace-relative UTF-8 file with `context-file` alongside `prompt`, or
use `run-spec-file` instead of `prompt` for the v1 JSON run specification. Only the
explicitly supplied task is sent by these examples. Leave `include-git-diff` disabled
unless you intend to share a sanitized diff with the hosted service. Both file types have a
1 MiB limit; the prompt has a 64 KiB limit. Paths must stay inside the workspace.

For example, after a workflow checks out its own repository and creates a curated
`validation-summary.txt`, the action step can use:

```yaml
      - id: adaptorch
        uses: dmae97/adaptorch-action@877e349bb33ff952f2b407a1bbd4ae086ded8f5c # v1.2.0
        with:
          api-key: ${{ secrets.ADAPTORCH_API_KEY }}
          prompt: Summarize the supplied validation results and identify unknowns.
          context-file: validation-summary.txt
          report-file: adaptorch-report.json
```

`report-file` is opt-in and must name a new file in an existing workspace directory.
It contains the saved run's input and output. The action does not upload it as a
workflow artifact or print its contents. Download requires a terminal run and a
server that supports the run report endpoint.

## Hosted inputs

| Input | Meaning |
| --- | --- |
| `api-key` | Selects hosted mode. Without it the action performs a local PR check. |
| `prompt` | A task description. Choose exactly one of this, `run-spec-file`, or `resume-run-id`. |
| `run-spec-file` | Workspace-relative JSON task specification with 1–50 `subtasks`. |
| `context-file` | Workspace-relative UTF-8 context, only with `prompt`. |
| `resume-run-id` | Observe an existing run without a new submission. Do not also pass a prompt, run spec, context, idempotency key, or provider credentials. |
| `idempotency-key` | Optional hyphenated UUID. If omitted, a UUID is generated for this submission. |
| `api-url` | API origin, default `https://adaptorch.com`. HTTPS is required except for exact loopback HTTP hosts. |
| `wait-timeout-seconds` | Polling deadline, 1–3600; default 180. |
| `poll-interval-seconds` | Polling interval, 1–60; default 2. |
| `verification` | `off`, `report` (default), or `required`. |
| `report-file` | Optional new workspace-relative path for the saved JSON run report. |

## Hosted outputs and failure behavior

`run-id`, `status`, `result-status`, `evaluation-status`, `verification-status`,
`idempotency-key`, and, when a report is saved, `report-sha256` are available as
step outputs. Missing or unrecognized optional statuses are reported as
`NOT_REPORTED` or `UNKNOWN`; failed evidence reads are `UNAVAILABLE`.

An unsuccessful run, an unknown status, a polling deadline, invalid input or a
request failure fails the action. `verification: report` reports the available
verdict but does not fail solely because it is missing or failed. Use
`verification: required` to fail unless the server explicitly reports `PASSED`.
`SUCCEEDED` means execution finished; it does not imply answer correctness or a
passed verification. `result-status` can independently be `DEGRADED`.

A timeout or lost response does not prove that no run was created. The action
never automatically retries a submission and does not cancel server work on a
polling deadline. To retry an uncertain submission, use the **same**
`idempotency-key` with the unchanged request. A fresh workflow attempt generates a
new key unless one is supplied. If the run ID is already known, use
`resume-run-id` instead; it only reads. Configure workflow recovery around these
outputs and the submission UUID in the log.

## Security

Only run secret-bearing workflows in a trusted context. GitHub does not normally
provide repository secrets to workflows triggered by forked pull requests. Avoid
`pull_request_target` combined with checkout or execution of untrusted PR code.
Inputs are sent to the configured AdaptOrch service and may be sent to the chosen
model provider, so curate context and inspect report files before sharing them.
The chosen `api-url` receives the AdaptOrch key. Use only a trusted service origin.
A receipt or a reported verification status does not grant release approval.
