import { access, cp, mkdir, rm } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import path from 'node:path';

const root = fileURLToPath(new URL('../', import.meta.url));
const source = path.join(root, 'src');
const output = path.join(root, 'dist');

await access(path.join(source, 'index.html'));
await access(path.join(source, 'styles.css'));
await access(path.join(source, 'script.js'));
await access(path.join(source, 'assets'));

// dist is disposable output; all editable files live in src/.
await rm(output, { recursive: true, force: true });
await mkdir(output, { recursive: true });

for (const name of ['index.html', 'styles.css', 'script.js', 'assets']) {
  await cp(path.join(source, name), path.join(output, name), { recursive: true });
}

console.log(`Built static site into ${output}`);
