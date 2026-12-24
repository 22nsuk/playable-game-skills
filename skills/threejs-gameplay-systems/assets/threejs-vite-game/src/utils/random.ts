/**
 * Deterministic seeded RNG (mulberry32) for presentation. Use it instead of
 * Math.random so the __THREE_GAME_TEST_HOOKS__ seed() hook keeps visual
 * baselines reproducible. Its state is hidden in the returned function, so
 * randomness that affects the outcome needs its own state in the run instead.
 */
export function createSeededRandom(seed: number): () => number {
  let state = seed >>> 0;
  return () => {
    state = (state + 0x6d2b79f5) >>> 0;
    let t = state;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
