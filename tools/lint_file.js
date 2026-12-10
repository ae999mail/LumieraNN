// Lint one PHP file (any path) with php-parser.
const fs = require("fs");
const path = require("path");
const initEngine = require("./node_modules/php-parser");

const file = process.argv[2];
if (!file) {
  console.log("usage: node tools/lint_file.js <path/to/file.php>");
  process.exit(1);
}

const engine = new initEngine({
  parser: { extractDoc: false, php7: true, suppressErrors: false },
  ast: { withPositions: false },
});

try {
  engine.parseCode(fs.readFileSync(file, "utf8"), file);
  console.log("OK: " + path.basename(file));
} catch (err) {
  console.log("FAIL: " + err.message);
  process.exit(1);
}
