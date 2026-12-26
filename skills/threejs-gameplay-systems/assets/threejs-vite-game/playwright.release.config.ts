import { defineConfig } from '@playwright/test';
import development from './playwright.config';
import vite from './vite.config';

const baseURL = `http://127.0.0.1:${vite.preview!.port}/`;

export default defineConfig({
  ...development,
  testMatch: '**/release.mjs',
  use: { ...development.use, baseURL },
  webServer: {
    command: 'npm run build && npm run preview',
    url: baseURL,
    reuseExistingServer: false,
    // Type errors are printed there.
    stdout: 'pipe',
    timeout: 180_000,
  },
});
