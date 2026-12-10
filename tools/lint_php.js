const fs = require('fs');
const path = require('path');
const PhpParser = require('php-parser');

const root = process.argv[2] || path.join(__dirname, '..', 'build');
const engine = new PhpParser({
  parser: { extractDoc: false },
  ast: { withPositions: true },
});

function walk(dir, out) {
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) {
      walk(full, out);
    } else if (entry.name.endsWith('.php')) {
      out.push(full);
    }
  }
  return out;
}

const files = walk(root, []);
let failed = 0;

for (const file of files) {
  try {
    engine.parseCode(fs.readFileSync(file, 'utf8'), file);
    console.log('OK   ' + path.relative(root, file));
  } catch (error) {
    failed += 1;
    console.error('FAIL ' + path.relative(root, file));
    console.error('     ' + error.message);
  }
}

console.log(`\n${files.length} files, ${failed} failed`);
process.exit(failed ? 1 : 0);
