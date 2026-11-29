// npm run dev  →  Django API (:8000) + React dev server with live reload (:5173), one terminal.
import { BACKEND, FRONTEND, checkSetup, prepareDatabase, python, run, stopTree, viteCommand } from './common.mjs';

checkSetup();
prepareDatabase();
console.log('\n🚀 Starting Campus Connect (development)…');
console.log('   App:        http://localhost:5173');
console.log('   API docs:   http://localhost:8000/api/docs/');
console.log('   Django admin: http://localhost:8000/admin/');
console.log('   Press Ctrl+C to stop both.\n');

const children = [
  run('api', python(), ['manage.py', 'runserver', '8000'], BACKEND),
  run('web', viteCommand[0], [viteCommand[1], '--port', '5173', '--strictPort'], FRONTEND),
];

let stopping = false;
const stopAll = (code = 0) => {
  if (stopping) return;
  stopping = true;
  children.forEach(stopTree);
  setTimeout(() => process.exit(code), 300);
};
children.forEach((c) =>
  c.on('exit', (code) => {
    if (!stopping) {
      console.error(`\nOne server stopped (exit code ${code}). Stopping the other one too.`);
      stopAll(code ?? 1);
    }
  })
);
process.on('SIGINT', () => stopAll(0));
process.on('SIGTERM', () => stopAll(0));
