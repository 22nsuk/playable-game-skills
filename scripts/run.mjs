import { execFileSync, spawnSync } from 'node:child_process';
import { dirname, resolve } from 'node:path';

const [tool, ...args] = process.argv.slice(2);
const windows = process.platform === 'win32';
const python = process.env.PYTHON || (windows ? 'python' : 'python3');
if (windows && tool === 'bash') {
  // System32's bash.exe launches WSL rather than Git Bash.
  const git = execFileSync('where.exe', ['git.exe'], { encoding: 'utf8' }).split(/\r?\n/)[0];
  process.env.PATH = `${resolve(dirname(git), '../bin')};${process.env.PATH}`;
}
const result = spawnSync(tool === 'python' ? python : tool, args, {
  stdio: 'inherit', env: { ...process.env, PYTHON: python },
});
if (result.error) throw result.error;
process.exitCode = result.status ?? 1;
