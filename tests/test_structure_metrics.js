'use strict';
const assert=require('node:assert/strict');
const M=require('../lib/policylens_v6/structure-metrics.js');
const near=(a,b)=>assert.ok(Math.abs(a-b)<1e-10,a+' != '+b);
const list=(a,b)=>Array.from({length:a+b},(_,i)=>({cat:i<a?'A01':'B01'}));
const uniform=M.profile(list(5,5),['A','B']);
assert.equal(uniform.eligible,true);near(uniform.hhi,.5);near(uniform.entropy,Math.log(2));near(uniform.normalized,1);
const concentrated=M.profile(list(10,0),['A','B']);
near(concentrated.hhi,1);near(concentrated.normalized,0);
assert.equal(M.profile(list(4,5),['A','B']).eligible,false);
assert.equal(M.profile(list(10,0),['A','B'],.79).eligible,false);
assert.equal(M.profile([...list(10,0),{cat:''},{cat:''}],['A','B']).eligible,false);
assert.equal(M.profile(list(10,0),['A']).eligible,false);
near(M.cosine([1,0],[0,1]),0);near(M.cosine([1,1],[.5,.5]),1);assert.equal(M.cosine([0,0],[1,0]),null);
near(M.change([.7,.3],[.2,.8]),.5);
const xs=[[.95,.05],[.9,.1],[.1,.9],[.05,.95]].map((shares,i)=>({g:String(i),shares}));
assert.deepEqual(M.cluster(xs,2).map(c=>c.map(x=>x.g)),[['0','1'],['2','3']]);
const fs=require('fs'),vm=require('vm');
const sandbox={window:{}};vm.runInNewContext(fs.readFileSync(require.resolve('../lib/policylens_v6/network.js'),'utf8'),sandbox);
const net=sandbox.window.PL_BUILD_NETWORK({
 A:[{id:'a1',step:'1',title:'root',url:'https://example.org/a',relation:'start'},{id:'a2',previous:'a1',step:'2',title:'A',url:'',relation:'explicit_or_approval'},{id:'a3',previous:'a2',step:'3',title:'unknown',relation:'unverified'}],
 B:[{id:'b1',step:'1',title:'root',url:'https://example.org/a',relation:'start'},{id:'b2',previous:'b1',step:'2',title:'B',url:'',relation:'related_noncausal'}]});
assert.equal(net.nodes.length,4);assert.equal(net.edges.length,2);assert.ok(net.edges.every(e=>e.relation!=='unverified'));assert.equal(net.nodes[0].provinces.length,2);
console.log('Structure metrics and curated network assertions passed.');
