---
name: appstore-workflow-runner
description: "Define, audit, run or resume .asc/workflow.json automations for App Store and TestFlight releases."
---

# App Store Workflow Runner

Inspect the workflow file, referenced scripts, sub-workflows, hooks, environment
and saved outputs before running anything. Workflows can execute arbitrary
shell commands. Follow [ASC operations](../../shared/asc/operations.md) for all
effects, including error hooks. Keep JSON stdout separate from stderr.

## Commands

Verify flags first:

```bash
asc workflow --help
asc workflow validate --help
asc workflow list --help
asc workflow run --help
```

Inspect structure and preview the requested workflow. Validation checks structure only.

```bash
asc workflow validate
asc workflow list
asc workflow list --all
asc workflow run --dry-run beta BUILD_ID:123 GROUP_ID:abc
```

For a reviewed, authorized run, remove `--dry-run` and preserve the parameters.
On failure inspect the saved run and live effects first. Resume only if the
next step can safely be repeated, using `asc workflow run release --resume "RUN_ID"`.
Use the original workflow name and repeat any `--file` and `--env-file`
flags. Saved parameters and outputs are reused. Environment file contents
are not saved. Check for drift and omit new parameters.

## File Contract

- Default: `.asc/workflow.json`; override with `--file`.
- JSONC comments supported.
- Top-level hooks: `before_all`, `after_all`, `error`.
- Workflow keys: `description`, `private`, `env`, `steps`.
- Inspect each `run` or nested `workflow`, including conditions and outputs.
  Use `retry` only on repeatable run steps. A `timeout` can leave an
  upload or submission in progress. Check live state before a retry.
- Runtime params accept `KEY:VALUE` and `KEY=VALUE`; repeated keys are last-write-wins.
- Env precedence: `definition.env < workflow.env < CLI params`; for sub-workflows: `sub env < caller env/params < step with`.
- Conditional truthy values: `1`, `true`, `yes`, `y`, `on`.

Outputs:

- `run` steps that declare `outputs` must emit JSON stdout, have unique reference-safe `name`, and should call `asc ... --output json`.
- Reference as `${steps.step_name.OUTPUT_NAME}`.
- Keep secrets out of saved parameters and outputs. Check the local runs
  directory beside the workflow file before committing changes.

## Read-only example

```json
{
  "env": { "APP_ID": "123", "VERSION": "1.0.0" },
  "workflows": {
    "inspect": {
      "description": "Check a release without changing the app",
      "steps": [
        {
          "name": "build",
          "run": "asc builds info --app \"$APP_ID\" --version \"$VERSION\" --latest --platform IOS --output json",
          "outputs": { "BUILD_ID": "$.data.id" }
        },
        {
          "name": "readiness",
          "run": "asc validate --app \"$APP_ID\" --version \"$VERSION\" --platform IOS --output json"
        }
      ]
    }
  }
}
```

Check the output selector against the installed CLI's actual JSON. Use
`--latest` only for discovery. Bind any subsequent release to the verified
build ID and confirm it is attached to the intended version.

## Agent Rules

- Keep workflows repo-local and reviewed; do not put secrets in workflow JSON or outputs.
- Prefer dry-run before mutating release/TestFlight flows.
- Use `private: true` for helper workflows not meant for direct listing.
- After failures, preserve run ID and resume only when the command indicates recovery is safe.
