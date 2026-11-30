import test from 'node:test';import assert from 'node:assert/strict';import fs from 'node:fs';import {evaluate} from '../static/engine.js';
const ui=JSON.parse(fs.readFileSync(new URL('../demo.json',import.meta.url))).ui;
test('pension default',()=>{const vals=Object.fromEntries(ui.controls.map(c=>[c.id,c.default]));assert.deepEqual(ui.metrics.map(m=>Math.round(evaluate(m.expr,vals))),[3600,8400,90000,210000]);});
test('reactive inputs',()=>{assert.equal(evaluate(ui.metrics[0].expr,{amount:10000,rate:20}),2000);});
test('reject unsafe and invalid expressions',()=>{for(const expr of [{ref:'constructor'},{op:'eval',args:[1,2]},{op:'div',args:[1,0]}])assert.throws(()=>evaluate(expr,{}));});
