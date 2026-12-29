/* Source line metrics, parsed with Node's bundled Acorn. Node 24; no dependency installation. */
'use strict';
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const root = path.resolve(__dirname, '..');
const source = process.binding('natives')['internal/deps/acorn/acorn/dist/acorn'];
if (!source) throw new Error('This Node version has no bundled Acorn; use Node 24.');
const parser = { exports: {} };
vm.runInNewContext(source, { module: parser, exports: parser.exports });
const functions = [];
const files = [];
function visit(node, parent, file) {
  if (!node || typeof node !== 'object') return;
  if (/^(FunctionDeclaration|FunctionExpression|ArrowFunctionExpression)$/.test(node.type)) {
    const name = node.id?.name || (parent?.type === 'VariableDeclarator' ? parent.id?.name : null)
      || (parent?.type === 'Property' ? parent.key?.name || parent.key?.value : null)
      || (parent?.type === 'MethodDefinition' ? parent.key?.name : null) || '(anonymous callback)';
    functions.push({ file, name, startLine: node.loc.start.line, endLine: node.loc.end.line,
      lines: node.loc.end.line - node.loc.start.line + 1 });
  }
  for (const [key, value] of Object.entries(node)) {
    if (key === 'loc' || key === 'start' || key === 'end') continue;
    if (Array.isArray(value)) value.forEach(child => visit(child, node, file));
    else if (value && typeof value === 'object') visit(value, node, file);
  }
}
function inspect(directory) {
  for (const entry of fs.readdirSync(directory, { withFileTypes: true })) {
    const absolute = path.join(directory, entry.name);
    if (entry.isDirectory()) { inspect(absolute); continue; }
    const file = path.relative(root, absolute).replaceAll('\\', '/');
    const content = fs.readFileSync(absolute, 'utf8').replace(/^\uFEFF/, '');
    const lines = content.replace(/\r\n/g, '\n').replace(/\n$/, '').split('\n').length;
    files.push({ file, lines, bytes: fs.statSync(absolute).size });
    if (/\.m?js$/.test(entry.name)) {
      const ast = parser.exports.parse(content, { ecmaVersion: 'latest', sourceType: 'script', locations: true });
      visit(ast, null, file);
    }
  }
}
inspect(path.join(root, 'dist'));
functions.sort((a, b) => b.lines - a.lines);
files.sort((a, b) => b.lines - a.lines);
const result = { measuredAt: new Date().toISOString(), scope: 'Shipping application files in dist/',
  convention: 'Physical source lines inclusive of declaration, braces, comments and blank lines. Trailing newline does not add an extra line. Function expressions and arrow functions included; parsed via Acorn AST.',
  longestFunction: functions[0] || null, longestFile: files[0] || null,
  functionCount: functions.length, topFunctions: functions.slice(0, 10), files };
fs.writeFileSync(path.join(root, 'docs', 'code-metrics.json'), JSON.stringify(result, null, 2) + '\n');
console.log(JSON.stringify(result, null, 2));
