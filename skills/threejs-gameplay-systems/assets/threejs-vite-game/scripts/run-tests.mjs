#!/usr/bin/env node
// Runs Playwright inside a copy of the project, so that edits during a run
// cannot change the game, the tests or their settings. Takes Playwright's own
// files and options. With --build it builds the game in the copy first.
import { spawn } from 'node:child_process';
import { existsSync } from 'node:fs';
import { cp, mkdtemp, readdir, rm, stat } from 'node:fs/promises';
import { createRequire } from 'node:module';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { isDeepStrictEqual, parseArgs } from 'node:util';

const project = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
// The folder that `npm run build` fills, as a path from the project folder. A release check replaces it.
const dist = 'dist';
const fromProject = path.relative(project, path.resolve(project, dist));
if (!fromProject || fromProject.split(path.sep)[0] === '..' || path.isAbsolute(fromProject)) {
  throw new Error(`\`dist\` in scripts/run-tests.mjs must name a folder inside the project: ${dist}`);
}
const keptApart = path.join(project, 'test-results', 'not-copied-back');
const skipped = new Set(['.git', 'artifacts', dist, 'node_modules', 'playwright-report', 'test-results']);
// The .env files may hold secrets. vite.config.ts reads them from the project.
const isPrivate = (file) => path.basename(file).toLowerCase().startsWith('.env');
const args = process.argv.slice(2).filter((arg) => arg !== '--build');
const build = args.length < process.argv.length - 2;
const { values } = parseArgs({ args, strict: false, options: { output: { type: 'string' } } });
// A folder given here belongs to the project. Otherwise playwright.config.ts decides.
const output = values.output && path.resolve(project, values.output);
if (output) {
  // Playwright empties this folder before the run.
  const fromOutput = path.relative(output, project);
  if (fromOutput.split(path.sep)[0] !== '..' && !path.isAbsolute(fromOutput)) {
    throw new Error(`--output would delete the project: ${output}`);
  }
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

function run(command, options) {
  child = spawn(...command, {
    stdio: 'inherit',
    ...options,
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

function runPlaywright(cwd) {
  const cli = createRequire(import.meta.url).resolve('@playwright/test/cli');
  // A full path into the project means the same file in the copy.
  // Windows accepts either slash and ignores case.
  const parts = project.split(path.sep).map((part) => part.replace(/[$()*+.?[\]^{|}]/g, '\\$&'));
  const folder = new RegExp(parts.join('[\\\\/]'), process.platform === 'win32' ? 'i' : '');
  const copied = args.map((arg) => arg.replace(folder, () => cwd.split(path.sep).join('/')));
  return run([process.execPath, [cli, 'test', ...copied, ...(output ? ['--output', output] : [])]], { cwd });
}

const modifiedTime = (file) => stat(file).then((info) => info.mtimeMs, () => undefined);

async function modifiedTimes(folder) {
  const times = new Map();
  // Another build may remove files, or the whole folder, at any moment.
  const gone = (error) => {
    if (error.code !== 'ENOENT') throw error;
  };
  for (const name of await readdir(folder, { recursive: true }).catch(gone) ?? []) {
    if (name.split(path.sep)[0] === 'node_modules') continue;
    const info = await stat(path.join(folder, name)).catch(gone);
    if (!info || info.isFile()) times.set(name, info?.mtimeMs);
  }
  return times;
}

function keepApart(name) {
  const target = path.join(keptApart, name);
  console.error(`${name} changed in the project during the run. The version from the run is in ${target}`);
  return target;
}

const started = Date.now();
const distBefore = await modifiedTimes(path.join(project, dist));
const originals = new Map();
// Inside the project, imports still find its node_modules. Beside the output folders, no cleanup of
// Playwright reaches the copy. Vite's dependency scan skips dot folders.
const copy = await mkdtemp(path.join(project, '.test-copy-'));
try {
  // Not cpSync: on Windows, Node 22 can crash on it when the path has non-ASCII characters.
  for (const name of await readdir(project)) {
    if (interrupted || skipped.has(name) || name.startsWith('.test-copy')) continue;
    await cp(path.join(project, name), path.join(copy, name), {
      recursive: true,
      dereference: true,
      filter: async (source) => {
        if (isPrivate(source)) return false;
        // Noted before the file is copied, so that every later edit shows.
        originals.set(path.relative(project, source), await modifiedTime(source));
        return true;
      },
    });
  }
  let code = 0;
  if (build && !interrupted) {
    // Without input, Windows cannot stop at "Terminate batch job (Y/N)?" after Ctrl+C.
    code = await run(['npm run build'], { cwd: copy, shell: true, stdio: ['ignore', 'inherit', 'inherit'] });
  }
  const before = await modifiedTimes(copy);
  if (code === 0 && !interrupted) code = await runPlaywright(copy);
  if (interrupted) code = 130;
  process.exitCode = code;

  // A build that passed replaces the one from before the run.
  if (build && code === 0) {
    const built = path.join(copy, dist);
    if (existsSync(built)) {
      const current = path.join(project, dist);
      const target = isDeepStrictEqual(await modifiedTimes(current), distBefore) ? current : keepApart(dist);
      await rm(target, { recursive: true, force: true });
      await cp(built, target, { recursive: true });
    } else {
      console.error(`The build that passed is not in ${dist}/, so it was not copied. Set \`dist\` in scripts/run-tests.mjs.`);
    }
  }
  // Bring back what the tests wrote, such as screenshot baselines.
  for (const [name, time] of await modifiedTimes(copy)) {
    if (before.get(name) === time || isPrivate(name)) continue;
    const current = await modifiedTime(path.join(project, name));
    const edited = originals.has(name) ? current !== originals.get(name) : current >= started;
    await cp(path.join(copy, name), edited ? keepApart(name) : path.join(project, name));
  }
} finally {
  // Windows can hold files for a moment after the server has stopped.
  await rm(copy, { recursive: true, force: true, maxRetries: 10, retryDelay: 100 });
}
