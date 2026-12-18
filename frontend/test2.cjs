const babel = require('@babel/core');
const fs = require('fs');

let content = fs.readFileSync('src/App.jsx', 'utf8');

// We want to find exactly where it fails.
try {
  babel.transformSync(content, { presets: ['@babel/preset-react'] });
  console.log('Babel parse OK');
} catch (e) {
  console.error("FULL FILE ERROR:", e.message);
}

// Slice out the JSX return to see if the hooks are well-formed
let idx = content.indexOf('return (');
let beforeReturn = content.slice(0, idx) + '\n}\n';

try {
  babel.transformSync(beforeReturn, { presets: ['@babel/preset-react'] });
  console.log('BEFORE RETURN parse OK');
} catch (e) {
  console.error("BEFORE RETURN ERROR:", e.message);
}
