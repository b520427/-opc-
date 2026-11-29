const store=require('../../data/workspace');
Page({
  data:{work:null,showForm:false,kinds:store.kinds,kind:0,input:'',actual:'',expected:'',output:'',error:''},
  onLoad(options){const work=store.get(options.id);if(!work)return;this.setData({work,input:work.sample||'',expected:work.expected||'',showForm:options.mode==='feedback'});},
  input(e){this.setData({[e.currentTarget.dataset.field]:e.detail.value,error:''});},
  choose(e){this.setData({kind:Number(e.detail.value)});},
  run(){const {work,input}=this.data;if(!input.trim()){this.setData({error:'请先填写输入样例。'});return;}const output=store.sample(work.id,input.trim());if(store.update(s=>store.visit(s,work.id)))this.setData({output,actual:output,runInput:input.trim(),error:''});},
  feedback(){this.setData({showForm:true,input:this.data.output?this.data.runInput:this.data.input});},
  copyLink(){wx.setClipboardData({data:this.data.work.url});},
  submit(){const d=this.data;if(!d.input.trim()||!d.actual.trim()){this.setData({error:'请填写输入或步骤，以及实际结果。'});return;}
    if(store.update(s=>{s.feedback.push({id:store.uid('feedback'),work:d.work.id,version:d.work.version,kind:d.kinds[d.kind],input:d.input.trim(),actual:d.actual.trim(),expected:d.expected.trim(),time:Date.now(),date:store.day()});store.visit(s,d.work.id);})){
      const path='/pages/detail/detail?id='+d.work.id;const stack=getCurrentPages(),parent=stack[stack.length-2];
      if(parent && parent.route==='pages/detail/detail' && parent.workId===d.work.id)wx.navigateBack();else wx.redirectTo({url:path});store.notice('已保存版本反馈');
    }
  }
});
