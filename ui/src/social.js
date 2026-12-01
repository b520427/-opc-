const localSession = {signedIn:true, salt:'', verifier:''};
const preferences = {message:true, reply:true, news:false};
const preferenceNames = {message:'私信问询', reply:'评论与回复', news:'作品动态'};
const articleKinds = ['观点评价','比赛组队','经验分享'];
const articleDrafts = new Map(), postLikes = new Set(), opinions = [];
let forumTab = 'community', photoJob = 0, passwordJob = false;
Object.assign(glyph, {
  settings:'<circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 1 1-4 0v-.09a1.65 1.65 0 0 0-1-1.51 1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 1 1 0-4h.09a1.65 1.65 0 0 0 1.51-1 1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33h.08a1.65 1.65 0 0 0 1-1.51V3a2 2 0 1 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82v.08a1.65 1.65 0 0 0 1.51 1H21a2 2 0 1 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1Z"/>',
  photo:'<rect x="3.5" y="5" width="17" height="14" rx="2.5"/><circle cx="9" cy="10" r="1.4"/><path d="m20.5 15.5-4.3-4.3a1.5 1.5 0 0 0-2.1 0l-5.6 5.6"/>',
  ink:'<path d="M16.5 4.5a2.1 2.1 0 0 1 3 3L9 18l-4 1 1-4L16.5 4.5Z"/><path d="m14.5 6.5 3 3"/>'
});

