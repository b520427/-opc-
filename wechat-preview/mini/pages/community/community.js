const store=require('../../data/workspace');
Page({data:{kinds:['全部','观点评价','比赛组队'],kind:'全部',rows:[]},onShow(){this.refresh(this.data.kind);},choose(e){this.refresh(e.currentTarget.dataset.kind);},refresh(kind){const s=store.read();this.setData({kind,rows:s.posts.filter(p=>kind==='全部'||p.kind===kind).map(p=>Object.assign({},p,{work:store.get(p.ref,s)||null}))});}});
