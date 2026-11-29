// Shared helpers for the one-command scripts (no extra packages needed).
import { spawn, spawnSync } from 'node:child_process';
import { existsSync, readFileSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

export const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
export const BACKEND = path.join(ROOT, 'backend');
export const FRONTEND = path.join(ROOT, 'frontend');
const isWindows = process.platform === 'win32';

/** Python from backend/.venv if it exists, otherwise the system Python. */
export function python() {
  const venv = path.join(BACKEND, '.venv', isWindows ? 'Scripts/python.exe' : 'bin/python');
  if (existsSync(venv)) return venv;
  console.warn('⚠️  backend/.venv not found – using the system Python. See README "Quick start" to create it.');
  return isWindows ? 'python' : 'python3';
}

export const npm = isWindows ? 'npm.cmd' : 'npm';

export function checkSetup({ needFrontendModules = true } = {}) {
  const problems = [];
  const envFile = path.join(BACKEND, '.env');
  if (!existsSync(envFile)) problems.push('backend/.env is missing → copy backend/.env.example to backend/.env and fill it in');
  else {
    const debug = readFileSync(envFile, 'utf8').match(/^\s*DEBUG\s*=\s*(\S*)/m)?.[1]?.toLowerCase();
    if (!['true', '1', 'yes', 'on'].includes(debug)) {
      console.warn('⚠️  backend/.env has DEBUG=' + (debug || '(not set)') + '. On your own computer use DEBUG=True,');
      console.warn('   otherwise Django forces https and does not serve uploaded photos.\n');
    }
  }
  if (needFrontendModules && !existsSync(path.join(FRONTEND, 'node_modules'))) problems.push('frontend packages missing → run: cd frontend && npm install');
  if (problems.length) {
    console.error('\n❌ Setup needed first:\n  - ' + problems.join('\n  - ') + '\n');
    process.exit(1);
  }
}

const colors = { api: '\x1b[35m', web: '\x1b[36m', build: '\x1b[33m', test: '\x1b[32m' };

/** The React dev server, started directly with Node (not through npm) so it can be stopped cleanly. */
export const viteCommand = [process.execPath, path.join(FRONTEND, 'node_modules', 'vite', 'bin', 'vite.js')];

/**
 * Stop a process *and everything it started* (Django's runserver starts a second
 * process for auto-reload; without this it could keep port 8000 busy).
 */
export function stopTree(child) {
  if (!child || child.exitCode !== null) return;
  try {
    if (isWindows) spawnSync('taskkill', ['/pid', String(child.pid), '/T', '/F'], { stdio: 'ignore' });
    else process.kill(-child.pid, 'SIGTERM'); // the whole process group
  } catch {
    child.kill();
  }
}

/** Start a process, prefixing each output line with a coloured label. */
export function run(label, command, args, cwd) {
  const child = spawn(command, args, {
    cwd,
    env: process.env,
    shell: isWindows && command.endsWith('.cmd'),
    detached: !isWindows, // own process group on Mac/Linux, so stopTree() can stop all of it
  });
  const tag = `${colors[label] || ''}[${label}]\x1b[0m `;
  const pipe = (stream, out) => {
    let buffer = '';
    stream.on('data', (chunk) => {
      buffer += chunk.toString();
      const lines = buffer.split(/\r?\n/);
      buffer = lines.pop();
      lines.forEach((line) => out.write(tag + line + '\n'));
    });
    stream.on('end', () => buffer && out.write(tag + buffer + '\n'));
  };
  pipe(child.stdout, process.stdout);
  pipe(child.stderr, process.stderr);
  return child;
}

/** Run a command to completion; resolves with its exit code. */
export function runToEnd(label, command, args, cwd) {
  return new Promise((resolve) => {
    const child = run(label, command, args, cwd);
    child.on('error', (err) => {
      console.error(`[${label}] could not start ${command}: ${err.message}`);
      resolve(1);
    });
    child.on('exit', (code) => resolve(code ?? 1));
  });
}

/**
 * Before starting: apply any new database migrations. If PostgreSQL can't be
 * reached, explain how to fix it instead of showing a long traceback.
 */
export function prepareDatabase() {
  console.log('🗄️  Checking the database and applying any new migrations…');
  const result = spawnSync(python(), ['manage.py', 'migrate', '--noinput'], { cwd: BACKEND, encoding: 'utf8' });
  const output = `${result.stdout || ''}${result.stderr || ''}`;
  if (result.status === 0) {
    const applied = output.split('\n').filter((l) => l.includes('Applying')).length;
    console.log(applied ? `   ✅ Applied ${applied} migration(s).` : '   ✅ Database is up to date.');
    return;
  }
  let hint = 'Read the error above.';
  if (/Connection refused|could not connect|connection failed|is the server running/i.test(output)) {
    hint = 'PostgreSQL is not running. Start it (Windows: Services → postgresql → Start; Mac: brew services start postgresql@16; Linux: sudo service postgresql start).';
  } else if (/password authentication failed|role .* does not exist/i.test(output)) {
    hint = 'The username/password in DATABASE_URL (backend/.env) is wrong.';
  } else if (/database .* does not exist/i.test(output)) {
    hint = 'The database in DATABASE_URL does not exist yet. Create it: CREATE DATABASE campus_connect OWNER campus;';
  } else if (/No module named/i.test(output)) {
    hint = 'Python packages are missing. Run: cd backend && pip install -r requirements.txt (with .venv activated).';
  }
  console.error(output.split('\n').slice(-6).join('\n'));
  console.error(`\n❌ Could not prepare the database.\n   ${hint}\n`);
  process.exit(1);
}
