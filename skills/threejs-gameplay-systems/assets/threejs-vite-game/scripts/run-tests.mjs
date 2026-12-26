#!/usr/bin/env node
// Runs Playwright inside a copy of the project, so that edits during a run
// cannot change the game, the tests or their settings. Takes Playwright's own
// files and options.
import { spawn } from 'node:child_process';
import { existsSync } from 'node:fs';
import { cp, mkdir, mkdtemp, readdir, rm, stat } from 'node:fs/promises';
import { createRequire } from 'node:module';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { parseArgs } from 'node:util';

const project = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const skipped = new Set(['.git', 'artifacts', 'dist', 'node_modules', 'playwright-report', 'test-results']);
// The .env files may hold secrets. vite.config.ts reads them from the project.
const isPrivate = (file) => path.basename(file).toLowerCase().startsWith('.env');
const args = process.argv.slice(2);
const { values } = parseArgs({ args, strict: false, options: { output: { type: 'string' } } });
const results = path.resolve(project, values.output || 'test-results');
// Playwright empties this folder before the run.
const fromResults = path.relative(results, project);
if (fromResults.split(path.sep)[0] !== '..' && !path.isAbsolute(fromResults)) {
  throw new Error(`--output would delete the project: ${results}`);
}

// Git ignores the copy, so Playwright would find no changed test and report success.
if (args.some((arg) => arg.startsWith('--only-changed'))) {
  throw new Error('--only-changed cannot see changes from inside the copy. Name the test files instead.');
}

let child;
let interrupted = false;
// The terminal sends Ctrl+C to Playwright too. Wait until it has stopped its server, then clean up.
process.on('SIGINT', () => { interrupted = true; });
process.on('SIGTERM', () => {
  interrupted = true;
  child?.kill('SIGINT');
});

function runPlaywright(cwd) {
  const cli = createRequire(import.meta.url).resolve('@playwright/test/cli');
  // A full path into the project means the same file in the copy. Results go straight to the project.
  // Windows accepts either slash and ignores case.
  const parts = project.split(path.sep).map((part) => part.replace(/[$()*+.?[\]^{|}]/g, '\\$&'));
  const folder = new RegExp(parts.join('[\\\\/]'), process.platform === 'win32' ? 'i' : '');
  const copied = args.map((arg) => arg.replace(folder, () => cwd.split(path.sep).join('/')));
  child = spawn(process.execPath, [cli, 'test', ...copied, '--output', results], {
    cwd,
    stdio: 'inherit',
    env: {
      PLAYWRIGHT_HTML_OUTPUT_DIR: path.join(project, 'playwright-report'),
      ...process.env,
      GAME_TEST_PROJECT: project,
    },
  });
  return new Promise((resolve, reject) => {
    child.on('error', reject);
    child.on('exit', (code) => resolve(code ?? 1));
  });
}

const modifiedTime = (file) => stat(file).then((info) => info.mtimeMs, () => undefined);

async function modifiedTimes(folder) {
  const times = new Map();
  for (const name of await readdir(folder, { recursive: true })) {
    if (name.split(path.sep)[0] === 'node_modules') continue;
    const info = await stat(path.join(folder, name));
    if (info.isFile()) times.set(name, info.mtimeMs);
  }
  return times;
}

const started = Date.now();
const artifacts = path.join(project, 'artifacts');
await mkdir(artifacts, { recursive: true });
// Inside the project, imports still find its node_modules. Vite's dependency scan skips dot folders.
const copy = await mkdtemp(path.join(artifacts, '.test-copy-'));
try {
  // Not cpSync: on Windows, Node 22 can crash on it when the path has non-ASCII characters.
  for (const name of await readdir(project)) {
    if (interrupted || skipped.has(name)) continue;
    await cp(path.join(project, name), path.join(copy, name), {
      recursive: true,
      dereference: true,
      filter: (source) => !isPrivate(source),
    });
  }
  const before = await modifiedTimes(copy);
  const originals = new Map();
  for (const name of before.keys()) originals.set(name, await modifiedTime(path.join(project, name)));
  process.exitCode = interrupted ? 130 : await runPlaywright(copy);

  // A release check builds in the copy. Leave the build that was tested, without older files.
  if (existsSync(path.join(copy, 'dist', 'index.html'))) await rm(path.join(project, 'dist'), { recursive: true, force: true });
  // Bring back what the run wrote, such as screenshot baselines.
  for (const [name, time] of await modifiedTimes(copy)) {
    if (before.get(name) === time || isPrivate(name)) continue;
    let target = path.join(project, name);
    const current = await modifiedTime(target);
    if (originals.has(name) ? current !== originals.get(name) : current >= started) {
      target = path.join(results, 'not-copied-back', name);
      console.error(`${name} changed in the project during the run. The version from the run is in ${target}`);
    }
    await cp(path.join(copy, name), target);
  }
} finally {
  // Windows can hold files for a moment after the server has stopped.
  await rm(copy, { recursive: true, force: true, maxRetries: 10, retryDelay: 100 });
}
