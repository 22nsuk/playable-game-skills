export class Hud {
  private readonly scoreValue = this.getElement('#score-value');
  private readonly targetValue = this.getElement('#target-value');
  private readonly timerValue = this.getElement('#timer-value');
  private readonly statusLine = this.getElement('#status-line');
  private readonly graphicsNotice = this.getElement('#graphics-notice');

  setTarget(target: number): void {
    this.setText(this.targetValue, String(target));
  }

  showGraphicsLost(lost: boolean): void {
    this.graphicsNotice.hidden = !lost;
  }

  update(score: number, target: number, elapsed: number, complete: boolean): void {
    this.setText(this.scoreValue, String(score));
    this.setText(this.targetValue, String(target));
    const minutes = Math.floor(elapsed / 60).toString().padStart(2, '0');
    const seconds = Math.floor(elapsed % 60).toString().padStart(2, '0');
    this.setText(this.timerValue, `${minutes}:${seconds}`);
    this.setText(this.statusLine, complete ? 'Relay grid online' : 'Collect relays');
  }

  flashPickup(reducedMotion = false): void {
    this.statusLine.animate(
      [
        { transform: 'translateY(0)', borderLeftColor: '#f5ba49' },
        { transform: reducedMotion ? 'translateY(0)' : 'translateY(-3px)', borderLeftColor: '#48baa7' },
        { transform: 'translateY(0)', borderLeftColor: '#f5ba49' },
      ],
      { duration: 220, easing: 'ease-out' },
    );
  }

  // update() runs every frame. Writing only on change keeps the status live
  // region to real announcements and avoids rebuilding text nodes per frame.
  private setText(element: HTMLElement, value: string): void {
    if (element.textContent !== value) element.textContent = value;
  }

  private getElement(selector: string): HTMLElement {
    const element = document.querySelector<HTMLElement>(selector);
    if (!element) throw new Error(`Missing HUD element: ${selector}`);
    return element;
  }
}
