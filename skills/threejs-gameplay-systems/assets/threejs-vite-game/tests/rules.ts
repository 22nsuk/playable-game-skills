import { readFileSync } from 'node:fs';
import { expect, test } from '@playwright/test';
import { Loop } from '../src/core/Loop';
import { createRun, elapsedSeconds, stepRun, type Intent, type RelayData } from '../src/rules/relay';
import { expand, pilot, readRecording, record, writeRecording } from './replay';

const source = (path: string) => readFileSync(new URL(path, import.meta.url), 'utf8');
const game: RelayData = JSON.parse(source('../src/data/relay.json'));

// Numbers that are easy to check by hand: each step closes half of the gap to
// the wanted velocity, and a contact happens at a distance of 1.
const simple: RelayData = {
  stepsPerSecond: 10,
  speed: 8,
  dashMultiplier: 2,
  acceleration: Math.LN2 * 10,
  arena: { halfWidth: 5, halfDepth: 3, margin: 1 },
  playerRadius: 0.25,
  relayRadius: 0.75,
  relays: [{ x: 3, z: 0 }],
};
const idle: Intent = { moveX: 0, moveZ: 0, dash: false };
const right: Intent = { moveX: 1, moveZ: 0, dash: false };

test('a step approaches the wanted velocity, then moves', () => {
  const run = createRun(simple);
  stepRun(run, right, simple);
  expect(run).toMatchObject({ vx: expect.closeTo(4, 12), x: expect.closeTo(0.4, 12) });
  stepRun(run, { ...right, dash: true }, simple);
  expect(run).toMatchObject({ vx: expect.closeTo(10, 12), x: expect.closeTo(1.4, 12), z: 0 });
  stepRun(run, idle, simple);
  expect(run).toMatchObject({ vx: expect.closeTo(5, 12), x: expect.closeTo(1.9, 12) });
});

test('input longer than 1 is limited and shorter input is slower', () => {
  const velocity = (moveX: number, moveZ: number) => {
    const run = createRun(simple);
    stepRun(run, { moveX, moveZ, dash: false }, simple);
    return [run.vx, run.vz];
  };
  expect(velocity(30, 40)).toEqual([expect.closeTo(2.4, 12), expect.closeTo(3.2, 12)]);
  expect(velocity(0, -0.5)).toEqual([0, expect.closeTo(-2, 12)]);
});

test('the player stops at the arena margin', () => {
  const run = createRun(simple);
  for (let step = 0; step < 20; step += 1) stepRun(run, { moveX: -1, moveZ: 1, dash: true }, simple);
  expect(run).toMatchObject({ x: -4, z: 2 });
});

test('relays in reach are collected once, in index order, before completion', () => {
  const data = { ...simple, relays: [{ x: 0, z: -0.5 }, { x: 4, z: 0 }, { x: 1, z: 0 }] };
  const run = createRun(data);
  expect(stepRun(run, idle, data)).toEqual([{ type: 'collected', index: 0 }, { type: 'collected', index: 2 }]);
  expect(run).toMatchObject({ collected: [true, false, true], score: 2, complete: false });
  expect(stepRun(run, idle, data)).toEqual([]);
  run.x = 3;
  expect(stepRun(run, idle, data)).toEqual([{ type: 'collected', index: 1 }, { type: 'completed' }]);
  expect(run).toMatchObject({ score: 3, complete: true });
});

test('the clock counts the completing step and then stops while movement goes on', () => {
  const run = createRun(simple);
  let steps = 0;
  while (!run.complete && steps < 50) {
    stepRun(run, right, simple);
    steps += 1;
  }
  expect(run).toMatchObject({ complete: true, elapsedSteps: steps });
  const { x } = run;
  expect(stepRun(run, { ...idle, moveX: -1 }, simple)).toEqual([]);
  stepRun(run, { ...idle, moveX: -1 }, simple);
  expect(run.elapsedSteps).toBe(steps);
  expect(run.x).toBeLessThan(x);
  expect(elapsedSeconds({ ...run, elapsedSteps: 36_000 }, game)).toBe(600);
});

test('a run survives a JSON round trip', () => {
  const intents = expand(readRecording().inputs);
  const half = Math.floor(intents.length / 2);
  let run = createRun(game);
  const direct = createRun(game);
  intents.forEach((intent, index) => {
    if (index === half) run = JSON.parse(JSON.stringify(run));
    stepRun(run, intent, game);
    stepRun(direct, intent, game);
  });
  expect(run).toEqual(direct);
});

test('the rules use no module, page, clock or random source', () => {
  expect(source('../src/rules/relay.ts'))
    .not.toMatch(/\bimport\b|\brequire\b|\b(window|document|performance|Date)\b|Math\.random/);
});

