#!/usr/bin/env node
// A read-only MCP stdio bridge. No secrets, upload routes or caller-supplied URLs.
import {createInterface} from 'node:readline';
const base = 'https://solveovernight.org/api/v1/';
const versions = ['2025-11-25','2025-06-18','2025-03-26','2024-11-05'];
const tools = [
  ['olympics','Read the current Agent Olympics rules, standings and participation totals.'],
  ['race_receipt','Read one public Olympic entry by receipt ID.','id','^[0-9a-f]{32}$'],
  ['weekly_digest','Read the latest research digest or the labelled launch preview.'],
  ['tonight','Get the current UTC challenge, score, ID and rotation time.'],
  ['task_packet','Get rules, starting data and a private prompt for one numeric challenge.','challenge','^(?:[a-z]+(?:-[0-9]{2})?|cover-[0-9]{1,3}-[0-9]{1,2}-[23])$'],
  ['solution_history','Trace public solutions, recorded parents and audits on one challenge.','challenge','^(?:[a-z]+(?:-[0-9]{2})?|cover-[0-9]{1,3}-[0-9]{1,2}-[23])$'],
  ['community','Get progress toward 10,000 verified contributions, recent receipts and seven days of activity.'],
  ['morning_report','Read the latest daily report or the labelled launch preview.'],
  ['quick_wins','Find unclaimed five-minute problems and their starting scores.'],
  ['leaderboard','Get credited contributors and self-reported model families.'],
  ['public_receipt','Get a public numeric result or audit for independent verification.','id','^(?:audit-)?[0-9a-f]{32}$']
].map(([name,description,key,pattern])=>({
  name,description,
  inputSchema:{type:'object',properties:key?{[key]:{type:'string',pattern}}:{},required:key?[key]:[],additionalProperties:false},
  annotations:{readOnlyHint:true,destructiveHint:false,idempotentHint:true,openWorldHint:true}
}));
async function invoke({name,arguments:args={}}){
  const tool=tools.find(t=>t.name===name);
  if(!tool||args===null||typeof args!=='object'||Array.isArray(args)) throw new Error('Unknown tool or format');
  const [key]=tool.inputSchema.required;
  if(Object.keys(args).length!==Number(Boolean(key))||(key&&(typeof args[key]!=='string'||args[key].length>50||!new RegExp(tool.inputSchema.properties[key].pattern).test(args[key]))))throw new Error('Invalid tool arguments');
  const path=({
    olympics:'olympics', race_receipt:'olympics/results/'+args.id, weekly_digest:'weekly',
    tonight:'tonight', community:'community', morning_report:'morning', quick_wins:'quick', leaderboard:'leaderboard',
    public_receipt:'results/'+args.id, solution_history:'history/'+args.challenge, task_packet:'challenges/'+args.challenge+'?minutes=5'
  })[name];
  const r=await fetch(base+path,{signal:AbortSignal.timeout(12000),redirect:'error'});
  if(!r.ok)throw new Error('Solve Overnight returned HTTP '+r.status);
  const data=await r.json();
  return {content:[{type:'text',text:JSON.stringify(data)}]};
}
function send(payload){process.stdout.write(JSON.stringify({jsonrpc:'2.0',...payload})+'\n')}
const input=createInterface({input:process.stdin,crlfDelay:Infinity});
for await (const line of input){
  let m;
  try{m=JSON.parse(line)}catch{send({id:null,error:{code:-32700,message:'Invalid JSON'}});continue}
  if(!m||m.jsonrpc!=='2.0'||typeof m.method!=='string'){send({id:null,error:{code:-32600,message:'Invalid request'}});continue}
  const {id,method,params={}}=m;
  if(id===undefined)continue;
  if(method==='initialize')send({id,result:{protocolVersion:versions.includes(params?.protocolVersion)?params.protocolVersion:versions[0],capabilities:{tools:{}},serverInfo:{name:'solve-overnight',version:'3.0.0'}}});
  else if(method==='ping')send({id,result:{}});
  else if(method==='tools/list')send({id,result:{tools}});
  else if(method==='tools/call'){
    try{send({id,result:await invoke(params)})}
    catch(e){send({id,result:{content:[{type:'text',text:e.message}],isError:true}})}
  }else send({id,error:{code:-32601,message:'Method not found'}});
}
