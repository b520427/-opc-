root.addEventListener('click',ev=>{
  const external=ev.target.closest('a[data-trial]');
  if(external){recordTrial(external.dataset.trial);return}
  const node=ev.target.closest('button[data-act]');
  if(!node||!root.contains(node)||node.disabled||node.closest('[inert]')||filterPanel.contains(node)&&panelPhase==='closing')return;
  const id=node.dataset.id;
  if(socialAction(node.dataset.act,id)||searchAction(node.dataset.act,id)||studioAction(node.dataset.act,id))return;
  switch(node.dataset.act){
    case 'compose-menu':planetCompose.show(node);return;
    case 'home-mode':planetInteraction.choose(id,node);reflectNavigation();return;
    case 'home-rank':homeRank=id;render();return;
    case 'home-days':homeDays=id==='30'?30:7;render();return;
    case 'showcase-home':jumpTab(0);return;
    case 'showcase-forum':forumTab='community';feedMode='全部';jumpTab(2);return;
    case 'home-discussion':
      forumTab='community';feedMode='全部';
      if(getPost(id))go('thread',id);else jumpTab(2);
      return;
    case 'home-clear-filters':Object.assign(homeFilters,{college:'',type:'',task:''});render();return;
    case 'profile-plaza':jumpTab(1);return;
    case 'desk-mode':deskMode=id;render();[...body.querySelectorAll('[data-act=desk-mode]')].find(b=>b.dataset.id===id)?.focus();return;
    case 'mine-shelf':go('shelf',id);return;
    case 'shelf-tab':if(curr().page==='shelf'){curr().id=id;render();body.querySelector(`.com-shelf-tab[data-id="${id}"]`)?.focus({preventScroll:true});}else go('shelf',id);return;
    case 'save-work':updateSave(node,id);return;
    case 'edit-work':if(getP(id)?.author==='me')go('edit-work',id);return;
    case 'like':toggleLike(node,id);saveWorkspace();return;
  }
  if(node.dataset.act==='cycle'){advanceFeature(Number(id));return}
  if(node.dataset.act==='quick-type'){const f=filtersInUse();applyDirectoryFilters(f.college,f.type===id?'':id,f.task);const picked=[...body.querySelectorAll('[data-act=quick-type]')].find(b=>b.dataset.id===node.dataset.id);picked?.focus({preventScroll:true});return}
  handleAction(node.dataset.act,node.dataset.id||'',node);
});

