import { Vector2 } from 'three';
import { InputController } from '../core/InputController';
import { Loop } from '../core/Loop';
import relayData from '../data/relay.json';
import { createRun, elapsedSeconds, stepRun, type RelayData, type RelayRun } from '../rules/relay';
import { AudioSystem } from '../systems/AudioSystem';
import { DebugTools } from '../systems/DebugTools';
import { Hud } from '../systems/Hud';
import { createSeededRandom } from '../utils/random';
import { GameView, type Motion } from '../view/GameView';

// The browser host: it turns input into intents, runs the rules in fixed steps
// and passes their events and state to sound, HUD and view.
export class Game {
  // A copy, because the development panel tunes it.
  private readonly data: RelayData = structuredClone(relayData);
  private readonly stepSeconds = 1 / this.data.stepsPerSecond;
  private readonly view: GameView;
  private readonly input: InputController;
  private readonly audio = new AudioSystem();
  private readonly hud = new Hud();
  private readonly debugTools: DebugTools;
  private readonly loop = new Loop(
    this.stepSeconds,
    () => this.step(),
    (blend, seconds) => {
      this.frame += 1;
      if (this.pausedForScreenshot) this.draw(1, 0);
      else this.draw(blend, seconds);
    },
  );

  private run = createRun(this.data);
  private previous: Motion = this.run;
  private frame = 0;
  private readonly move = new Vector2();
  // For presentation only, such as the resting angle of a relay; the seed() test
  // hook keeps captures the same. Randomness that affects the outcome belongs in
  // the run: see references/portable-rules.md in threejs-gameplay-systems.
  private viewRandom = createSeededRandom(1);
  private pausedForScreenshot = false;
  private captureReducedMotion = false;
  private readonly motionPreference = window.matchMedia('(prefers-reduced-motion: reduce)');

  constructor(private readonly canvas: HTMLCanvasElement) {
    this.view = new GameView(canvas, this.data);
    this.input = new InputController(
      this.getElement('#touch-stick'),
      this.getElement('#touch-knob'),
      this.getElement('#dash-button'),
    );
    this.debugTools = new DebugTools(this.data, this.view.tuning);
    this.hud.setTarget(this.data.relays.length);
    canvas.addEventListener('webglcontextlost', this.onContextLost);
    canvas.addEventListener('webglcontextrestored', this.onContextRestored);
    if (import.meta.env.DEV) this.installTestHooks();
  }

  start(): void {
    this.loop.start();
  }

  dispose(): void {
    this.loop.stop();
    this.canvas.removeEventListener('webglcontextlost', this.onContextLost);
    this.canvas.removeEventListener('webglcontextrestored', this.onContextRestored);
    this.input.dispose();
    this.audio.dispose();
    this.debugTools.dispose();
    this.view.dispose();
    window.__THREE_GAME_DIAGNOSTICS__ = undefined;
    window.__THREE_GAME_TEST_HOOKS__ = undefined;
  }

  private step(): void {
    if (this.pausedForScreenshot) return;
    const { x, z, vx, vz } = this.run;
    this.previous = { x, z, vx, vz };
    this.input.readMovement(this.move);
    const intent = { moveX: this.move.x, moveZ: this.move.y, dash: this.input.readDash(this.stepSeconds) };
    for (const event of stepRun(this.run, intent, this.data)) {
      if (event.type !== 'collected') continue;
      this.audio.pickup(event.index);
      this.hud.flashPickup(this.reducedMotion);
    }
  }

  private draw(blend: number, seconds: number): void {
    const { run, previous, reducedMotion } = this;
    this.view.draw({ previous, run, blend, seconds, reducedMotion, still: this.captureReducedMotion });
    this.hud.update(run.score, this.data.relays.length, elapsedSeconds(run, this.data), run.complete);
    this.publishDiagnostics();
  }

  // The test hook alone freezes ambient animation time for stable captures.
  // The live preference removes decorative player bob/HUD translation without
  // pausing simulation or changing movement, collection, or ambient time.
  private get reducedMotion(): boolean {
    return this.captureReducedMotion || this.motionPreference.matches;
  }

  private readonly onContextLost = () => {
    this.loop.stop();
    this.input.setEnabled(false);
    this.audio.setPaused(true);
    this.hud.showGraphicsLost(true);
  };

  private readonly onContextRestored = () => {
    this.hud.showGraphicsLost(false);
    this.audio.setPaused(false);
    this.input.setEnabled(true);
    this.loop.start();
  };

  private installTestHooks(): void {
    // Deterministic hooks consumed by tests/visual-regression.template.ts and
    // bot playtests. Keep these real when evolving the game: silent no-op hooks
    // produce flaky screenshot baselines.
    window.__THREE_GAME_TEST_HOOKS__ = {
      seed: (value: number) => {
        this.viewRandom = createSeededRandom(value);
      },
      setState: (name: string) => {
        if (name !== 'active-play' && name !== 'complete') throw new Error(`Unknown test state: ${name}`);
        const run = createRun(this.data);
        if (name === 'complete') {
          run.collected.fill(true);
          run.score = run.collected.length;
          run.complete = true;
        }
        this.restart(run);
        return { state: name };
      },
      setPausedForScreenshot: (paused: boolean) => {
        this.pausedForScreenshot = paused;
      },
      setReducedMotion: (enabled: boolean) => {
        this.captureReducedMotion = enabled;
        this.draw(1, 0);
      },
      hideDebugUi: (hidden: boolean) => {
        this.debugTools.setHidden(hidden);
      },
    };
  }

  private restart(run: RelayRun): void {
    this.run = run;
    this.previous = run;
    this.view.restart(run, this.viewRandom);
    this.draw(1, 0);
  }

  private publishDiagnostics(): void {
    const { run } = this;
    const { playerHeight, renderer, canvas } = this.view.diagnostics();
    window.__THREE_GAME_DIAGNOSTICS__ = {
      frame: this.frame,
      elapsed: elapsedSeconds(run, this.data),
      score: run.score,
      targetScore: this.data.relays.length,
      complete: run.complete,
      player: {
        position: { x: run.x, y: playerHeight, z: run.z },
        speed: Math.hypot(run.vx, run.vz),
      },
      renderer,
      canvas,
    };
  }

  private getElement(selector: string): HTMLElement {
    const element = document.querySelector<HTMLElement>(selector);
    if (!element) throw new Error(`Missing element: ${selector}`);
    return element;
  }
}
