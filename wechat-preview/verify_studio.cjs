// Exercise the actual Page methods against an isolated wx storage and file adapter.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const out = process.argv[2];
const store = require('./mini/data/workspace');
const disk = new Map();
const opened = [];
let notice = '', definition;
global.Page = page => { definition = page; };
global.getCurrentPages = () => [];
global.wx = {
  env:{USER_DATA_PATH:out},
  getStorageSync:key=>structuredClone(disk.get(key)),
  setStorageSync:(key,value)=>disk.set(key,structuredClone(value)),
  showToast:opts=>{ notice = opts.title; },
  navigateTo(){}, navigateBack(){}, redirectTo(){},
  getFileSystemManager:()=>({writeFile(opts){fs.writeFileSync(opts.filePath,Buffer.from(opts.data));opts.success();}}),
  openDocument:opts=>opened.push(opts.filePath)
};
function page(name, options={}) {
  const moduleName = require.resolve('./mini/pages/'+name+'/'+name+'.js');
  delete require.cache[moduleName];
  require(moduleName);
  const instance = Object.assign({}, definition, {data:structuredClone(definition.data)});
  instance.setData = patch => {
    for (const [key,value] of Object.entries(patch)) {
      const parts=key.split('.'); let target=instance.data;
      for (const part of parts.slice(0,-1)) target=target[part];
      target[parts[parts.length-1]]=value;
    }
  };
  instance.onLoad?.(options);
  instance.onShow?.();
  return instance;
}
const change = (value,dataset={})=>({detail:{value},currentTarget:{dataset}});
const publish = page('publish');
for (const [key,value] of Object.entries({title:'地层互测册',short:'样例互测',desc:'课堂样例',sample:'第一版输入',expected:'保留原文',task:'课堂复核'})) publish.input(change(value,{key}));
publish.consent(change(true)); publish.save();
const first = store.read().own[0];
assert.equal(first.title,'地层互测册'); assert.equal(first.exportAllowed,true);
const stale = page('trial',{id:first.id,mode:'feedback'});
const edit = page('publish',{id:first.id});
for (const [key,value] of Object.entries({version:'2.0',sample:'第二版输入',change:'增加缺失提示'})) edit.input(change(value,{key}));
edit.save();
stale.input(change('第一版需补记',{field:'actual'})); stale.submit();
const retest = page('trial',{id:first.id,mode:'feedback'});
retest.choose(change(2)); retest.input(change('岩性 <待核实> & 原文',{field:'actual'})); retest.submit();
const state=store.read();
assert.deepEqual(state.feedback.map(v=>v.version),['1.0','2.0']);
assert.deepEqual(state.feedback.map(v=>v.input),['第一版输入','第二版输入']);
const detail = page('detail',{id:first.id}); detail.save(); detail.mentor();
assert.ok(store.read().saved.includes(first.id));
const mentor=page('mentor',{id:first.id});
mentor.change(change('带回原始记录',{field:'note'})); mentor.change(change(1,{field:'stage'})); mentor.save();
assert.match(mentor.data.error,/日期/);
mentor.change(change('2026-12-06',{field:'due'})); mentor.save(); mentor.exportCard();
assert.equal(opened.length,1); fs.copyFileSync(opened[0],path.join(out,'verified.docx'));
const withdraw=page('publish',{id:first.id}); withdraw.consent(change(false)); withdraw.save();
mentor.exportCard(); assert.equal(opened.length,1); assert.match(notice,/授权/);
const seed=store.get('field'); const before=store.metrics(seed,store.read(),7);
for (let n=0;n<2;n++) { const trial=page('trial',{id:'field'}); trial.run(); assert.match(trial.data.output,/待核实/); trial.feedback(); trial.submit(); }
const after=store.metrics(seed,store.read(),7); assert.equal(after.users,before.users+1);assert.equal(after.repeat,before.repeat);
const plaza=page('plaza'); plaza.choose(change(plaza.data.tasks.indexOf('课堂复核'),{field:'task'})); assert.deepEqual(plaza.data.results.map(w=>w.id),[first.id]);
console.log('PASS mini Page logic: publishing, version-specific feedback, filtering, deduplication, saving, mentor guidance, DOCX export and withdrawal');
