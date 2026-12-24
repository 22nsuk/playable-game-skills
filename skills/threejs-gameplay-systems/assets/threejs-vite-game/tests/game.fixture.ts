import '../src/styles.css';
import { Game } from '../src/game/Game';

declare global {
  interface Window {
    game: Game;
  }
}

// The whole game, reachable from tests. src/main.ts keeps it to itself.
window.game = new Game(document.querySelector<HTMLCanvasElement>('#game-canvas')!);
window.game.start();
