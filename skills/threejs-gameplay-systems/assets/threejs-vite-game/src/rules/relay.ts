// The rules of Relay as plain data and plain functions, so that another engine
// or a server can run them. Drawing, sound, input devices and clocks stay out.

export type RelayData = {
  stepsPerSecond: number;
  speed: number;
  dashMultiplier: number;
  acceleration: number;
  arena: { halfWidth: number; halfDepth: number; margin: number };
  playerRadius: number;
  relayRadius: number;
  relays: { x: number; z: number }[];
};

export type RelayRun = {
  elapsedSteps: number;
  x: number;
  z: number;
  vx: number;
  vz: number;
  collected: boolean[];
  score: number;
  complete: boolean;
};

export type Intent = { moveX: number; moveZ: number; dash: boolean };

export type RelayEvent = { type: 'collected'; index: number } | { type: 'completed' };

export function createRun(data: RelayData): RelayRun {
  return {
    elapsedSteps: 0,
    x: 0,
    z: 0,
    vx: 0,
    vz: 0,
    collected: data.relays.map(() => false),
    score: 0,
    complete: false,
  };
}

// Advances `run` in place by one step. The order below is part of the rules.
export function stepRun(run: RelayRun, intent: Intent, data: RelayData): RelayEvent[] {
  const events: RelayEvent[] = [];
  const dt = 1 / data.stepsPerSecond;
  if (!run.complete) run.elapsedSteps += 1;

  const length = Math.sqrt(intent.moveX * intent.moveX + intent.moveZ * intent.moveZ);
  const speed = (data.speed * (intent.dash ? data.dashMultiplier : 1)) / Math.max(1, length);
  const approach = 1 - Math.exp(-data.acceleration * dt);
  run.vx += (intent.moveX * speed - run.vx) * approach;
  run.vz += (intent.moveZ * speed - run.vz) * approach;

  const { halfWidth, halfDepth, margin } = data.arena;
  run.x = clamp(run.x + run.vx * dt, halfWidth - margin);
  run.z = clamp(run.z + run.vz * dt, halfDepth - margin);

  const reach = data.playerRadius + data.relayRadius;
  data.relays.forEach((relay, index) => {
    const dx = run.x - relay.x;
    const dz = run.z - relay.z;
    if (run.collected[index] || dx * dx + dz * dz > reach * reach) return;
    run.collected[index] = true;
    run.score += 1;
    events.push({ type: 'collected', index });
  });

  if (!run.complete && run.score >= data.relays.length) {
    run.complete = true;
    events.push({ type: 'completed' });
  }
  return events;
}

export function elapsedSeconds(run: RelayRun, data: RelayData): number {
  return run.elapsedSteps / data.stepsPerSecond;
}

function clamp(value: number, limit: number): number {
  return Math.min(limit, Math.max(-limit, value));
}
