import path from 'node:path';
import { defineConfig, searchForWorkspaceRoot, type Plugin } from 'vite';

// Set by scripts/run-tests.mjs, which starts Vite in a copy. Packages and private .env files stay in the project.
const project = process.env.GAME_TEST_PROJECT;

// Vite may empty this folder first, and a tested build must stay with its run.
const keepBuildWithRun: Plugin = {
  name: 'keep-build-with-run',
  apply: 'build',
  configResolved({ root, build }) {
    const output = path.relative(path.resolve(import.meta.dirname, '..'), path.resolve(root, build.outDir));
    if (!output || output.split(path.sep)[0] === '..' || path.isAbsolute(output)) {
      throw new Error(`build.outDir leads out of the test run: ${build.outDir}. Use a folder inside the project.`);
    }
  },
};

export default defineConfig({
  envDir: project,
  plugins: project ? [keepBuildWithRun] : [],
  server: {
    fs: project ? { allow: [searchForWorkspaceRoot(process.cwd()), path.join(project, 'node_modules')] } : {},
    host: '127.0.0.1',
    port: 5188,
    strictPort: true,
    // Each test run is a copy of the project. A server in that copy must not react to later edits.
    watch: project ? null : { ignored: ['**/.test-runs/**'] },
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
