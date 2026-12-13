// npm start  →  build the React app, then run everything from ONE server: http://localhost:8000
import { BACKEND, FRONTEND, checkSetup, npm, prepareDatabase, python, run, runToEnd, stopTree } from './common.mjs';

checkSetup();
prepareDatabase();
console.log('\n📦 Building the React app (frontend/dist)…\n');
const built = await runToEnd('build', npm, ['run', 'build'], FRONTEND);
if (built !== 0) {
  console.error('\n❌ Frontend build failed – see the errors above.');
  process.exit(built);
}

console.log('\n🚀 Starting Campus Connect on one server…');
console.log('   App:          http://localhost:8000');
console.log('   API docs:     http://localhost:8000/api/docs/');
console.log('   Django admin: http://localhost:8000/admin/');
console.log('   Press Ctrl+C to stop.\n');

// Links in emails (verify email, reset password) must open this one-server address.
process.env.FRONTEND_URL ||= 'http://localhost:8000';
const server = run('api', python(), ['manage.py', 'runserver', '8000'], BACKEND);
server.on('exit', (code) => process.exit(code ?? 0));
const stop = () => {
  stopTree(server);
  setTimeout(() => process.exit(0), 300);
};
process.on('SIGINT', stop);
process.on('SIGTERM', stop);
