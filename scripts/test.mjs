// npm test  →  backend tests (Django, PostgreSQL) + frontend unit tests (Vitest), one after the other.
import { BACKEND, FRONTEND, checkSetup, npm, python, runToEnd } from './common.mjs';

checkSetup();
console.log('\n🧪 Backend tests (python manage.py test)…\n');
const backend = await runToEnd('test', python(), ['manage.py', 'test', '--noinput'], BACKEND);
console.log('\n🧪 Frontend unit tests (vitest)…\n');
const frontend = await runToEnd('test', npm, ['test'], FRONTEND);

console.log('\n──────── Summary ────────');
console.log(`Backend:  ${backend === 0 ? '✅ passed' : '❌ failed'}`);
console.log(`Frontend: ${frontend === 0 ? '✅ passed' : '❌ failed'}`);
console.log('Browser tests: npm run test:e2e (needs npm run dev running in another terminal)');
process.exit(backend || frontend ? 1 : 0);
