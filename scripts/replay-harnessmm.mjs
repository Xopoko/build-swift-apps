#!/usr/bin/env node
// Offline comparison with Microsoft's HarnessMinusMinus, policy 6.
// https://github.com/microsoft/HarnessMinusMinus/tree/03724aae4c43e4452563794a904081797e5336fb
// Only import from a trusted checkout. Never execute a trace or read its logs.
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {resolve} from 'node:path';
import {pathToFileURL} from 'node:url';

const usage = 'Usage: node scripts/replay-harnessmm.mjs CHECKOUT TRACE.json [TRACE.json ...]';
const policy = {version: 6, enabled: true, maximum_candidates: 16,
  maximum_fast_steps: 8, maximum_public_bytes: 65536};
const tool = {name: 'run_tests', parameters: {type: 'object', additionalProperties: false,
  properties: {argv: {type: 'array', items: {type: 'string'}}, cwd: {type: 'string'}},
  required: ['argv', 'cwd']}};
const literal = value => typeof value === 'string' && value.trim() && !value.includes('\0');

function validate({cwd, steps, receipts}) {
  assert(literal(cwd));
  assert(Array.isArray(steps) && [2, 3, 4].includes(steps.length));
  assert(Array.isArray(receipts) && receipts.length >= 1 && receipts.length <= steps.length);
  assert.equal(new Set(steps.map(step => step.id)).size, steps.length);
  for (const [i, step] of steps.entries()) {
    assert(literal(step.id) && Array.isArray(step.argv) && step.argv.length && step.argv.every(literal));
    if (i === 0) assert.equal(step.requires, null);
    else {
      assert.equal(step.requires.id, steps[i - 1].id);
      assert(literal(step.requires.status));
    }
  }
  for (const [i, receipt] of receipts.entries()) {
    assert.equal(receipt.id, steps[i].id);
    assert(Number.isSafeInteger(receipt.exit) && receipt.exit >= 0);
    assert(literal(receipt.status) && literal(receipt.log));
  }
}

async function replay(ExecutableSubdag, trace) {
  validate(trace);
  const {cwd, steps, receipts} = trace;
  const args = steps.map(({argv}) => ({argv, cwd}));
  const candidates = steps.slice(1).map(({requires}, i) => ({
    candidate_id: 'ABC'[i], predecessor_id: i ? 'ABC'[i - 1] : 'root',
    tool: tool.name, arguments: args[i + 1], dependency_ids: [],
    guard: {return_code: 0, stdout_equals: requires.status},
    required_receipt_fields: ['return_code', 'stdout'],
    expected_local_cost: {selector_upper_tokens: 8192},
  }));
  const plan = JSON.stringify({candidates}).replaceAll('<', '\\u003c');
  const model = 'offline-replay';
  const events = [];
  const controller = new ExecutableSubdag({policy, model, record: event => events.push(event),
    request: () => assert.fail('Unexpected selector request')});
  // Synthetic admission prior from examples/guarded_reuse.mjs. No usage is metered.
  controller.slowTokens = 40000;
  let slowCalls = 0;
  async function* fallback() { slowCalls++; }
  let call = {type: 'tool-call', id: 'root-call', name: tool.name, arguments: JSON.stringify(args[0])};
  const messages = [
    {role: 'user', content: [{type: 'text', text: 'Verify the chosen Swift test scopes.'}]},
    {role: 'assistant', content: [{type: 'text', text: `<CHISEL_PLAN>${plan}</CHISEL_PLAN>`}, call]},
  ];
  const certificates = () => events.filter(event => event.kind === 'sar/substitution-certificate');
  for (const [i, receipt] of receipts.entries()) {
    const observation = JSON.stringify({return_code: receipt.exit, stdout: receipt.status, stderr: null});
    if (i > 0) {
      assert.equal(call.name, tool.name);
      const actual = JSON.parse(call.arguments);
      assert.deepEqual(actual, args[i]);
      controller.observeTool({call_id: call.id, name: call.name, arguments: actual, result: {observation}});
      const certificate = certificates()[i - 1];
      assert.equal(certificate.valid_substitution, true);
      assert.equal(certificate.candidate_id, candidates[i - 1].candidate_id);
      assert.deepEqual(certificate.guard, candidates[i - 1].guard);
      assert.equal(certificate.bypassed_slow_callback_id, `boundary-${i}`);
      assert.equal(certificate.call_id, call.id);
      assert.deepEqual(certificate.exact_arguments, args[i]);
      assert.deepEqual(certificate.native_receipt, {observation});
      messages.push({role: 'assistant', content: [call]});
    }
    messages.push({role: 'tool', toolCallId: call.id, content: [{type: 'text', text: observation}]});
    const calls = [];
    for await (const chunk of controller.stream({model, tools: [tool], messages}, fallback, `boundary-${i + 1}`)) {
      if (chunk.type === 'block-end' && chunk.block.type === 'tool-call') calls.push(chunk.block);
    }
    const continued = i + 1 < receipts.length;
    assert.equal(calls.length, Number(continued));
    assert.equal(slowCalls, Number(!continued));
    [call] = calls;
  }
  assert.equal(certificates().length, receipts.length - 1);
  // Guard rejection and graph exhaustion both return control to the caller.
  assert.equal(events.filter(e => e.kind === 'sar/pre-admission').length,
    Math.min(receipts.length, candidates.length));
  return {certificates: certificates().length, stopped: receipts.length < steps.length,
    actions: receipts.length, exit: receipts.at(-1).exit};
}

const [checkout, ...paths] = process.argv.slice(2);
if (!paths.length || ['--help', '-h'].includes(checkout)) {
  console.log(usage);
  process.exit(['--help', '-h'].includes(checkout) ? 0 : 2);
}
const url = pathToFileURL(resolve(checkout, 'integrations/deepseek_harness/sar_v2.mjs'));
const {ExecutableSubdag} = await import(url);
const totals = {scope: 'offline replay', traces: 0, actions: 0, certificates: 0,
  guard_stops: 0, stops_with_exit_zero: 0, exhausted: 0};
for (const path of paths) {
  try {
    const result = await replay(ExecutableSubdag, JSON.parse(await readFile(path, 'utf8')));
    totals.traces++;
    totals.actions += result.actions;
    totals.certificates += result.certificates;
    if (result.stopped && result.exit === 0) totals.stops_with_exit_zero++;
    totals[result.stopped ? 'guard_stops' : 'exhausted']++;
  } catch {
    // Avoid leaking private argv, paths or projected receipts through assertion errors.
    console.error(`Trace ${totals.traces + 1} is invalid or disagrees with HarnessMM policy 6.`);
    process.exit(1);
  }
}
console.log(JSON.stringify(totals));
