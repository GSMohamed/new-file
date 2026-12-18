const babel = require('@babel/core');
const fs = require('fs');

let content = fs.readFileSync('src/App.jsx', 'utf8');
let lines = content.split('\n');

for (let i = 100; i < lines.length; i += 100) {
  let partial = lines.slice(0, i).join('\n') + '\n}'.repeat(10); // Add enough closing brackets
  try {
    babel.transformSync(partial, { presets: ['@babel/preset-react'] });
    console.log(`Line ${i}: OK`);
  } catch (e) {
    console.log(`Line ${i}: ERROR`, e.message.split('\n')[0]);
  }
}
