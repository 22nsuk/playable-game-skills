export class AudioSystem {
  private context: AudioContext | null = null;
  private paused = false;

  constructor() {
    window.addEventListener('pointerdown', this.unlock);
    window.addEventListener('pointerup', this.unlock);
    window.addEventListener('keydown', this.unlock);
  }

  // Browsers allow sound only after a player gesture. A mouse press counts at
  // once, a touch or pen only when it lifts. A context opened too early would
  // stay suspended.
  private readonly unlock = (event: Event) => {
    const tooEarly = event.type === 'pointerdown' && (event as PointerEvent).pointerType !== 'mouse';
    if (this.paused || tooEarly) return;
    this.stopWaitingForGesture();
    const AudioContextClass =
      window.AudioContext ||
      (window as unknown as { webkitAudioContext?: typeof AudioContext }).webkitAudioContext;
    if (!AudioContextClass) return;
    this.context = new AudioContextClass();
    void this.context.resume();
  };

  setPaused(paused: boolean): void {
    this.paused = paused;
    if (paused) void this.context?.suspend();
    else void this.context?.resume();
  }

  pickup(index: number): void {
    if (!this.context || this.context.state !== 'running') return;
    const oscillator = this.context.createOscillator();
    const gain = this.context.createGain();
    const now = this.context.currentTime;

    oscillator.type = 'triangle';
    oscillator.frequency.setValueAtTime(320 + index * 22, now);
    oscillator.frequency.exponentialRampToValueAtTime(680 + index * 24, now + 0.12);
    gain.gain.setValueAtTime(0.0001, now);
    gain.gain.exponentialRampToValueAtTime(0.08, now + 0.02);
    gain.gain.exponentialRampToValueAtTime(0.0001, now + 0.18);
    oscillator.connect(gain).connect(this.context.destination);
    oscillator.start(now);
    oscillator.stop(now + 0.2);
  }

  dispose(): void {
    // A gesture after this point must not open a new context.
    this.stopWaitingForGesture();
    void this.context?.close();
    this.context = null;
  }

  private stopWaitingForGesture(): void {
    window.removeEventListener('pointerdown', this.unlock);
    window.removeEventListener('pointerup', this.unlock);
    window.removeEventListener('keydown', this.unlock);
  }
}