function socialSnapshot() {
  return {social:{session:localSession, preferences, drafts:[...articleDrafts], postLikes:[...postLikes], opinions}};
}
function restoreSocial(snapshot) {
  const s=snapshot.social;
  if (!s || typeof s!=='object') return;
  if (s.session) {
    localSession.signedIn=s.session.signedIn!==false;
    if (/^[0-9a-f]{32}$/.test(s.session.salt) && /^[0-9a-f]{64}$/.test(s.session.verifier)) {
      localSession.salt=s.session.salt; localSession.verifier=s.session.verifier;
    }
  }
  for (const k of Object.keys(preferences)) if (typeof s.preferences?.[k]==='boolean') preferences[k]=s.preferences[k];
  for (const item of Array.isArray(s.drafts)?s.drafts:[]) {
    if (Array.isArray(item) && typeof item[0]==='string' && item[1] && typeof item[1].title==='string')
      articleDrafts.set(item[0],{...item[1],photos:validPhotos(item[1].photos)});
  }
  for (const id of Array.isArray(s.postLikes)?s.postLikes:[]) if (typeof id==='string') postLikes.add(id);
  if (Array.isArray(s.opinions)) opinions.push(...s.opinions.filter(x=>x && typeof x.text==='string').slice(0,20));
}
function validPhotos(values) { return Array.isArray(values)?values.map(validCover).filter(Boolean).slice(0,3):[]; }
function shortTime(stamp) {
  if (!Number.isFinite(stamp)) return '';
  const d=new Date(stamp);
  return `${d.getMonth()+1}月${d.getDate()}日 ${String(d.getHours()).padStart(2,'0')}:${String(d.getMinutes()).padStart(2,'0')}`;
}
function articleDraft(ref=curr().id) {
  return articleDrafts.get(ref)||{title:'',text:'',kind:articleKinds[0],ref:getP(ref)?ref:'',photos:[]};
}
function captureArticle(form) {
  const fields=new FormData(form), draft=articleDraft();
  for (const k of ['title','text','kind','ref']) draft[k]=String(fields.get(k)||'');
  draft.updated=Date.now();
  articleDrafts.set(curr().id,draft);
  scheduleCreationSave();
}
function photoStrip(photos,id,edit=false) {
  if (!photos.length) return '';
  return `<div class="article-photos" data-count="${photos.length}">${photos.map((src,i)=>`<div><button type="button" data-act="${edit?'forum-draft-photo':'forum-photo'}" data-id="${edit?i:e(id)+'/'+i}" aria-label="查看第 ${i+1} 张图片"><img src="${e(src)}" alt="文章配图 ${i+1}"></button>${edit?ib('forum-remove-photo',`移除第 ${i+1} 张图片`,'close',String(i),'remove-photo'):''}</div>`).join('')}</div>`;
}
function composeArticle(ref) {
  const d=articleDraft(ref);
  return `${top('发文章')}<form class="stack article-editor" data-form="forum-post">
    <label class="field">标题<input name="title" required maxlength="64" placeholder="给这次分享起个标题" value="${e(d.title)}"></label>
    <label class="field">正文<textarea name="text" required maxlength="2000" rows="6" placeholder="试了什么？哪个细节值得和同学聊聊？">${e(d.text)}</textarea></label>
    <div class="media-editor"><div class="media-line"><strong>配图</strong><small>${d.photos.length} / 3</small></div>${photoStrip(d.photos,'',true)}
    ${d.photos.length<3?`<label class="add-photo">${ic('photo',19)} 添加图片<input type="file" name="articleImages" multiple accept="image/jpeg,image/png,image/webp"></label>`:''}</div>
    <label class="field">讨论类型<select name="kind">${selectOpts(articleKinds,d.kind)}</select></label>
    <label class="field">关联作品<select name="ref"><option value="">不关联作品</option>${works.map(p=>`<option value="${e(p.id)}" ${d.ref===p.id?'selected':''}>${e(p.title)}</option>`).join('')}</select></label>
    <div class="editor-foot"><small>${draftSaveStatus()}</small><button type="submit" class="primary">${ic('send',16)}发布文章</button></div><p class="formerror" role="alert"></p></form>`;
}
body.addEventListener('input',ev=>{
  if (ev.target.form?.dataset.form==='forum-post' && ev.target.type!=='file') captureArticle(ev.target.form);
});
body.addEventListener('change',async ev=>{
  const input=ev.target;
  if (input.name!=='articleImages' || !input.files.length) return;
  const form=input.form, ref=curr().id, draft=articleDraft(ref), available=3-draft.photos.length;
  const files=Array.from(input.files);
  if (files.length>available) {err(`本次最多还可添加 ${available} 张图片。`);input.value='';return;}
  const ticket=++photoJob, submit=form.querySelector('[type=submit]');
  input.disabled=true;submit.disabled=true;
  const job=planetLoader.begin(input.closest('.media-editor'), '正在处理配图…');
  try {
    const additions=[];
    for (const file of files) additions.push(await compressPhoto(file,job.signal));
    if (job.signal.aborted || ticket!==photoJob || !form.isConnected) return;
    const current=articleDraft(ref);
    current.photos=[...current.photos,...additions].slice(0,3);current.updated=Date.now();
    articleDrafts.set(ref,current);saveWorkspace();render();
    if (persistFailed) confirmation('图片草稿已更新');
  } catch {if(!job.signal.aborted && form.isConnected) err('图片读取失败，请换一张重试。');}
  finally {job.finish();input.disabled=false;input.value='';submit.disabled=false;}
});
function postCard(p,full=false) {
  const author=getA(p.author), when=shortTime(p.time), photos=validPhotos(p.photos), count=p.reply.length, liked=postLikes.has(p.id);
  return `<article class="social-card${full?'':' timeline-post'}" aria-label="${e(p.title)}">${avatar(p.author)}
    <header class="social-by"><strong>${e(author.name)}</strong><small>${when?`<time datetime="${new Date(p.time).toISOString()}">${e(when)}</time>`:e(author.school)}</small><span class="topic-tag">${e(p.kind)}</span></header>
    ${full?`<h2>${e(p.title)}</h2><p class="social-text">${e(p.text)}</p>`:`<button type="button" class="post-link" data-act="forum-thread" data-id="${e(p.id)}"><strong>${e(p.title)}</strong><span>${e(p.text)}</span></button>`}
    ${photoStrip(photos,p.id)}${refButton(p.ref)}<footer class="social-tools">
    <button type="button" class="ghost" data-act="${full?'forum-focus-reply':'forum-write-reply'}" data-id="${e(p.id)}" aria-label="${count?`${count} 条回复，`:''}写回复">${ic('chat',16)}<span>${count||'回复'}</span></button>
    <button type="button" class="ghost${liked?' selected':''}" data-act="forum-like" data-id="${e(p.id)}" aria-label="点赞" aria-pressed="${liked}">${ic('heart',16)}<span>${liked?'已赞':'点赞'}</span></button>
    ${p.author!=='me'?btn('dm','私信','tray',p.author,'ghost'):''}</footer></article>`;
}
function forumView(r) {
  if (r.page==='newpost') return composeArticle(r.id);
  if (r.page==='photo') {
    const [source,key,num]=JSON.parse(r.id);
    const photos=source==='draft'?articleDraft(key).photos:validPhotos(getPost(key)?.photos);
    return `${top(`图片 ${num+1} / ${photos.length}`)}<figure class="photo-view"><img src="${e(photos[num])}" alt="文章配图 ${num+1}"></figure>`;
  }
  if (r.page==='thread') {
    const p=getPost(r.id);
    if (!p) return top('帖子已移除');
    return `${top('帖子详情')}<div class="social-column">${postCard(p,true)}<section class="reply-section"><h2>回复 <small>${p.reply.length}</small></h2>${p.reply.map(x=>`<div class="reply-row">${avatar(x.author)}<div><strong>${e(getA(x.author).name)}</strong><p>${e(x.text)}</p></div></div>`).join('')}
    <form data-form="forum-reply" class="searchform"><input name="text" aria-label="回复内容" placeholder="写下你的回复" required maxlength="500"><button type="submit">回复</button></form><p class="formerror" role="alert"></p></section></div>`;
  }
  const head=`<header class="section-mast"><h1>校园论坛</h1>${btn('forum-new','发文章','ink','','primary')}</header><div class="forum-tabs" aria-label="论坛栏目">${chips([['community','社区'],['messages','私信'],['activity','互动']],forumTab,'forum-tab','tab')}</div>`;
  if (forumTab==='messages') return head+`<section class="social-column">${inbox(false)}</section>`;
  if (forumTab==='activity') {
    const rows=posts.flatMap(p=>p.reply.filter(x=>x.author!=='me'&&(p.author==='me'||x.text.includes('@'+me.name))).map(x=>({p,x})));
    return head+`<div class="social-column">${rows.length?rows.reverse().map(({p,x})=>sheet('forum-thread',getA(x.author).name+' 回复了你',p.id,x.text)).join(''):`<div class="activity-empty"><h2>还没有新的互动</h2><p>收到的回复和提及都会出现在这里。</p><button class="activity-discuss" type="button" data-act="forum-open-community">去看讨论${ic('chevron',14)}</button></div>`}</div>`;
  }
  return head+`<div class="social-column"><div class="topic-filter">${chips(['全部',...articleKinds].map(s=>[s,s]),feedMode,'forum-mode','category-pill')}</div>${posts.filter(p=>feedMode==='全部'||feedMode===p.kind).map(p=>postCard(p)).join('')||`<div class="activity-empty"><h2>这里还没有文章</h2>${btn('forum-new','发表第一篇','ink')}</div>`}</div>`;
}
function forumAct(action,id,node) {
  switch(action) {
    case 'forum-open-community':forumTab='community';render();body.scrollTop=0;body.querySelector('.forum-tabs [aria-pressed="true"]')?.focus({preventScroll:true});break;
    case 'forum-tab':forumTab=id;render();break;
    case 'forum-mode':feedMode=id;render();body.querySelector('.topic-filter [aria-pressed="true"]')?.focus({preventScroll:true});break;
    case 'forum-new':go('newpost');break;
    case 'forum-thread':if(getPost(id))go('thread',id);break;
    case 'forum-like':{
      if(!getPost(id)||!node)return;
      const liked=!postLikes.has(id);
      if(liked)postLikes.add(id);else postLikes.delete(id);
      saveWorkspace();node.classList.toggle('selected',liked);node.setAttribute('aria-pressed',String(liked));
      node.querySelector('span').textContent=liked?'已赞':'点赞';
      if(liked&&!motionPref.matches)node.querySelector('svg').animate(
        [{transform:'scale(.84)'},{transform:'scale(1.2)',offset:.52},{transform:'scale(1)'}],{duration:230,easing:'ease-out'});
      break;
    }
    case 'forum-write-reply':if(getPost(id)){go('thread',id);body.querySelector('.com-thread-reply [name=text]')?.focus();}break;
    case 'forum-focus-reply':body.querySelector('[name=text]')?.focus();break;
    case 'forum-photo':{const [key,num]=id.split('/');go('photo',JSON.stringify(['post',key,Number(num)]));break;}
    case 'forum-draft-photo':go('photo',JSON.stringify(['draft',curr().id,Number(id)]));break;
    case 'forum-remove-photo':{const d=articleDraft();d.photos.splice(Number(id),1);d.updated=Date.now();articleDrafts.set(curr().id,d);saveWorkspace();render();break;}
  }
}
function forumSubmit(kind,v) {
  if (kind==='forum-reply') {
    getPost(curr().id).reply.push({author:'me',text:v.text,time:Date.now()});render();
    const reply=body.querySelector('.reply-row:last-of-type');
    if(reply){reply.classList.add('reply-arrived');reply.tabIndex=-1;reply.focus({preventScroll:true});reply.scrollIntoView({block:'nearest'});}
    return;
  }
  const key=curr().id, d=articleDraft(key);
  const p={id:'post-'+Date.now().toString(36)+'-'+(++postSeq),author:'me',kind:articleKinds.includes(v.kind)?v.kind:articleKinds[0],title:v.title,text:v.text,ref:getP(v.ref)?v.ref:'',photos:d.photos,time:Date.now(),reply:[]};
  posts.unshift(p);articleDrafts.delete(key);feedMode='全部';forumTab='community';
  routes[active][routes[active].length-1]={page:'thread',id:p.id};render();focusRouteHeading();
}
function passwordInput(name,label,autocomplete) {
  return `<label class="field">${label}<input type="password" name="${name}" autocomplete="${autocomplete}" required maxlength="128"></label>`;
}
function settingsPage(page) {
  if (page==='settings') return `${top('设置')}<div class="settings-wrap"><section class="settings-block"><h2>账号与通知</h2>${sheet('password','修改密码','',localSession.verifier?'已设置':'设置本机密码')}${sheet('preferences','通知设置')}</section><section class="settings-block"><h2>帮助与反馈</h2>${sheet('opinion','意见反馈','',opinions.length?`${opinions.length} 条记录`:'')}</section>${btn('session','退出登录','exit','','logout-button')}</div>`;
  if (page==='preferences') return `${top('通知设置')}<div class="settings-wrap"><div class="settings-block"><h2>接收哪些提醒</h2>${Object.entries(preferenceNames).map(([k,label])=>`<button type="button" class="switch-row" role="switch" aria-checked="${preferences[k]}" data-act="preference" data-id="${k}"><span>${label}</span><i aria-hidden="true"></i></button>`).join('')}</div><p class="form-note">偏好保存在本机。系统推送待接入。</p></div>`;
  if (page==='password') return `${top(localSession.verifier?'修改密码':'设置本机密码')}<form class="stack" data-form="password"><p class="form-note">此密码用于重新进入这台设备的预览账号。</p>${localSession.verifier?passwordInput('current','当前密码','current-password'):''}${passwordInput('next','新密码（至少 8 位）','new-password')}${passwordInput('repeat','再次输入新密码','new-password')}<p class="formerror" role="alert"></p><button class="primary" type="submit">保存密码</button></form>`;
  if (page==='opinion') return `${top('意见反馈')}<div class="settings-wrap"><form class="stack settings-block" data-form="opinion"><label class="field">意见内容<textarea name="text" required maxlength="800" placeholder="哪里用起来不顺手？"></textarea></label><p class="form-note">反馈记录保存在本机，供预览时核对。</p><p class="formerror" role="alert"></p><button class="primary" type="submit">保存反馈</button></form>${opinions.length?`<section class="settings-block"><h2>我的反馈</h2>${opinions.map(x=>`<div class="opinion-row"><small>${e(shortTime(x.time))} · 已保存</small><p>${e(x.text)}</p></div>`).join('')}</section>`:''}</div>`;
  return `${top('退出登录')}<div class="settings-wrap"><div class="settings-block"><h2>退出 ${e(me.name)} 的本机会话？</h2><p class="page-hint">重新进入后，可以继续查看你的作品和草稿。</p><div class="detail-tools">${btn('back','取消','','','secondary')}${btn('confirm-logout','退出登录','exit','','primary')}</div></div></div>`;
}
function socialAction(action,id) {
  if (!localSession.signedIn) return true;
  if (['settings','password','preferences','opinion','session'].includes(action)) {go(action);return true;}
  if (action==='preference' && Object.hasOwn(preferences,id)) {preferences[id]=!preferences[id];saveWorkspace();render();return true;}
  if (action==='confirm-logout') {
    localSession.signedIn=false;active=0;routes=pages.map(page=>[{page,id:''}]);saveWorkspace();
    body.dataset.viewKey='';render();return true;
  }
  return false;
}
function renderLogin() {
  root.dataset.page='login';actionBar.hidden=true;body.dataset.viewKey='login';body.scrollTop=0;
  body.innerHTML=`<section class="login-card"><h1>登录</h1><p>${e(me.name)} · 本机预览账号</p><form class="stack" data-form="login">${localSession.verifier?passwordInput('current','本机密码','current-password'):''}<p class="formerror" role="alert"></p><button class="primary" type="submit">进入见作</button></form></section>`;
}
function hexBytes(bytes) {return Array.from(bytes,b=>b.toString(16).padStart(2,'0')).join('');}
async function verifyValue(value,salt) {
  const bytes=Uint8Array.from(salt.match(/../g),x=>parseInt(x,16));
  const key=await crypto.subtle.importKey('raw',new TextEncoder().encode(value),'PBKDF2',false,['deriveBits']);
  return hexBytes(new Uint8Array(await crypto.subtle.deriveBits({name:'PBKDF2',hash:'SHA-256',salt:bytes,iterations:120000},key,256)));
}
async function localCredentials(kind) {
  const form=body.querySelector(`form[data-form="${kind}"]`);
  if (!form||passwordJob) return;
  const data=new FormData(form), current=String(data.get('current')??''), next=String(data.get('next')??''), submit=form.querySelector('[type=submit]');
  if (kind==='login') {
    const agree=form.elements.namedItem('agree');
    if (agree && !agree.checked) {err('请先阅读并同意《用户协议》和《隐私政策》。');return;}
    if (form.dataset.loginMode==='code') {
      if (localSession.verifier) {err('当前本机预览账号已设置密码，请切换为密码登录进行验证。');return;}
      const code=String(data.get('code')??'').trim();
      if (!code) {err('请先获取并输入验证码（本机演示码 123456）。');return;}
      if (code!=='123456') {err('验证码不正确，请输入本机演示验证码 123456。');return;}
    }
  }
  if (kind==='password' && (next.length<8 || next!==String(data.get('repeat')??''))) {err(next.length<8?'密码至少需要 8 位。':'两次输入的密码不一致。');return;}
  passwordJob=true;submit.disabled=true;
  try {
    if (localSession.verifier && await verifyValue(current,localSession.salt)!==localSession.verifier) {if(form.isConnected)err('当前密码不正确。');return;}
    if (!form.isConnected) return;
    if (kind==='login') {localSession.signedIn=true;saveWorkspace();dockMotion.select(active);render();return;}
    const salt=hexBytes(crypto.getRandomValues(new Uint8Array(16)));
    const verifier=await verifyValue(next,salt);
    if (!form.isConnected) return;
    Object.assign(localSession,{salt,verifier});saveWorkspace();back();confirmation('本机密码已保存');
  } catch {if(form.isConnected)err('此浏览器无法使用本机密码功能，请在本机文件或 HTTPS 页面重试。');}
  finally {passwordJob=false;submit.disabled=false;}
}
function accountForm(kind,v) {
  if (kind==='password'||kind==='login') {void localCredentials(kind);return true;}
  if (kind!=='opinion') return false;
  if (!v.text) {err('请写下意见内容。');return true;}
  opinions.unshift({text:v.text,time:Date.now()});opinions.splice(20);saveWorkspace();render();confirmation('反馈已保存到本机');return true;
}
