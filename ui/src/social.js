const localSession = {signedIn:true, salt:'', verifier:''};
const preferences = {message:true, reply:true, news:false};
const preferenceNames = {message:'私信问询', reply:'评论与回复', news:'作品动态'};
const articleKinds = ['观点评价','比赛组队','经验分享'];
const articleDrafts = new Map(), postLikes = new Set(), postSaves = new Set(), commentLikes = new Set(), followedAuthors = new Set(), expandedReplies = new Set(), opinions = [];
let forumTab = 'community', photoJob = 0, passwordJob = false, replySort = 'hot', replyTarget = null, replySeq = 20;
Object.assign(glyph, {
  settings:'<circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 1 1-4 0v-.09a1.65 1.65 0 0 0-1-1.51 1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 1 1 0-4h.09a1.65 1.65 0 0 0 1.51-1 1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33h.08a1.65 1.65 0 0 0 1-1.51V3a2 2 0 1 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82v.08a1.65 1.65 0 0 0 1.51 1H21a2 2 0 1 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1Z"/>',
  photo:'<rect x="3.5" y="5" width="17" height="14" rx="2.5"/><circle cx="9" cy="10" r="1.4"/><path d="m20.5 15.5-4.3-4.3a1.5 1.5 0 0 0-2.1 0l-5.6 5.6"/>',
  ink:'<path d="M16.5 4.5a2.1 2.1 0 0 1 3 3L9 18l-4 1 1-4L16.5 4.5Z"/><path d="m14.5 6.5 3 3"/>',
  bookmark:'<path d="M6.5 4.5h11a1.5 1.5 0 0 1 1.5 1.5v14l-7-4.4-7 4.4V6a1.5 1.5 0 0 1 1.5-1.5Z"/>',
  share:'<path d="M15 5l5 5-5 5"/><path d="M20 10H10.5a6 6 0 0 0-6 6v3"/>',
  hash:'<path d="M9.5 4 7.5 20M16.5 4l-2 16M4 9h16M3.5 15h16"/>',
  check:'<path d="m5.5 12.5 4.2 4.2 8.8-9.2"/>'
});

