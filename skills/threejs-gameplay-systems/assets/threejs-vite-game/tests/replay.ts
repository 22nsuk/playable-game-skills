import { readFileSync, writeFileSync } from 'node:fs';
import { createRun, stepRun, type Intent, type RelayData, type RelayEvent, type RelayRun } from '../src/rules/relay';

// A recorded run that another engine can replay against the same relay.json.
// `step` counts every simulated step from 1, also after completion.
export type Recording = {
  version: 1;
  stepsPerSecond: number;
  inputs: Input[];
  expected: {
    events: (RelayEvent & { step: number })[];
    checkpoints: Checkpoint[];
    final: RelayRun & { step: number };
  };
};
export type Input = [steps: number, moveX: number, moveZ: number, dash: boolean];
type Checkpoint = Omit<RelayRun, 'elapsedSteps' | 'collected'> & { step: number };

const file = new URL('../replays/relay-run.json', import.meta.url);
const CHECKPOINT_STEPS = 30;

export const readRecording = (): Recording => JSON.parse(readFileSync(file, 'utf8'));

export function writeRecording({ version, stepsPerSecond, inputs, expected }: Recording): void {
  const rows = (items: unknown[], indent: string) =>
    `[\n${items.map((item) => `${indent}  ${JSON.stringify(item)}`).join(',\n')}\n${indent}]`;
  writeFileSync(file, `{
  "version": ${version},
  "stepsPerSecond": ${stepsPerSecond},
  "inputs": ${rows(inputs, '  ')},
  "expected": {
    "events": ${rows(expected.events, '    ')},
    "checkpoints": ${rows(expected.checkpoints, '    ')},
    "final": ${JSON.stringify(expected.final)}
  }
}
`);
}

export function expand(inputs: Input[]): Intent[] {
  return inputs.flatMap(([steps, moveX, moveZ, dash]) =>
    Array.from({ length: steps }, () => ({ moveX, moveZ, dash })));
}

export function record(data: RelayData, inputs: Input[]): Recording {
  const run = createRun(data);
  const events: Recording['expected']['events'] = [];
  const checkpoints: Checkpoint[] = [];
  const intents = expand(inputs);
  intents.forEach((intent, index) => {
    const step = index + 1;
    for (const event of stepRun(run, intent, data)) events.push({ step, ...event });
    if (step % CHECKPOINT_STEPS === 0) {
      const { score, complete } = run;
      checkpoints.push({ step, ...roundedMotion(run), score, complete });
    }
  });
  const final = { step: intents.length, ...run, ...roundedMotion(run) };
  return { version: 1, stepsPerSecond: data.stepsPerSecond, inputs, expected: { events, checkpoints, final } };
}

function roundedMotion({ x, z, vx, vz }: RelayRun) {
  const round = (value: number) => Math.round(value * 1e9) / 1e9;
  return { x: round(x), z: round(z), vx: round(vx), vz: round(vz) };
}

// Plays the whole game: every relay, dashes, the right edge and a walk after
// completion. It steers by the state, so it still arrives after a speed change.
export function pilot(data: RelayData): Input[] {
  const run = createRun(data);
  const inputs: Input[] = [];
  const hold = (steps: number, moveX: number, moveZ: number, dash: boolean) => {
    inputs.push([steps, moveX, moveZ, dash]);
    for (const intent of expand(inputs.slice(-1))) stepRun(run, intent, data);
  };
  const steerTo = (index: number) => {
    const { x, z } = data.relays[index];
    for (let tries = 0; tries < 60 && !run.collected[index]; tries += 1) {
      const dx = x - run.x;
      const dz = z - run.z;
      const distance = Math.hypot(dx, dz);
      hold(12, Number((dx / distance).toFixed(2)), Number((dz / distance).toFixed(2)), distance > 4);
    }
  };
  for (const index of [6, 7]) steerTo(index);
  hold(45, 1, 0, true);
  for (const index of [3, 2, 1, 0, 4, 5]) steerTo(index);
  hold(30, 0.5, -0.25, false);
  hold(15, 0, 0, false);
  return inputs;
}
