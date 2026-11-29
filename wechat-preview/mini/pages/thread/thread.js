const store=require('../../data/workspace');
Page({data:{post:null,ref:null,kinds:['观点评价','比赛组队'],kind:0,title:'',body:'',reply:'',error:''},
  onLoad(o){this.id=o.id;const s=store.read(),post=s.posts.find(p=>p.id===o.id)||null;this.setData({post,missing:!!o.id&&!post,ref:store.get(post?post.ref:o.ref,s)||null});},
  change(e){const k=e.currentTarget.dataset.field;this.setData({[k]:k==='kind'?Number(e.detail.value):e.detail.value,error:''});},
  send(){const d=this.data;
    if(this.id){const text=d.reply.trim();if(!text){this.setData({error:'请先写下回复。'});return;}
      if(store.update(s=>{s.posts.find(p=>p.id===this.id).replies.push({id:store.uid('reply'),author:s.name,body:text});})){this.onLoad({id:this.id});this.setData({reply:''});}
    }else{if(!d.title.trim()||!d.body.trim()){this.setData({error:'请填写标题与正文。'});return;}const id=store.uid('post');if(store.update(s=>{s.posts.unshift({id,title:d.title.trim(),body:d.body.trim(),kind:d.kinds[d.kind],ref:d.ref?d.ref.id:'',author:s.name,replies:[]});}))wx.redirectTo({url:'/pages/thread/thread?id='+id});}
  }
});