function socialSnapshot() {
  return {social:{session:localSession, preferences, drafts:[...articleDrafts], postLikes:[...postLikes], postSaves:[...postSaves], commentLikes:[...commentLikes], followedAuthors:[...followedAuthors], opinions}};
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
  for (const id of Array.isArray(s.postSaves)?s.postSaves:[]) if (typeof id==='string') postSaves.add(id);
  for (const id of Array.isArray(s.commentLikes)?s.commentLikes:[]) if (typeof id==='string') commentLikes.add(id);
  for (const id of Array.isArray(s.followedAuthors)?s.followedAuthors:[]) if (typeof id==='string') followedAuthors.add(id);
  if (Array.isArray(s.opinions)) opinions.push(...s.opinions.filter(x=>x && typeof x.text==='string').slice(0,20));
}
function validPhotos(values) { return Array.isArray(values)?values.map(validCover).filter(Boolean).slice(0,3):[]; }
function shortTime(stamp) {
  if (!Number.isFinite(stamp)) return '';
  const d=new Date(stamp);
  return `${d.getMonth()+1}月${d.getDate()}日 ${String(d.getHours()).padStart(2,'0')}:${String(d.getMinutes()).padStart(2,'0')}`;
}
function relativeTime(stamp) {
  if (!Number.isFinite(stamp)) return '刚刚';
  const diff=Math.max(0,Date.now()-stamp);
  const mins=Math.floor(diff/60000);
  if (mins<1) return '刚刚';
  if (mins<60) return `${mins}分钟前`;
  const hours=Math.floor(mins/60);
  if (hours<24) return `${hours}小时前`;
  const days=Math.floor(hours/24);
  if (days===1) return '昨天';
  if (days<7) return `${days}天前`;
  return shortTime(stamp);
}
function ensureReplyIds(p) {
  if (!p || !Array.isArray(p.reply)) return;
  p.reply.forEach((item,idx)=>{
    if (!item.id) item.id=`${p.id}-r${idx+1}`;
    if (!Array.isArray(item.replies)) item.replies=[];
    item.replies.forEach((sub,sidx)=>{
      if (!sub.id) sub.id=`${item.id}-s${sidx+1}`;
    });
  });
}
function postCommentCount(p) {
  if (!p || !Array.isArray(p.reply)) return 0;
  return p.reply.reduce((sum,item)=>sum+1+(Array.isArray(item.replies)?item.replies.length:0),0);
}
function postLikeCount(p) { return (Number(p?.likes)||0)+(postLikes.has(p?.id)?1:0); }
function postSaveCount(p) { return (Number(p?.saves)||0)+(postSaves.has(p?.id)?1:0); }
function commentLikeCount(item) { return (Number(item?.likes)||0)+(commentLikes.has(item?.id)?1:0); }
function forumUnreadDmCount() {
  return Object.entries(threads).filter(([id,rows])=>Array.isArray(rows)&&rows.length&&!joinedReads.has(id)&&!rows.at(-1).mine).length;
}
function articleDraft(ref=curr().id) {
  return articleDrafts.get(ref)||{title:'',text:'',kind:articleKinds[0],ref:getP(ref)?ref:'',photos:[]};
}
function captureArticle(form) {
  const fields=new FormData(form), draft=articleDraft();
  for (const k of ['title','text','kind','ref']) draft[k]=String(fields.get(k)||'');
  draft.updated=Date.now();
  articleDrafts.set(curr().id,draft);
  const titleCount=form.querySelector('[data-article-count="title"]');
  if (titleCount) titleCount.textContent=`${Array.from(draft.title).length}/64`;
  const textCount=form.querySelector('[data-article-count="text"]');
  if (textCount) textCount.textContent=`${Array.from(draft.text).length}/2000`;
  scheduleCreationSave();
}
function photoStrip(photos,id,edit=false) {
  if (!photos.length) return '';
  return `<div class="article-photos" data-count="${photos.length}">${photos.map((src,i)=>`<div><button type="button" data-act="${edit?'forum-draft-photo':'forum-photo'}" data-id="${edit?i:e(id)+'/'+i}" aria-label="查看第 ${i+1} 张图片"><img src="${e(src)}" alt="文章配图 ${i+1}"></button>${edit?ib('forum-remove-photo',`移除第 ${i+1} 张图片`,'close',String(i),'remove-photo'):''}</div>`).join('')}</div>`;
}
function composeArticle(ref) {
  const d=articleDraft(ref);
  const linkedWork=d.ref?getP(d.ref):null;
  const titleLen=Array.from(d.title||'').length, textLen=Array.from(d.text||'').length;
  return `${top('发文章',`<span class="compose-draft-pill">${draftSaveStatus()}</span>`)}<form class="stack article-editor" data-form="forum-post">
    <section class="compose-canvas">
      <label class="field compose-title-field"><span class="visually">标题</span><input name="title" required maxlength="64" placeholder="加个吸引同学的标题…" value="${e(d.title)}"><span class="compose-counter" data-article-count="title">${titleLen}/64</span></label>
      <label class="field compose-body-field"><span class="visually">正文</span><textarea name="text" required maxlength="2000" rows="6" placeholder="试了什么作品？哪个细节、踩坑或灵感值得和大家聊聊？">${e(d.text)}</textarea><span class="compose-counter" data-article-count="text">${textLen}/2000</span></label>
      <div class="media-editor">
        <div class="media-line"><strong>${ic('photo',16)}添加配图</strong><small>${d.photos.length} / 3</small></div>
        <div class="compose-media-grid">
          ${d.photos.map((src,i)=>`<div class="compose-media-item"><button type="button" data-act="forum-draft-photo" data-id="${i}" aria-label="查看第 ${i+1} 张图片"><img src="${e(src)}" alt="文章配图 ${i+1}"></button>${ib('forum-remove-photo',`移除第 ${i+1} 张图片`,'close',String(i),'remove-photo')}</div>`).join('')}
          ${d.photos.length<3?`<label class="add-photo">${ic('plus',22)}<span>添加图片</span><input type="file" name="articleImages" multiple accept="image/jpeg,image/png,image/webp"></label>`:''}
        </div>
      </div>
    </section>
    <section class="compose-meta-card">
      <div class="compose-quick-topics" role="group" aria-label="快速选择讨论话题">
        <span class="compose-quick-label">${ic('hash',14)}话题</span>
        ${articleKinds.map(k=>`<button type="button" class="compose-topic-chip${d.kind===k?' active':''}" data-act="forum-draft-kind" data-id="${e(k)}" aria-pressed="${d.kind===k}"># ${e(k)}</button>`).join('')}
      </div>
      <div class="compose-select-rows">
        <label class="field">讨论类型<select name="kind">${selectOpts(articleKinds,d.kind)}</select></label>
        <label class="field">关联作品<select name="ref"><option value="">不关联作品</option>${works.map(p=>`<option value="${e(p.id)}" ${d.ref===p.id?'selected':''}>${e(p.title)}</option>`).join('')}</select></label>
      </div>
      ${linkedWork?`<div class="compose-linked-preview"><span class="com-ref-art">${cover(linkedWork)}</span><span class="com-ref-copy"><strong>${e(linkedWork.title)}</strong><small>${e(linkedWork.type)} · ${e(linkedWork.short)}</small></span><span class="compose-linked-tag">已关联</span></div>`:''}
    </section>
    <p class="formerror" role="alert"></p>
    <div class="editor-foot"><div class="editor-foot-meta"><span class="editor-dot" aria-hidden="true"></span><small>${draftSaveStatus()}</small></div><button type="submit" class="primary">${ic('send',16)}发布文章</button></div></form>`;
}
body.addEventListener('input',ev=>{
  if (ev.target.form?.dataset.form==='forum-post' && ev.target.type!=='file') captureArticle(ev.target.form);
});
body.addEventListener('change',ev=>{
  if (ev.target.form?.dataset.form==='forum-post' && (ev.target.name==='ref' || ev.target.name==='kind')) {
    captureArticle(ev.target.form);
    if (ev.target.name==='ref') render();
  }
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
  ensureReplyIds(p);
  const author=getA(p.author), when=relativeTime(p.time), photos=validPhotos(p.photos);
  const commentCount=postCommentCount(p), likeCount=postLikeCount(p), saveCount=postSaveCount(p);
  const liked=postLikes.has(p.id), saved=postSaves.has(p.id), followed=followedAuthors.has(p.author);
  const vmark=verifiedMark(p.author,false);
  return `<article class="social-card${full?' thread-article':' timeline-post'}" aria-label="${e(p.title)}">${avatar(p.author)}
    <header class="social-by">
      <div class="social-author-block">
        <div class="social-name-row"><strong>${e(author.name)}</strong>${vmark}</div>
        <small>${e(author.school)} · ${p.time?`<time datetime="${new Date(p.time).toISOString()}">${e(when)}</time>`:'刚刚'}</small>
      </div>
      ${full && p.author!=='me'
        ? `<button type="button" class="follow-pill${followed?' following':''}" data-act="forum-follow" data-id="${e(p.author)}" aria-pressed="${followed}">${followed?`${ic('check',13)}已关注`:`+ 关注`}</button>`
        : `<span class="topic-tag" data-kind="${e(p.kind)}">${e(p.kind)}</span>`}
    </header>
    ${full?`<div class="thread-topic-row"><span class="topic-tag" data-kind="${e(p.kind)}"># ${e(p.kind)}</span></div>`:''}
    ${full?`<h2>${e(p.title)}</h2><p class="social-text">${e(p.text)}</p>`:`<button type="button" class="post-link" data-act="forum-thread" data-id="${e(p.id)}"><strong>${e(p.title)}</strong><span>${e(p.text)}</span></button>`}
    ${photoStrip(photos,p.id)}${refButton(p.ref)}
    ${full?`<div class="thread-stats-bar"><span><strong>${likeCount}</strong> 赞</span><span><strong>${saveCount}</strong> 收藏</span><span><strong>${commentCount}</strong> 条评论</span></div>`:''}
    <footer class="social-tools">
    <button type="button" class="ghost social-act-comment" data-act="${full?'forum-focus-reply':'forum-write-reply'}" data-id="${e(p.id)}" aria-label="${commentCount} 条评论">${ic('chat',17)}<span>${commentCount}</span></button>
    <button type="button" class="ghost social-act-like${liked?' selected':''}" data-act="forum-like" data-id="${e(p.id)}" aria-label="点赞，当前 ${likeCount}" aria-pressed="${liked}">${ic('heart',17)}<span>${likeCount}</span></button>
    <button type="button" class="ghost social-act-save${saved?' selected':''}" data-act="forum-save" data-id="${e(p.id)}" aria-label="收藏，当前 ${saveCount}" aria-pressed="${saved}">${ic('bookmark',17)}<span>${saveCount}</span></button>
    <button type="button" class="ghost social-act-share" data-act="forum-share" data-id="${e(p.id)}" aria-label="分享帖子">${ic('share',17)}<span>分享</span></button>
    </footer></article>`;
}
function renderCommentThread(p) {
  ensureReplyIds(p);
  const total=postCommentCount(p);
  const list=[...p.reply];
  if (replySort==='hot') list.sort((a,b)=>(commentLikeCount(b)+(b.replies?.length||0)*2)-(commentLikeCount(a)+(a.replies?.length||0)*2));
  else list.sort((a,b)=>(b.time||0)-(a.time||0));
  const renderRow=item=>{
    const a=getA(item.author), isOp=item.author===p.author, liked=commentLikes.has(item.id), likes=commentLikeCount(item);
    const subs=Array.isArray(item.replies)?item.replies:[];
    const isExpanded=expandedReplies.has(item.id);
    const visibleSubs=isExpanded?subs:subs.slice(0,2);
    const hiddenCount=subs.length-visibleSubs.length;
    return `<article class="reply-row" data-reply-id="${e(item.id)}">
      ${avatar(item.author)}
      <div class="reply-main">
        <div class="reply-head">
          <div class="reply-author-line">
            <strong>${e(a.name)}</strong>${verifiedMark(item.author,false)}${isOp?'<span class="op-tag">作者</span>':''}
          </div>
          <button type="button" class="reply-like-btn${liked?' selected':''}" data-act="forum-reply-like" data-id="${e(item.id)}" aria-label="点赞评论" aria-pressed="${liked}">${ic('heart',15)}<span>${likes||''}</span></button>
        </div>
        <p class="reply-body">${e(item.text)}</p>
        <div class="reply-meta">
          <span>${e(relativeTime(item.time))} · ${e(a.school)}</span>
          <button type="button" class="reply-trigger" data-act="forum-reply-to" data-id="${e(`${p.id}|${item.id}|${item.author}`)}">回复</button>
        </div>
        ${subs.length?`<div class="sub-reply-list">
          ${visibleSubs.map(sub=>{
            const sa=getA(sub.author), sOp=sub.author===p.author, sLiked=commentLikes.has(sub.id), sLikes=commentLikeCount(sub);
            const targetAuthor=sub.replyTo&&sub.replyTo!==item.author?getA(sub.replyTo):null;
            return `<div class="sub-reply-item" data-reply-id="${e(sub.id)}">
              ${avatar(sub.author)}
              <div class="sub-reply-main">
                <div class="sub-reply-head">
                  <div class="reply-author-line"><strong>${e(sa.name)}</strong>${verifiedMark(sub.author,false)}${sOp?'<span class="op-tag">作者</span>':''}</div>
                  <button type="button" class="reply-like-btn${sLiked?' selected':''}" data-act="forum-reply-like" data-id="${e(sub.id)}" aria-label="点赞回复" aria-pressed="${sLiked}">${ic('heart',14)}<span>${sLikes||''}</span></button>
                </div>
                <p class="sub-reply-body">${targetAuthor?`<span class="reply-at">回复 @${e(targetAuthor.name)}：</span>`:''}${e(sub.text)}</p>
                <div class="reply-meta">
                  <span>${e(relativeTime(sub.time))}</span>
                  <button type="button" class="reply-trigger" data-act="forum-reply-to" data-id="${e(`${p.id}|${item.id}|${sub.author}`)}">回复</button>
                </div>
              </div>
            </div>`;
          }).join('')}
          ${hiddenCount>0?`<button type="button" class="sub-reply-toggle" data-act="forum-reply-expand" data-id="${e(item.id)}">展开其余 ${hiddenCount} 条回复 ${ic('chevron',13)}</button>`:(subs.length>2?`<button type="button" class="sub-reply-toggle" data-act="forum-reply-expand" data-id="${e(item.id)}">收起回复</button>`:'')}
        </div>`:''}
      </div>
    </article>`;
  };
  const activeTarget=replyTarget&&replyTarget.postId===p.id?replyTarget:null;
  const placeholder=activeTarget?`回复 @${activeTarget.replyToName}…`:'说点什么吧，支持回复评论…';
  return `<section class="reply-section">
    <div class="reply-section-head">
      <h2>全部评论 <small>${total}</small></h2>
      <div class="reply-sort-pills" role="group" aria-label="评论排序">
        <button type="button" class="${replySort==='hot'?'active':''}" data-act="forum-reply-sort" data-id="hot" aria-pressed="${replySort==='hot'}">最热</button>
        <button type="button" class="${replySort==='new'?'active':''}" data-act="forum-reply-sort" data-id="new" aria-pressed="${replySort==='new'}">最新</button>
      </div>
    </div>
    ${list.length?`<div class="reply-list">${list.map(renderRow).join('')}</div>`:'<div class="reply-empty-hint"><p>还没有评论，来发表第一条精彩观点吧～</p></div>'}
    ${activeTarget?`<div class="reply-target-banner"><span>正在回复 <strong>@${e(activeTarget.replyToName)}</strong>：${e(activeTarget.preview)}</span><button type="button" data-act="forum-reply-cancel" aria-label="取消回复指定评论">${ic('close',14)}</button></div>`:''}
    <form data-form="forum-reply" class="searchform"><input name="text" aria-label="回复内容" placeholder="${e(placeholder)}" required maxlength="500"><button type="submit">发送</button></form><p class="formerror" role="alert"></p>
  </section>`;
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
    return `${top('帖子详情',ib('forum-share','分享帖子','share',p.id,'thread-top-share'))}<div class="social-column">${postCard(p,true)}${renderCommentThread(p)}</div>`;
  }
  const dmUnread=forumUnreadDmCount();
  const activityRows=posts.flatMap(p=>{
    ensureReplyIds(p);
    const items=[];
    for (const x of p.reply) {
      if (x.author!=='me'&&(p.author==='me'||x.text.includes('@'+me.name))) items.push({p,x,kind:'评论了你的帖子'});
      for (const sub of (x.replies||[])) {
        if (sub.author!=='me'&&(sub.replyTo==='me'||x.author==='me'||sub.text.includes('@'+me.name))) items.push({p,x:sub,kind:'回复了你的评论'});
      }
    }
    return items;
  });
  const tabItem=(id,label,count=0)=>`<button type="button" class="tab${forumTab===id?' active':''}" data-act="forum-tab" data-id="${id}" aria-pressed="${forumTab===id}"><span>${label}</span>${count?`<em class="tab-badge">${count>99?'99+':count}</em>`:''}</button>`;
  const head=`<header class="section-mast"><h1>校园论坛</h1>${btn('forum-new','发文章','ink','','primary')}</header><div class="forum-tabs" aria-label="论坛栏目">${tabItem('community','社区',0)}${tabItem('messages','私信',dmUnread)}${tabItem('activity','互动',activityRows.length)}</div>`;
  if (forumTab==='messages') return head+`<section class="social-column">${inbox(false)}</section>`;
  if (forumTab==='activity') {
    return head+`<div class="social-column">${activityRows.length?`<div class="activity-feed">${activityRows.reverse().map(({p,x,kind})=>{
      const who=getA(x.author);
      return `<button type="button" class="activity-card" data-act="forum-thread" data-id="${e(p.id)}">
        ${avatar(x.author)}
        <div class="activity-card-body">
          <div class="activity-card-top"><span class="social-name-row"><strong>${e(who.name)}</strong>${verifiedMark(x.author,false)}</span><time>${e(relativeTime(x.time))}</time></div>
          <p class="activity-card-action">${e(kind)}</p>
          <p class="activity-card-text">${e(x.text)}</p>
          <span class="activity-card-quote">原帖：${e(p.title)}</span>
        </div>
      </button>`;
    }).join('')}</div>`:`<div class="activity-empty"><h2>还没有新的互动</h2><p>当有同学评论你的帖子、回复你的留言或 @ 你时，都会第一时间汇总在这里。</p><button class="activity-discuss" type="button" data-act="forum-open-community">去社区逛逛${ic('chevron',14)}</button></div>`}</div>`;
  }
  return head+`<div class="social-column"><div class="topic-filter">${chips(['全部',...articleKinds].map(s=>[s,s]),feedMode,'forum-mode','category-pill')}</div>${posts.filter(p=>feedMode==='全部'||feedMode===p.kind).map(p=>postCard(p)).join('')||`<div class="activity-empty"><h2>这里还没有文章</h2>${btn('forum-new','发表第一篇','ink')}</div>`}</div>`;
}
function forumAct(action,id,node) {
  switch(action) {
    case 'forum-open-community':forumTab='community';render();body.scrollTop=0;body.querySelector('.forum-tabs [aria-pressed="true"]')?.focus({preventScroll:true});break;
    case 'forum-tab':forumTab=id;render();break;
    case 'forum-mode':feedMode=id;render();body.querySelector('.topic-filter [aria-pressed="true"]')?.focus({preventScroll:true});break;
    case 'forum-new':go('newpost');break;
    case 'forum-thread':replyTarget=null;if(getPost(id))go('thread',id);break;
    case 'forum-draft-kind':{
      const form=body.querySelector('form[data-form="forum-post"]');
      if (!form || !articleKinds.includes(id)) return;
      const sel=form.elements.namedItem('kind');
      if (sel) sel.value=id;
      const draft=articleDraft();
      draft.kind=id;draft.updated=Date.now();articleDrafts.set(curr().id,draft);
      saveWorkspace();render();break;
    }
    case 'forum-like':{
      const p=getPost(id);
      if(!p||!node)return;
      const liked=!postLikes.has(id);
      if(liked)postLikes.add(id);else postLikes.delete(id);
      saveWorkspace();
      const count=postLikeCount(p);
      for (const btnNode of body.querySelectorAll(`[data-act="forum-like"][data-id="${id}"]`)) {
        btnNode.classList.toggle('selected',liked);
        btnNode.setAttribute('aria-pressed',String(liked));
        btnNode.setAttribute('aria-label',`点赞，当前 ${count}`);
        const span=btnNode.querySelector('span');
        if (span) span.textContent=String(count);
      }
      const stat=body.querySelector('.thread-stats-bar span:first-child strong');
      if (stat) stat.textContent=String(count);
      if(liked&&!motionPref.matches)node.querySelector('svg')?.animate(
        [{transform:'scale(.82)'},{transform:'scale(1.24)',offset:.52},{transform:'scale(1)'}],{duration:240,easing:'ease-out'});
      break;
    }
    case 'forum-save':{
      const p=getPost(id);
      if(!p||!node)return;
      const saved=!postSaves.has(id);
      if(saved)postSaves.add(id);else postSaves.delete(id);
      saveWorkspace();
      const count=postSaveCount(p);
      for (const btnNode of body.querySelectorAll(`[data-act="forum-save"][data-id="${id}"]`)) {
        btnNode.classList.toggle('selected',saved);
        btnNode.setAttribute('aria-pressed',String(saved));
        btnNode.setAttribute('aria-label',`收藏，当前 ${count}`);
        const span=btnNode.querySelector('span');
        if (span) span.textContent=String(count);
      }
      const stat=body.querySelector('.thread-stats-bar span:nth-child(2) strong');
      if (stat) stat.textContent=String(count);
      if(saved&&!motionPref.matches)node.querySelector('svg')?.animate(
        [{transform:'scale(.84)'},{transform:'scale(1.22)',offset:.52},{transform:'scale(1)'}],{duration:230,easing:'ease-out'});
      confirmation(saved?'已收藏该帖子':'已取消收藏');
      break;
    }
    case 'forum-share':{
      const p=getPost(id);
      const text=p?`${p.title} - 灵感星球社区`:'灵感星球社区讨论';
      if (navigator.clipboard?.writeText) navigator.clipboard.writeText(text).catch(()=>{});
      confirmation('已复制帖子分享文案');
      break;
    }
    case 'forum-follow':{
      if (!id || id==='me') return;
      const followed=!followedAuthors.has(id);
      if (followed) followedAuthors.add(id); else followedAuthors.delete(id);
      saveWorkspace();render();
      confirmation(followed?`已关注 ${getA(id).name}`:`已取消关注 ${getA(id).name}`);
      break;
    }
    case 'forum-reply-sort':{
      replySort=id==='new'?'new':'hot';
      render();break;
    }
    case 'forum-reply-like':{
      const p=getPost(curr().id);
      if (!p || !node) return;
      ensureReplyIds(p);
      let target=null;
      for (const r of p.reply) {
        if (r.id===id) { target=r; break; }
        const sub=(r.replies||[]).find(s=>s.id===id);
        if (sub) { target=sub; break; }
      }
      if (!target) return;
      const liked=!commentLikes.has(id);
      if (liked) commentLikes.add(id); else commentLikes.delete(id);
      saveWorkspace();
      const count=commentLikeCount(target);
      node.classList.toggle('selected',liked);
      node.setAttribute('aria-pressed',String(liked));
      const span=node.querySelector('span');
      if (span) span.textContent=count?String(count):'';
      if (liked && !motionPref.matches) node.querySelector('svg')?.animate(
        [{transform:'scale(.8)'},{transform:'scale(1.26)',offset:.5},{transform:'scale(1)'}],{duration:220,easing:'ease-out'});
      break;
    }
    case 'forum-reply-to':{
      const [postId,parentId,replyToAuthor]=String(id||'').split('|');
      const p=getPost(postId);
      if (!p) return;
      ensureReplyIds(p);
      const parent=p.reply.find(x=>x.id===parentId);
      if (!parent) return;
      const sub=(parent.replies||[]).find(s=>s.author===replyToAuthor);
      const sourceText=replyToAuthor===parent.author?parent.text:(sub?.text||parent.text);
      replyTarget={postId,parentId,replyToAuthor,replyToName:getA(replyToAuthor).name,preview:sourceText.slice(0,22)+(sourceText.length>22?'…':'')};
      render();
      body.querySelector('.com-thread-reply [name=text]')?.focus();
      break;
    }
    case 'forum-reply-cancel':{
      replyTarget=null;
      render();
      body.querySelector('.com-thread-reply [name=text]')?.focus();
      break;
    }
    case 'forum-reply-expand':{
      if (expandedReplies.has(id)) expandedReplies.delete(id);
      else expandedReplies.add(id);
      render();break;
    }
    case 'forum-write-reply':replyTarget=null;if(getPost(id)){go('thread',id);body.querySelector('.com-thread-reply [name=text]')?.focus();}break;
    case 'forum-focus-reply':replyTarget=null;render();body.querySelector('[name=text]')?.focus();break;
    case 'forum-photo':{const [key,num]=id.split('/');go('photo',JSON.stringify(['post',key,Number(num)]));break;}
    case 'forum-draft-photo':go('photo',JSON.stringify(['draft',curr().id,Number(id)]));break;
    case 'forum-remove-photo':{const d=articleDraft();d.photos.splice(Number(id),1);d.updated=Date.now();articleDrafts.set(curr().id,d);saveWorkspace();render();break;}
  }
}
function forumSubmit(kind,v) {
  if (kind==='forum-reply') {
    const p=getPost(curr().id);
    if (!p) return;
    ensureReplyIds(p);
    const newId='reply-'+Date.now().toString(36)+'-'+(++replySeq);
    if (replyTarget && replyTarget.postId===p.id) {
      const parent=p.reply.find(x=>x.id===replyTarget.parentId);
      if (parent) {
        if (!Array.isArray(parent.replies)) parent.replies=[];
        parent.replies.push({id:newId,author:'me',replyTo:replyTarget.replyToAuthor,text:v.text,time:Date.now(),likes:0});
        expandedReplies.add(parent.id);
      } else {
        p.reply.push({id:newId,author:'me',text:v.text,time:Date.now(),likes:0,replies:[]});
      }
      replyTarget=null;
    } else {
      p.reply.push({id:newId,author:'me',text:v.text,time:Date.now(),likes:0,replies:[]});
    }
    saveWorkspace();render();
    const reply=body.querySelector(`[data-reply-id="${newId}"]`)||body.querySelector('.reply-row:last-of-type');
    if(reply){reply.classList.add('reply-arrived');reply.tabIndex=-1;reply.focus({preventScroll:true});reply.scrollIntoView({block:'nearest'});}
    return;
  }
  const key=curr().id, d=articleDraft(key);
  const p={id:'post-'+Date.now().toString(36)+'-'+(++postSeq),author:'me',kind:articleKinds.includes(v.kind)?v.kind:articleKinds[0],title:v.title,text:v.text,ref:getP(v.ref)?v.ref:'',photos:d.photos,time:Date.now(),likes:0,saves:0,reply:[]};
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