root.addEventListener('submit',ev=>{
  const f=ev.target;
  if(!f.matches('form[data-form]'))return;
  ev.preventDefault();
  if(f.dataset.submitting==='true')return;
  f.dataset.submitting='true';
  const v=Object.fromEntries([...new FormData(f)].map(([k,val])=>[k,String(val).trim()]));
  const r=curr(), key=routeKey(), kind=f.dataset.form;
  try{
    if(accountForm(kind,v))return;
    switch(kind){
      case 'guidance':case 'feedback':saveStudioForm(kind,v);return;
      case 'filters':commitFilters(f);return;
      case 'search':runSearch(v.q);return;
      case 'ask':askText=v.q;replyFresh=true;render();return;
      case 'forum-post':case 'forum-reply':
        if(!v.text||(kind==='forum-post'&&!v.title)){err(kind==='forum-post'?'请填写标题和正文。':'请写下回复。');return}
        formDrafts.delete(key);forumSubmit(kind,v);saveWorkspace();confirmation(kind==='forum-post'?'帖子已保存到本机':'回复已保存到本机');return;
      case 'review':
        if(!rating||!v.text){err('请选择分数并写下评价。');return}
        mineReviews[r.id]={id:'me',text:v.text,n:rating};formDrafts.delete(key);saveWorkspace();back();confirmation('评价已保存到本机');return;
      case 'message':
        if(!v.text){err('请输入私信内容。');return}
        if(!appendChatMessages(r.id,[{kind:'text',text:v.text}])){
          err('保存失败，本机存储空间不足或不可用。草稿仍保留，请稍后重试。');return;
        }
        formDrafts.delete(key);planetMessages.collapseTools();render();confirmation('私信已保存到本机，未发送给对方');return;
      case 'profile':
        if(!v.name){err('请填写昵称。');return}
        Object.assign(me,{name:v.name,initial:Array.from(v.name)[0],school:v.college,bio:v.bio});formDrafts.delete(key);saveWorkspace();back();confirmation('资料已保存到本机');return;
      case 'cert':
        if(!v.org||!v.unit){err('请填写机构和部门或学院。');return}
        authStates[r.id]=v.org+' · '+v.unit;saveWorkspace();render();confirmation('认证申请预览已保存');return;
      case 'publish':case 'edit-work':{
        if(!v.title||!v.short||!v.desc){err('请补全作品信息。');return}
        if(f.dataset.coverPending==='true'){err('封面正在处理，请稍候再提交。');return}
        const prior=kind==='edit-work'?getP(r.id):null;
        if(kind==='edit-work' && prior?.author!=='me')return;
        const url=safeWorkUrl(v.url);
        if(v.url&&!url){err('请填写有效的 HTTPS 地址。');return}
        if(!url){err('请填写作品的 HTTPS 体验或下载地址。');return}
        if(!types.includes(v.type)||!co.includes(v.college)){err('请选择有效的类型和学院。');return}
        const extra=publicationData(v,prior);
        if(!extra)return;
        if(!extra.coverData){err('请先上传作品封面。');f.querySelector('[name=upload]')?.focus();return;}
        const fields={...extra,title:v.title,art:prior?.art || 'field',short:v.short,type:v.type,college:v.college,desc:v.desc,delivery:url&&v.type==='安卓应用'?'android':'web',url};
        if(kind==='edit-work'){
          const before={...prior};
          Object.assign(prior,fields);
          if(!saveWorkspace()){
            for(const name of Object.keys(fields))delete prior[name];
            Object.assign(prior,before);
            err('保存失败，本机存储空间不足或不可用。填写内容和封面仍保留，请稍后重试。');return;
          }
          coverDrafts.delete(key);formDrafts.delete(key);flushCreationDrafts();back();confirmation('作品修改已保存');return;
        }
        const now=new Date(),id='work-'+now.getTime().toString(36)+'-'+(++seq).toString(36),date=[now.getFullYear(),String(now.getMonth()+1).padStart(2,'0'),String(now.getDate()).padStart(2,'0')].join('-');
        works.unshift({...fields,id,tags:[],heat:0,rise:0,reuse:0,last:false,count:0,base:0,date,author:'me'});
        if(!saveWorkspace()){works.splice(works.findIndex(p=>p.id===id),1);err('保存失败，本机存储空间不足或不可用。填写内容和封面仍保留，请稍后重试。');return;}
        coverDrafts.delete(key);formDrafts.delete(key);flushCreationDrafts();routes[active][routes[active].length-1]={page:'detail',id};render();confirmation('作品已发布到本机');return;
      }
    }
  }finally{delete f.dataset.submitting}
});

track.insertAdjacentHTML('beforeend',dockSlots.map(i=>i===null?`<button type="button" class="dockbtn dock-publish" data-act="compose-menu" aria-label="选择发布内容" aria-haspopup="dialog" aria-controls="planet-compose-sheet" aria-expanded="false"><i>${ic('plus',23)}</i></button>`:`<button type="button" class="dockbtn" data-act="tab" data-id="${i}" data-route="${pages[i]}" aria-label="${['首页','作品广场','社区论坛','个人中心'][i]}">${dockGlyph(i)}<span>${navnames[i]}</span></button>`).join(''));
featureIndex();
planetInstall();
restoreWorkspace();
sanitizeChatMessages();
prepareWorkDeepLink();
prepareBrowserNavigation();
dockMotion.install();
root.addEventListener('keydown',ev=>{
  if(ev.isComposing||ev.keyCode===229)return;
  if(ev.key==='Escape'&&(filterPanel.open||routes[active].length>1)){ev.preventDefault();back();return}
  if(ev.target.matches('.dockbtn')&&['ArrowLeft','ArrowRight','Home','End'].includes(ev.key)){ev.preventDefault();const buttons=[...track.querySelectorAll('.dockbtn')],index=buttons.indexOf(ev.target),size=buttons.length;const slot=ev.key==='Home'?0:ev.key==='End'?size-1:(index+(ev.key==='ArrowRight'?1:-1)+size)%size;buttons[slot].focus();if(dockSlots[slot]!==null)changeTab(dockSlots[slot])}
});
render();
planetPrepareInitialView();
finishWorkDeepLink();


