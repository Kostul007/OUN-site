import {readFileSync} from 'node:fs';
import {test} from 'node:test';
import assert from 'node:assert/strict';
const html=readFileSync('index.html','utf8');
test('front page offers comparison and one stats section',()=>{
  assert.match(html,/id="порівняння"/);
  assert.match(html,/<section id="разом"[\s\S]+?<div id="панель"[\s\S]+?<\/section>/);
  assert.doesNotMatch(html,/Чотири клани|200 місць|SUPAR STAR KING/);
});
test('single three-clan registry and fallback feeds',()=>{
  const roster=JSON.parse(readFileSync('clans.json','utf8'));
  assert.deepEqual(roster.map(c=>c.tag),['#2LQ0J8PYQ','#2QYPGQ8VU','#2CPQ8CYV2']);
  const script=readFileSync('site.js','utf8');
  assert.match(script,/readJson\('clans.json'/);
  assert.match(script,/50 \* clans\.length/);
  assert.match(script,/stats\.json/);
  assert.match(script,/panel\.json/);
});

