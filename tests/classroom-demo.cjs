const assert = require('node:assert/strict');
const vm = require('node:vm');
const fs = require('node:fs');

const source = fs.readFileSync('public/serein-demo.js', 'utf8');
function load(search) {
  const context = { URLSearchParams, location: { search }, window: {} };
  vm.runInNewContext(source, context);
  return context.window.sereinDemo;
}

assert.equal(load(''), undefined);
const demo = load('?demo=1');
assert.match(demo.advance('Hi', false).text, /original classroom JPEG/);
assert.match(demo.advance('', true).text, /Classroom scenario/);
assert.match(demo.advance('₹1,500', false).text, /2 of 4/);
assert.match(demo.advance('No preference', false).text, /3 of 4/);
assert.match(demo.advance('No', false).text, /4 of 4/);
assert.match(demo.pacing(false)[2][0], /saved 236 ml offers/);
const result = demo.advance('No', false);
assert.match(result.text, /236 ml/);
assert.match(result.text, /2% salicylic acid/);
assert.match(result.text, /Niacinamide.*Ceramides/);
assert.match(result.text, /Nykaa · ₹1,104/);
assert.match(result.text, /Tira · ₹1,125/);
assert.match(result.text, /₹21 cheaper/);
assert.match(result.text, /Prices exclude delivery/);
assert.equal(result.sources.length, 4);
demo.reset();
assert.match(demo.advance('Hi', false).text, /original classroom JPEG/);
console.log('PASS classroom scenario steps, saved price, sources and reset');
