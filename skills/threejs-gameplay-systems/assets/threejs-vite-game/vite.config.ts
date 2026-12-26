import path from 'node:path';
import { defineConfig, searchForWorkspaceRoot } from 'vite';

// Set by scripts/run-tests.mjs, which starts Vite in a copy. Packages and private .env files stay in the project.
const project = process.env.GAME_TEST_PROJECT;

export default defineConfig({
  envDir: project,
  server: {
    fs: project ? { allow: [searchForWorkspaceRoot(process.cwd()), path.join(project, 'node_modules')] } : {},
    host: '127.0.0.1',
    port: 5188,
    strictPort: true,
    // Each test run makes a copy of the project. A server in that copy must not react to later edits.
    watch: project ? null : { ignored: ['**/.test-copy-*/**', '**/.test-runs/**'] },
  },
  preview: {
    host: '127.0.0.1',
    port: 4188,
    strictPort: true,
  },
  build: {
    sourcemap: true,
    chunkSizeWarningLimit: 900,
  },
});
