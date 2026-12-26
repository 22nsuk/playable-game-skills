#!/usr/bin/env node
// Serves a copy of the project for the tests, so that edits during a run neither reload the page nor mix versions.
import { cp, mkdir, readdir, rm } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { createServer } from 'vite';

const project = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
// Inside the project, imports still find its node_modules. Vite's dependency scan skips dot folders.
const copy = path.join(project, 'artifacts', '.test-copy');
const skipped = new Set(['.git', 'artifacts', 'dist', 'node_modules', 'test-results']);

await rm(copy, { recursive: true, force: true });
await mkdir(copy, { recursive: true });
// Not cpSync: on Windows, Node 22 can crash on it when the path has non-ASCII characters.
for (const name of await readdir(project)) {
  if (skipped.has(name)) continue;
  await cp(path.join(project, name), path.join(copy, name), {
    recursive: true,
    dereference: true,
    // Private settings stay where they are; `envDir` reads them from the project.
    filter: (source) => !path.basename(source).startsWith('.env'),
  });
}

const server = await createServer({
  root: copy,
  envDir: project,
  server: {
    host: '127.0.0.1',
    port: Number(process.argv[2]),
    strictPort: true,
    hmr: false,
    watch: null,
    fs: { allow: [project] },
  },
});
await server.listen();
