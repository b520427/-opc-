const store=require('../../data/workspace');
const defaults={college:0,type:0,task:0,order:0,period:0,query:''};
Page({
  data:Object.assign({orders:['人气榜','上升榜','最新发布'],periods:['近 7 天','近 30 天'],results:[]},defaults),
  onShow(){this.apply({});},
  apply(patch){
    const state=store.read(), all=store.works(state), fields={colleges:['全部学院'].concat(store.colleges),types:['全部类型'].concat(store.types),tasks:['全部用途'].concat([...new Set(all.map(w=>w.task).filter(Boolean))])};
    const s=Object.assign({},this.data,fields,patch), days=s.period?30:7, words=s.query.trim().toLowerCase().split(/\s+/);
    const results=all.filter(w=>(!s.college||w.college===s.colleges[s.college])&&(!s.type||w.type===s.types[s.type])&&(!s.task||w.task===s.tasks[s.task])&&(!s.order||s.order!==1||(days===7?w.comparable:w.monthComparable))&&words.every(t=>[w.title,w.college,w.type,w.task,w.authorName,w.desc].concat(w.tags||[]).join(' ').toLowerCase().includes(t))).map(w=>Object.assign({},w,store.metrics(w,state,days)));
    results.sort((a,b)=>s.order===2?b.date.localeCompare(a.date)||b.id.localeCompare(a.id):(s.order===1?b.growth-a.growth:0)||b.users-a.users||b.repeat-a.repeat);
    this.setData(Object.assign({},fields,patch,{results}));
  },search(e){this.apply({query:e.detail.value});},choose(e){this.apply({[e.currentTarget.dataset.field]:Number(e.detail.value)});},reset(){this.apply(defaults);}
});
