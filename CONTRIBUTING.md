# Contributing

Contributions are welcome for reusable Swift and Apple-platform development
workflows.

## Open an issue or pull request

- Use the [issue templates](https://github.com/Xopoko/build-swift-apps/issues/new/choose)
  for a reproducible bug or a proposed workflow. Report vulnerabilities
  through the [private reporting process](SECURITY.md).
- For a pull request, include the affected skill or script, the host and agent
  you tested, and the results. Use a small, standalone sample project where
  possible. Remove credentials, personal paths, and company details from
  examples, logs, and screenshots before sharing them.

## Run the checks

Run the package validator and tests from the repository root on macOS or Linux
(including WSL).

```bash
./scripts/validate-package.sh
python3 -m unittest discover -s scripts/tests
for test in scripts/tests/test-*.sh; do bash "$test" || exit 1; done
```

On a Mac with Xcode, check the required tools for Apple and MCP workflows.

```bash
./scripts/doctor.sh --profile core --profile mcp --strict
```

Windows can run the portable Python tests with
`python -m unittest discover -s scripts/tests`.

The Swift compatibility jobs use pinned [official Swift images](https://hub.docker.com/_/swift)
for 6.0.3 and 6.4.3. They build the migration guide's mixed-mode package
and test that each module observes its own language mode. To reproduce
with a compatible local SDK, run `python3 -B -m unittest -v scripts.tests.test_swift_toolchain`.
The macOS job also exercises Xcode, preview exports and SDK-gated UI
examples. The profiler fixture uses Xcode clang and dsymutil to verify
UUID matching with and without a separate debug library. Keep those
tests on compatible Xcode and Swift combinations.

## Check Xcode MCP changes

Use an authorized disposable project on the selected Mac. Record the
client, Xcode build, SDK, compiler and destination. Compare referenced
tool names and required parameters with the live client. Keep permissions
and device selection local. Do not put an MCP login or agent in CI.

1. Create a test app with Swift Testing or open a trusted fixture. Match
   the returned workspace identifier to the container. Check actual
   targets, scheme, destination and plan, including a second unrelated
   open workspace when available.
2. Build the fixture. Add a uniquely named test, discover it and run
   only that test. Compare case state and counts with the fresh result
   bundle. For UI work compare the preview with the running build.
3. For [Apple device input](shared/xcode-runtime.md#device-input),
   compare a standalone session on an installed app with a workspace
   session after a visible code change. Verify the exact Simulator,
   tap, keyboard input and scroll state using the hierarchy and images.
   Confirm the existing process survives standalone inspection. For a
   fresh install check the changed UI. Test the installer in a temporary
   Codex home. Never include the exported skill in the package.
4. Stop only the runs and device sessions you started. Close temporary
   workspaces. Check the CLI alternative without a connection.

On macOS 27.2.1 arm64, Codex CLI 0.177.4, Xcode 27.2 (27B52),
Apple Swift 6.4.2 (swiftlang-6.4.2.1.9) and macOS SDK 27.2, the App
template returned an empty target list at creation. Listing targets in
the opened workspace found the app, unit tests and UI tests. A path
failed as a target query handle. The returned workspace identifier worked.
These observations motivate checks for the installed version.

## Change a skill

Keep the scope specific to Swift and Apple development. Identify a missed
capability and the outcome it changes. Check current Apple or Swift sources,
the active SDK and any overlapping Xcode skill. Prefer a short reference
or a deterministic check when an existing route already owns the outcome.
Keep alternative workflows open where the choice is project-specific.

For a version-sensitive claim, reproduce the behavior on an isolated example
and include a counterexample or limitation. Record the environment. For
behavioral comparisons, try the same tasks without the plugin, with the
current package and with the proposed change. Include a case where the
advice would be unnecessary. Check the output independently, including
wrong actions, missed cases and cost. Separate discovery from explicit
invocation. Recheck the benefit after toolchain or model changes.

Keep each skill focused on one job. Link to shared material in
[`shared/`](shared/) and keep examples reusable. When adding, renaming, or removing
a skill, update the catalog and affected agent manifests together. For a new
required tool, update the installation guide, doctor, and dependency installer.

Edit portable identity, version and server settings in `plugin.json` and
`mcp.json`. Run `python3 scripts/sync-package.py` after changing those
files or the skill inventory. Keep frontmatter to a name and a one-line
description. Use double quotes if a description contains YAML punctuation.
Keep the Codex label, short description and example prompt in sync.
The validator checks this repository's metadata subset, routes and local
references without a network connection. Link each reference guide from
a skill or another reachable guide.

## Test skill selection

`python3 scripts/eval-routing.py` emits JSONL prompts without answer keys.
Give the prompts and the installed router to a fresh evaluator. Let it
open the two route guides only as needed. For each task request the first
specialist name, `direct` for in-domain work needing no specialist, or
`none` for unrelated work. Do not execute the tasks. Save replies as
JSONL with string fields `id` and `skill`. Run
`python3 scripts/eval-routing.py --score replies.jsonl`. Missing, duplicate
and extra decisions fail. Cover every specialist and include unrelated
requests. Keep the answer key out of the evaluator's input.

To test which additional specialists the agent consults, also ask for a
`guides` array of their names, excluding the primary choice. Pass
`--with-guides` to the scorer. Only cases annotated with `guides` check this
array. An empty array on a control case checks for unnecessary routing.
The default score still checks only the primary choice.

Record the model, host, version, prompt set and disagreements. This measures
route selection given the router. To measure automatic discovery, start a
separate session per task without showing the router. For runtime changes,
also exercise an actual task on a disposable project and check its outcome
independently. Byte counts of files or logs measure only their size.

## Compare instruction costs

Keep prompts, enabled Apple skills and the tokenizer fixed across revisions.
Record each task's router, specialist and references actually opened,
including external Apple files. Count each read once per task for a
deduplicated estimate. Compare the same file sets separately to isolate
editing from different routing choices. Include a run without Apple
guides. Keep the measurements and exports outside the package. Report
instruction tokens separately from model usage, tool output and cache hits.
Check the answers and verification steps before treating a smaller total
as an improvement.

The trace tests exercise the profiling guide with synthetic arguments.
On a Mac, also check the commands against a disposable recording. Verify
track names, process, time range and a recognizable stack frame. Empty
triage output cannot establish that the app is responsive.

## Check test transitions

The [test helper](shared/test-plans.md) implements a bounded form of
[HarnessMM decision reuse](https://arxiv.org/html/2610.32813#S4).
It creates a fresh graph for one invocation. The agent chooses literal
scopes up front. Each later action needs exit zero and the expected status
from its immediate predecessor. The first unexpected result ends the run.
The host retains control of model requests.

For an optional offline conformance check, use a trusted checkout of
[Microsoft's controller](https://github.com/microsoft/HarnessMinusMinus/tree/03724aae4c43e4452563794a904081797e5336fb)
and Node.js. Set `HARNESSMM` to its root. Set `PASS_TRACE` and `STOP_TRACE`
to the private trace paths from a successful plan and an unmatched filter.

```bash
node scripts/replay-harnessmm.mjs "$HARNESSMM" "$PASS_TRACE" "$STOP_TRACE"
```

Replay loads code from that checkout. It sends the recorded arguments,
exit and status to the local policy 6 controller. It checks every action,
certificate and return to the simulated caller without running the recorded
commands or reading logs. The admission prior and callbacks are synthetic.
Certificates count matched transitions in replay. A rejected transition
counts as a guard stop. Stops with exit zero are cases where a plain
`&&` would continue. Exhausting the graph can still end in a failed test.

Compare changes on the same fixtures, scopes and toolchains. Include
skipped, unmatched, failing and successful cases. Check coverage, status
and native call order first. Compare the total size of commands and
responses against separate invocations, including failures. To claim
end-to-end token savings, meter full agent sessions including planning,
recovery and verification on held-out tasks. Keep raw traces local.

See [AGENTS.md](AGENTS.md) for the repository layout and packaging details.
