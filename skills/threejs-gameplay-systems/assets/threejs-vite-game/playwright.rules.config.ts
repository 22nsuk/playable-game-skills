import { defineConfig } from '@playwright/test';

// Plain TypeScript checks: no web server and no browser.
export default defineConfig({
  testDir: './tests',
  testMatch: '**/rules.ts',
  // Each run empties its output folder. Keep the browser evidence next to it.
  outputDir: './test-results/rules',
});
