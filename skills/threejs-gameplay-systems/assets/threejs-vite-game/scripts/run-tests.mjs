#!/usr/bin/env node
// Runs Playwright inside a copy of the project, so that edits during a run
// cannot change the game, the tests or their settings. Takes Playwright's own
// files and options. With --build it builds the game in the copy first.
//
// The project itself is never written to. Everything the run wrote, such as
// the build, the results and new baselines, goes to a new folder in .test-runs.
import { spawn } from 'node:child_process';
import { copyFile, cp, mkdir, mkdtemp, readdir, rm, stat } from 'node:fs/promises';
import { createRequire } from 'node:module';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { parseArgs } from 'node:util';

const project = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const runs = path.join(project, '.test-runs');
const leftOut = new Set(['.git', '.test-runs', 'artifacts', 'dist', 'node_modules', 'playwright-report', 'test-results']);
// The .env files may hold secrets. vite.config.ts reads them from the project.
const isPrivate = (file) => path.basename(file).toLowerCase().startsWith('.env');
const args = process.argv.slice(2).filter((arg) => arg !== '--build');
const build = args.length < process.argv.length - 2;

const cli = createRequire(import.meta.url).resolve('@playwright/test/cli');

// The copy has neither Git's view of the changes nor the previous results. Playwright would run no
// test for the first option and every test for the second, without saying so.
if (args.some((arg) => arg.startsWith('--only-changed') || arg === '--last-failed')) {
  throw new Error('--only-changed and --last-failed do not work in the copy. Name the test files instead.');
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
    env: { ...process.env, GAME_TEST_PROJECT: project },
  });
  return new Promise((resolve, reject) => {
    child.on('error', reject);
    child.on('exit', (code) => resolve(code ?? 1));
  });
}

function playwrightArgs(copy) {
  // A full path into the project means the same file in the copy.
  // Windows accepts either slash and ignores case.
  const parts = project.split(path.sep).map((part) => part.replace(/[$()*+.?[\]^{|}]/g, '\\$&'));
  const folder = new RegExp(parts.join('[\\\\/]'), process.platform === 'win32' ? 'i' : '');
  const copied = args.map((arg) => arg.replace(folder, () => copy.split(path.sep).join('/')));

  const { values } = parseArgs({ args: copied, strict: false, options: { output: { type: 'string' } } });
  if (values.output) {
    const output = path.relative(copy, path.resolve(copy, values.output));
    if (!output || output.split(path.sep)[0] === '..' || path.isAbsolute(output)) {
      throw new Error('Playwright empties the --output folder first, so it must be a folder inside the project.');
    }
  }
  return copied;
}

// Follows links. A file that disappears meanwhile, such as an editor's temporary one, is left out.
async function copyProject(from, to) {
  const gone = (error) => {
    if (error.code !== 'ENOENT') throw error;
  };
  for (const name of await readdir(from).catch(gone) ?? []) {
    if (interrupted) return;
    if (isPrivate(name) || (from === project && (leftOut.has(name) || name.startsWith('.test-copy')))) continue;
    const source = path.join(from, name);
    const target = path.join(to, name);
    const info = await stat(source).catch(gone);
    if (info?.isDirectory()) {
      await mkdir(target);
      await copyProject(source, target);
    } else if (info) await copyFile(source, target).catch(gone);
  }
}

async function filesIn(root, folder = '') {
  const files = new Map();
  for (const entry of await readdir(path.join(root, folder))) {
    const name = path.join(folder, entry);
    if (name === 'node_modules') continue;
    const info = await stat(path.join(root, name), { bigint: true });
    if (info.isDirectory()) for (const inner of await filesIn(root, name)) files.set(...inner);
    // A file that a build copies again can keep its size and time, so note when it was put here too.
    else files.set(name, `${info.ino} ${info.size} ${info.mtimeNs} ${info.ctimeNs}`);
  }
  return files;
}

async function keepWhatWasWritten(copy, before) {
  const written = [...await filesIn(copy)].filter(([name, state]) => before.get(name) !== state && !isPrivate(name));
  if (!written.length) return;
  await mkdir(runs, { recursive: true });
  const kept = await mkdtemp(path.join(runs, `${new Date().toISOString().slice(0, 19).replaceAll(':', '-')}-`));
  for (const [name] of written) await cp(path.join(copy, name), path.join(kept, name));
  console.log(`Everything this run wrote is in ${kept}`);
}

// Inside the project, imports still find its node_modules. Vite's dependency scan skips dot folders.
const temporary = await mkdtemp(path.join(project, '.test-copy-'));
let safeToRemove = true;
try {
  // One level down, so that a setting such as '../site' does not reach the project.
  const copy = path.join(temporary, path.basename(project));
  await mkdir(copy);
  const options = playwrightArgs(copy);
  await copyProject(project, copy);
  const before = await filesIn(copy);

  let code = 0;
  if (build && !interrupted) {
    // Without input, Windows cannot stop at "Terminate batch job (Y/N)?" after Ctrl+C.
    code = await run(['npm run build'], { cwd: copy, shell: true, stdio: ['ignore', 'inherit', 'inherit'] });
  }
  if (code === 0 && !interrupted) {
    code = await run([process.execPath, [cli, 'test', ...options]], { cwd: copy });
  }
  process.exitCode = interrupted ? 130 : code;

  safeToRemove = false;
  await keepWhatWasWritten(copy, before);
  safeToRemove = true;
} finally {
  // Windows can hold files for a moment after the server has stopped.
  if (safeToRemove) await rm(temporary, { recursive: true, force: true, maxRetries: 10, retryDelay: 100 });
  else console.error(`The results could not be moved. They are still in ${temporary}`);
}
