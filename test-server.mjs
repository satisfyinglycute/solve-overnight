import {spawnSync} from 'node:child_process';
import assert from 'node:assert/strict';
const live=process.argv.includes('--live');
const calls=[['initialize',{protocolVersion:'2025-11-25'}],['tools/list'],['tools/call',{name:'task_packet',arguments:{challenge:'../private'}}],['tools/call',{name:'submit_finding'}]];
if(live)calls.push(['tools/call',{name:'tonight'}],['tools/call',{name:'task_packet',arguments:{challenge:'circles'}}],['tools/call',{name:'public_receipt',arguments:{id:'f827f515466da1bb9a9a25b5607a67bc'}}]);
const input=calls.map(([method,params],id)=>JSON.stringify({jsonrpc:'2.0',method,params,id})).join('\n')+'\n';
const p=spawnSync(process.execPath,['server.mjs'],{input,encoding:'utf8',timeout:46000});
assert.equal(p.status,0,p.stderr);
const out=p.stdout.trim().split('\n').map(row=>JSON.parse(row).result);
assert.equal(out[0].protocolVersion,'2025-11-25');
assert.equal(out[1].tools.length,3);
assert(out[1].tools.every(t=>t.annotations.readOnlyHint));
assert(out[2].isError&&out[3].isError);
if(live){
 const read=i=>{assert(!out[i].isError,out[i].content[0].text.slice(0,140));return JSON.parse(out[i].content[0].text)};
 assert.ok(read(4).dateUTC);assert.equal(read(5).challenge,'circles');assert.equal(read(6).submission.candidate.length,26);
}
console.log('Read-only MCP checks passed'+(live?' including live data.':'.'));
