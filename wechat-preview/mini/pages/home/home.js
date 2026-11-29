const store=require('../../data/workspace');
Page({
  data:{featured:null,others:[],at:0,total:0},
  onShow(){this.refresh(this.data.at);},
  refresh(at){const all=store.works(store.read());this.setData({at,featured:all[at],others:all.filter((_,i)=>i!==at),total:all.length});},
  next(){this.refresh((this.data.at+1)%this.data.total);}
});
