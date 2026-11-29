const store=require('../../data/workspace');
Page({
  data:{work:null,feedback:[],metrics:{},saved:false},
  onLoad(options){this.workId=options.id;},
  onShow(){const s=store.read(),work=store.get(this.workId,s);this.setData({work:work||null,metrics:work?store.metrics(work,s,7):{},saved:s.saved.includes(this.workId),feedback:s.feedback.filter(f=>f.work===this.workId).reverse()});},
  save(){if(store.update(s=>{s.saved=s.saved.includes(this.workId)?s.saved.filter(id=>id!==this.workId):s.saved.concat(this.workId);}))this.onShow();},
  mentor(){const id=this.workId;if(store.update(s=>{if(!s.guidance[id])s.guidance[id]={note:'',due:'',stage:'待指导'};}))wx.navigateTo({url:'/pages/mentor/mentor?id='+id});}
});