test('30, 60 and 144 Hz displays show the same state at the same time', () => {
  const intents = expand(readRecording().inputs);
  // The three rates share a frame six times a second. Compare as many as the recording covers.
  const shared = Math.floor((intents.length * 6) / game.stepsPerSecond);
  const wrong: string[] = [];
  // Page time is rarely a round number, and the frame times below are rounded too.
  for (const start of [0, 5000, 1234.567]) {
    const shown = [30, 60, 144].map((hertz) => {
      const run = createRun(game);
      const states: string[] = [];
      let step = 0;
      let blend = 0;
      const loop = new Loop(1 / game.stepsPerSecond, () => {
        stepRun(run, intents[step], game);
        step += 1;
      }, (value) => { blend = value; });
      for (let frame = 0; frame <= (shared * hertz) / 6; frame += 1) {
        loop.frame(start + (frame * 1000) / hertz);
        const due = Math.floor((frame * game.stepsPerSecond) / hertz);
        if (step !== due || blend < 0 || blend >= 1) {
          wrong.push(`${hertz} Hz, frame ${frame}: step ${step} of ${due}, blend ${blend}`);
        }
        if ((frame * 6) % hertz === 0) states.push(JSON.stringify(run));
      }
      return states;
    });
    expect(shown[0]).toHaveLength(shared + 1);
    expect(shown[1]).toEqual(shown[0]);
    expect(shown[2]).toEqual(shown[0]);
  }
  expect(wrong).toEqual([]);
});

test('the loop keeps real time, bounds a stall and never runs backwards', () => {
  let steps = 0;
  let blend = 0;
  const loop = new Loop(1 / 60, () => { steps += 1; }, (value) => { blend = value; });
  const after = (time: number) => {
    const before = steps;
    loop.frame(time);
    expect(blend).toBeGreaterThanOrEqual(0);
    expect(blend).toBeLessThan(1);
    return steps - before;
  };
  expect(after(1000)).toBe(0);
  expect(after(1025)).toBe(1);
  expect(blend).toBeCloseTo(0.5, 9);
  expect(after(1035)).toBe(1);
  expect(after(900)).toBe(0);
  expect(after(1035)).toBe(0);
  expect(after(61_035)).toBeLessThanOrEqual(6);
  expect(after(61_055)).toBeLessThanOrEqual(2);
});

test('a restarted loop does not make up for the pause', () => {
  let tick: FrameRequestCallback = () => {};
  globalThis.requestAnimationFrame = (callback) => { tick = callback; return 1; };
  globalThis.cancelAnimationFrame = () => {};
  let steps = 0;
  const loop = new Loop(1 / 60, () => { steps += 1; }, () => {});
  loop.start();
  tick(1000);
  tick(1020);
  loop.stop();
  loop.start();
  tick(9000);
  expect(steps).toBe(1);
  tick(9015);
  expect(steps).toBe(2);
});

// `npm run record:replay` rewrites the file. A plain check only reads it.
test('the recording replays to the same events and states', ({}, info) => {
  if (info.config.updateSnapshots === 'all') writeRecording(record(game, pilot(game)));
  const recording = readRecording();
  const replayed = record(game, recording.inputs);
  const near = <T extends { x: number; z: number; vx: number; vz: number }>(state: T) => ({
    ...state,
    x: expect.closeTo(state.x, 6),
    z: expect.closeTo(state.z, 6),
    vx: expect.closeTo(state.vx, 6),
    vz: expect.closeTo(state.vz, 6),
  });
  expect(replayed).toEqual({
    ...recording,
    expected: {
      events: recording.expected.events,
      checkpoints: recording.expected.checkpoints.map(near),
      final: near(recording.expected.final),
    },
  });
});

test('the recording covers the whole game and no borderline contact', () => {
  const { inputs, expected } = readRecording();
  expect(expected.final).toMatchObject({ complete: true, score: game.relays.length });
  expect(expected.final.elapsedSteps).toBeLessThan(expected.final.step);

  const run = createRun(game);
  const reach = game.playerRadius + game.relayRadius;
  const edge = game.arena.halfWidth - game.arena.margin;
  let dashSteps = 0;
  let edgeSteps = 0;
  let closest = Infinity;
  for (const intent of expand(inputs)) {
    const before = [...run.collected];
    stepRun(run, intent, game);
    if (intent.dash) dashSteps += 1;
    if (run.x === edge) edgeSteps += 1;
    game.relays.forEach(({ x, z }, index) => {
      if (!before[index]) closest = Math.min(closest, Math.abs(Math.hypot(run.x - x, run.z - z) - reach));
    });
  }
  expect(dashSteps).toBeGreaterThan(0);
  expect(edgeSteps).toBeGreaterThan(0);
  expect(closest, 'a port with a small rounding difference must collect at the same step').toBeGreaterThan(0.001);
});
