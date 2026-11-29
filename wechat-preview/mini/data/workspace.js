const catalog = require('./works');
const key = 'jianz.mini.studio.v1';
const kinds = ['试用成功','发现问题','复测通过','复测仍有问题'];
const stages = ['待指导','待复测','已复测'];
const types = ['智能体','网页','工作流','Skill','安卓应用'];
const colleges = ['地球科学学院','信息工程学院','艺术学院','管理学院','宝石与材料学院'];
const topics = [
  {id:'camp',title:'地质实习组想交换一份野外记录样例',kind:'比赛组队',author:'林澈',body:'周末要进野外实习了。有没有组愿意交换两份脱敏笔记，一起对照岩性空栏的处理？',ref:'field',replies:[]},
  {id:'card',title:'阅读卡怎样保留摘录出处？',kind:'观点评价',author:'周南',body:'整理小组读书笔记时想把出处与原文保存在一起，大家如何复核？',ref:'index',replies:[]}
];
function read() {
  const stored = wx.getStorageSync(key) || {};
  return Object.assign({own:[], saved:[], recent:[], feedback:[], guidance:{}, posts:topics, name:'小满'},stored);
}
function update(change) {
  try { const state = read(); change(state); wx.setStorageSync(key,state); return true; }
  catch (error) { wx.showToast({title:'保存失败，请检查本机存储空间',icon:'none'}); return false; }
}
function works(state) { return state.own.concat(catalog).map(w => w.author === 'me' ? Object.assign({},w,{authorName:state.name}) : w); }
function get(id,state = read()) { return works(state).find(w => w.id === id); }
function day(time = Date.now()) { const d = new Date(time); return [d.getFullYear(),d.getMonth()+1,d.getDate()].map((n,i)=>i && n<10?'0'+n:n).join('-'); }
function uid(prefix) { return prefix+'-'+Date.now().toString(36)+'-'+Math.random().toString(36).slice(2,9); }
function metrics(w,state,days) {
  const base = days === 30 ? w.period30 || {} : {users:w.heat,repeat:w.reuse,previous:w.heat-w.rise};
  const now = new Date(); now.setHours(0,0,0,0);
  const start = new Date(now), previous = new Date(now);
  start.setDate(start.getDate()-days+1); previous.setDate(previous.getDate()-days*2+1);
  const dates = new Set(); let prior = false;
  state.feedback.filter(f=>f.work===w.id && w.author!=='me').forEach(f=>{
    if (f.time>=start.getTime()) dates.add(day(f.time)); else if(f.time>=previous.getTime()) prior=true;
  });
  const users=(base.users||0)+Number(dates.size>0);
  return {users,repeat:(base.repeat||0)+Number(dates.size>1),growth:users-(base.previous||0)-Number(prior)};
}
function sample(id,input) {
  switch(id) {
    case 'field': return '观察描述：'+input+'\n岩性：待核实\n记录方式：保留原文';
    case 'poster': return '社团招新海报\n'+input+'\n版式：双色横排';
    case 'index': { const parts=input.split(/[｜|]/);return '题名：'+parts.shift()+'\n摘录：'+(parts.join('｜')||'待补充'); }
    case 'bench': return '对照项目：'+input+'\n观察栏：纹理 / 边界 / 备注';
    case 'grid': return '待确认的小组时段：'+input;
    default: return '';
  }
}
function visit(state,id) { state.recent=[id].concat(state.recent.filter(v=>v!==id)).slice(0,30); }
function notice(title) { wx.showToast({title,icon:'none'}); }
module.exports={read,update,works,get,day,uid,kinds,stages,types,colleges,metrics,sample,visit,notice};
