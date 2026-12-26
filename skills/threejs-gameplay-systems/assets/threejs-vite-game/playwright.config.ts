import path from 'node:path';
import { defineConfig, devices } from '@playwright/test';

// Started directly, the tests would read files that may change during the run.
const project = process.env.GAME_TEST_PROJECT;
if (!project || !import.meta.dirname.includes('.test-copy-')) {
  throw new Error('Start the browser tests with: npm test -- <test files and Playwright options>');
}

export default defineConfig({
  testDir: './tests',
  // In the project, because the copy is removed after the run.
  outputDir: path.join(project, 'test-results'),
  // One worker: parallel headless WebGL contexts contend for the GPU, and the
  // frame-time collapse makes game time drift from wall time, flaking timed
  // gameplay phases and screenshot baselines.
  workers: 1,
  timeout: 30_000,
  expect: {
    timeout: 5_000,
  },
  use: {
    baseURL: 'http://127.0.0.1:5189',
    trace: 'retain-on-failure',
    screenshot: 'only-on-failure',
  },
  webServer: {
    command: 'npm run dev -- --port 5189',
    url: 'http://127.0.0.1:5189',
    // A server that is already running serves other files than this copy.
    reuseExistingServer: false,
    timeout: 60_000,
  },
  projects: [
    {
      name: 'desktop-chrome',
      use: {
        ...devices['Desktop Chrome'],
        // devices['Desktop Chrome'] sets no channel, so Playwright launches the
        // bundled headless shell, which has no GPU backend and falls back to
        // SwiftShader (CPU) — roughly 4x slower raster and meaningless FPS.
        // The full Chromium build renders headless on the real GPU.
        channel: 'chromium',
        viewport: { width: 1280, height: 720 },
      },
    },
    {
      // iPhone viewport, DPR and touch on the same GPU-backed Chromium as the
      // inspector. devices['iPhone 13'] alone selects WebKit, which needs its
      // own browser download and renders headless without the GPU. Confirm
      // Safari-specific behavior on a real device.
      name: 'mobile-chrome',
      use: {
        ...devices['iPhone 13'],
        defaultBrowserType: 'chromium',
        channel: 'chromium',
      },
    },
  ],
});
