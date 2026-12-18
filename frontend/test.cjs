const babel = require('@babel/core');
try {
  babel.transformFileSync('src/App.jsx', { presets: ['@babel/preset-react'] });
  console.log('Babel parse OK');
} catch (e) {
  console.error(e.message);
}
