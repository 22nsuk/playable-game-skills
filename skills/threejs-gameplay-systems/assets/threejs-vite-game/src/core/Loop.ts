// A longer gap, such as a hidden tab, is dropped instead of replayed in a burst.
const MAX_FRAME_SECONDS = 0.1;
// Added frame times can end a rounding error short of a step. Such a step is
// due now; waiting for the next frame would depend on the display rate.
const ROUNDING_SECONDS = 1e-9;

// Runs equal simulation steps whatever the display rate is.
export class Loop {
  private frameId = 0;
  private running = false;
  private lastTime: number | null = null;
  private pending = 0;

  constructor(
    private readonly stepSeconds: number,
    private readonly step: () => void,
    // `blend` is how far this frame lies between the last two steps, from 0 to 1.
    private readonly draw: (blend: number, frameSeconds: number) => void,
  ) {}

  start(): void {
    if (this.running) return;
    this.running = true;
    this.lastTime = null;
    this.frameId = requestAnimationFrame(this.tick);
  }

  stop(): void {
    this.running = false;
    cancelAnimationFrame(this.frameId);
  }

  // One display frame at `time` in milliseconds. Tests call it without a browser.
  frame(time: number): void {
    const last = this.lastTime ?? time;
    const seconds = Math.min(Math.max((time - last) / 1000, 0), MAX_FRAME_SECONDS);
    this.lastTime = Math.max(last, time);
    this.pending += seconds;
    while (this.pending >= this.stepSeconds - ROUNDING_SECONDS) {
      this.pending = Math.max(0, this.pending - this.stepSeconds);
      this.step();
    }
    this.draw(this.pending / this.stepSeconds, seconds);
  }

  private readonly tick = (time: number) => {
    this.frame(time);
    if (this.running) this.frameId = requestAnimationFrame(this.tick);
  };
}
