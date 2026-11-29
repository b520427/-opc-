const store=require('../../data/workspace');
const catalog=require('../../data/works');
const fields=[['title','作品名称',48],['short','一句话介绍',90],['desc','作品介绍',800],['version','版本号',18],['change','本版改动',120],['task','用途',24],['url','HTTPS 体验链接',320],['sample','脱敏输入样例',400],['expected','预期输出',400],['source','模型或素材来源',150],['license','复用许可',100],['limits','已知限制',200]].map(([key,label,limit])=>({key,label,limit,long:['desc','sample','expected'].includes(key)}));
Page({data:{fields,draft:{},types:store.types,colleges:store.colleges,covers:catalog.map(w=>w.title),cover:0,type:0,college:0,consent:false,error:'',editing:false},
  onLoad(o){const p=o.id?store.get(o.id):null;if(o.id&&(!p||p.author!=='me')){this.setData({missing:true});return;}this.id=o.id;this.setData({draft:Object.assign({version:'1.0',license:'仅供校内试用'},p||{}),cover:p?Math.max(0,catalog.findIndex(w=>w.art===p.art)):0,type:p?store.types.indexOf(p.type):0,college:p?store.colleges.indexOf(p.college):0,consent:!!(p&&p.exportAllowed),editing:!!p});},
  input(e){this.setData({['draft.'+e.currentTarget.dataset.key]:e.detail.value,error:''});},
  pick(e){this.setData({[e.currentTarget.dataset.key]:Number(e.detail.value)});},
  consent(e){this.setData({consent:e.detail.value});},
  save(){if(this.busy||this.data.missing)return;const d=this.data,form={};fields.forEach(f=>{form[f.key]=String(d.draft[f.key]||'').trim();});
    let error='';if(!form.title||!form.short||!form.desc)error='请填写名称、简介与作品介绍。';else if(!/^\d+(\.\d+){0,2}$/.test(form.version))error='请填写有效版本号，例如 1.1。';else if(form.url&&!/^https:\/\/[^\s/@?#]+(?:[/?#][^\s]*)?$/i.test(form.url))error='请填写有效的 HTTPS 地址。';else if(!form.url&&(!form.sample||!form.expected))error='请提供体验链接，或填写输入样例和预期输出。';
    const state=store.read(),prior=this.id?store.get(this.id,state):null;if(this.id&&(!prior||prior.author!=='me'))error='未找到可编辑的作品。';const releases=prior?(prior.releases||[]).slice():[];
    if(prior&&form.version!==prior.version&&releases.some(r=>r.version===form.version))error='这个版本号已经使用。';if(error){this.setData({error});return;}
    const date=store.day(),entry={version:form.version,date,change:form.change||'登记当前版本'};
    if(prior&&form.version===prior.version&&releases.length)releases[0]=Object.assign({},entry,{date:releases[0].date});else releases.unshift(entry);
    const plate=catalog[d.cover],id=this.id||store.uid('work'),type=d.types[d.type];const work=Object.assign({heat:0,rise:0,reuse:0,count:0,base:0,tags:[],author:'me',date},prior||{},form,{id,releases,change:entry.change,art:plate.art,cover:plate.cover,displayDate:(prior?prior.date:date).slice(5).replace('-','.'),college:d.colleges[d.college],type,delivery:form.url&&type==='安卓应用'?'android':'web',exportAllowed:d.consent,license:form.license||'仅供校内试用',authorName:state.name});
    this.busy=true;if(!store.update(s=>{s.own=[work].concat(s.own.filter(w=>w.id!==id));})){this.busy=false;return;}
    if(prior)wx.navigateBack();else wx.redirectTo({url:'/pages/detail/detail?id='+id});
  }
});
