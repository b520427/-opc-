const store=require('../../data/workspace');
const documentFor=require('../../data/card');
Page({
  data:{id:'',work:null,rows:[],stages:store.stages,stage:0,note:'',due:'',error:''},
  onLoad(options){this.setData({id:options.id||''});},
  onShow(){const state=store.read(),id=this.data.id,work=store.get(id,state),record=state.guidance[id];
    if(id&&work&&record){this.setData({work,stage:store.stages.indexOf(record.stage),note:record.note,due:record.due,error:''});return;}
    this.setData({id:'',work:null,rows:Object.keys(state.guidance).reverse().map(k=>Object.assign({},store.get(k,state),state.guidance[k]))});
  },
  change(e){const field=e.currentTarget.dataset.field;this.setData({[field]:field==='stage'?Number(e.detail.value):e.detail.value,error:''});},
  save(){const d=this.data,stage=store.stages[d.stage];if(!d.note.trim()||(stage==='待复测'&&!d.due)){this.setData({error:'请填写指导意见，并为待复测作品选择日期。'});return;}
    if(store.update(s=>{s.guidance[d.id]={note:d.note.trim(),due:d.due,stage};}))store.notice('指导记录已保存');},
  remove(){if(store.update(s=>{delete s.guidance[this.data.id];}))wx.navigateBack();},
  exportCard(){const state=store.read(),work=store.get(this.data.id,state),record=state.guidance[this.data.id];
    if(!work||!record||!work.exportAllowed){this.onShow();store.notice('需要作者授权导出');return;}
    const feedback=state.feedback.filter(f=>f.work===work.id).slice(-2).reverse(),filePath=wx.env.USER_DATA_PATH+'/'+work.id+'-校内项目卡.docx';
    wx.getFileSystemManager().writeFile({filePath,data:documentFor(work,record,feedback),success(){wx.openDocument({filePath,fileType:'docx',showMenu:true,fail(){store.notice('此设备无法打开 Word 项目卡');}});},fail(){store.notice('文档保存失败，请检查存储空间');}});
  }
});
