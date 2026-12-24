import GUI from 'lil-gui';
import type { RelayData } from '../rules/relay';
import type { GameView } from '../view/GameView';

export class DebugTools {
  private gui: GUI | null = null;

  constructor(rules: RelayData, view: GameView['tuning']) {
    if (!import.meta.env.DEV || !new URLSearchParams(window.location.search).has('debug')) return;

    this.gui = new GUI({ title: 'Game tuning' });
    this.gui.domElement.dataset.gameKeys = 'ui';
    this.gui.add(rules, 'speed', 2, 14, 0.1);
    this.gui.add(rules, 'dashMultiplier', 1, 3, 0.05);
    this.gui.add(rules, 'acceleration', 4, 22, 0.1);
    this.gui.add(view, 'cameraLag', 0.02, 0.8, 0.01);
    this.gui.add(view, 'maxDpr', 1, 2, 0.25);
    this.gui.add(view, 'exposure', 0.6, 1.8, 0.01);
  }

  setHidden(hidden: boolean): void {
    if (!this.gui) return;
    if (hidden) this.gui.hide();
    else this.gui.show();
  }

  dispose(): void {
    this.gui?.destroy();
    this.gui = null;
  }
}
