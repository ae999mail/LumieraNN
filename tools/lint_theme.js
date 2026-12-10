// Lint every PHP file under the lumiera theme directory.
const fs = require("fs");
const path = require("path");
const initEngine = require("./node_modules/php-parser");

const root = path.resolve(__dirname, "..", "build", "wp-content", "themes", "lumiera");

function walk(dir, acc = []) {
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const p = path.join(dir, entry.name);
    if (entry.isDirectory()) walk(p, acc);
    else if (entry.name.endsWith(".php")) acc.push(p);
  }
  return acc;
}

const engine = new initEngine({
  parser: { extractDoc: false, php7: true, suppressErrors: false },
  ast: { withPositions: false },
});

let failures = 0;
const files = walk(root);
for (const file of files) {
  const code = fs.readFileSync(file, "utf8");
  try {
    engine.parseCode(code, file);
  } catch (err) {
    failures++;
    const rel = path.relative(root, file);
    console.log(`FAIL ${rel}: ${err.message}`);
  }
}

console.log(failures === 0 ? `OK: all PHP parsed (${files.length} files)` : `FAILURES: ${failures}`);
process.exit(failures === 0 ? 0 : 1);
