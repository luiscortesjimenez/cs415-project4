// Optional: rebuild the single HTML frontend after editing web/*. No JS solver.
import { readFile, writeFile } from 'node:fs/promises';
const root = new URL('../', import.meta.url);
const read = name => readFile(new URL(name, root), 'utf8');
const [html, css, data, pools, app] = await Promise.all(['index.html', 'styles.css', 'data.js', 'large-pools.js', 'app.js'].map(read));
const script = data.replaceAll('export const ', 'const ') + '\n' + pools.replaceAll('export const ', 'const ') + '\n' + app.replace(/^import .*;\n/gm, '');
const output = html
  .replace('<link rel="stylesheet" href="styles.css">', `<style>\n${css}\n</style>`)
  .replace('<script type="module" src="app.js"></script>', '')
  .replace('</body>', `<script>\n${script.replaceAll('</script', '<\\/script')}\n</script>\n</body>`);
await writeFile(new URL('dungeon-pal.html', root), output);
console.log('Built dungeon-pal.html. Run python3 web/server.py to use the Python solver.');
