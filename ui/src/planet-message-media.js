/* Message records are local previews. Media and shared cards use one atomic write. */
const chatPeerExists = id => typeof id === 'string' && Object.prototype.hasOwnProperty.call(people,id);
const chatText = (value, limit) => typeof value === 'string' ? value.slice(0,limit) : '';
function chatWorkSnapshot(p) {
  if (!p || typeof p.id !== 'string') return null;
  return {id:p.id, title:chatText(p.title,100), short:chatText(p.short,240),
    type:chatText(p.type,40), authorName:chatText(getA(p.author).name,60),
    art:Object.hasOwn(covers,p.art)?p.art:'field', coverData:validCover(p.coverData)};
}
function cleanChatEntry(value) {
  if (!value || typeof value !== 'object' || Array.isArray(value)) return null;
  const kind=value.kind || 'text', entry={kind,mine:value.mine===true};
  if (typeof value.id==='string' && /^[\w-]{1,100}$/.test(value.id)) entry.id=value.id;
  if (messageDate(value.time)) entry.time=value.time;
  if (kind==='text') {
    const text=chatText(value.text,500);
    if (!text.trim()) return null;
    entry.text=text;
  } else if (kind==='image') {
    const data=validCover(value.data);
    if (!data) return null;
    entry.data=data;entry.name=chatText(value.name,120)||'图片';
  } else if (kind==='work') {
    const w=value.work;
    if (!w || typeof w.id!=='string' || !/^[a-zA-Z0-9-]{1,100}$/.test(w.id) || !chatText(w.title,100).trim()) return null;
    entry.work={id:w.id,title:chatText(w.title,100),short:chatText(w.short,240),
      type:chatText(w.type,40),authorName:chatText(w.authorName,60),
      art:Object.hasOwn(covers,w.art)?w.art:'field',coverData:validCover(w.coverData)};
  } else return null;
  return entry;
}
function sanitizeChatMessages() {
  for (const [peer,rows] of Object.entries(threads)) {
    if (!chatPeerExists(peer) || !Array.isArray(rows)) {delete threads[peer];continue;}
    threads[peer]=rows.map(cleanChatEntry).filter(Boolean).map((msg,index)=>({...msg,id:msg.id||`history-${peer}-${index}`}));
  }
}
function appendChatMessages(peer, entries) {
  appendChatMessages.lastError='';
  if (!chatPeerExists(peer) || !Array.isArray(entries) || !entries.length || entries.length>4) {
    appendChatMessages.lastError='无法保存这组消息，请重新选择。';return false;
  }
  const stamp=Date.now(), prepared=entries.map(cleanChatEntry);
  if (prepared.some(entry=>!entry)) {appendChatMessages.lastError='消息内容已失效，请重新选择。';return false;}
  const existed=Object.hasOwn(threads,peer), before=threads[peer];
  const batch=prepared.map((entry,index)=>({...entry,id:`msg-${stamp.toString(36)}-${index}-${crypto.randomUUID?.()||Math.random().toString(36).slice(2)}`,time:stamp,mine:true}));
  threads[peer]=[...(Array.isArray(before)?before:[]),...batch];
  if (!saveWorkspace()) {
    if (existed) threads[peer]=before;else delete threads[peer];
    appendChatMessages.lastError='本机存储空间不足或不可用，内容已保留，请稍后重试。';
    return false;
  }
  requestChatEnd(peer);
  return true;
}
function chatMessagePreview(msg) {
  if (msg?.kind==='image') return '[图片]';
  if (msg?.kind==='work') return `[作品] ${msg.work?.title||'作品已不可用'}`;
  return chatText(msg?.text,500);
}
function chatSmileIcon() {
  return '<svg aria-hidden="true" width="23" height="23" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"><circle cx="12" cy="12" r="9"/><path d="M8 14.5c1.8 2.7 6.2 2.7 8 0M8.5 9h.01M15.5 9h.01" stroke-width="2"/></svg>';
}
function chatMessageContent(msg, peer) {
  if (msg.kind==='image') {
    return `<button type="button" class="ac-image-message" data-msg-action="view-image" data-peer="${e(peer)}" data-message="${e(msg.id)}" aria-label="查看图片：${e(msg.name||'聊天图片')}"><img src="${e(validCover(msg.data))}" alt="${e(msg.name||'聊天图片')}" decoding="async"><span>${ic('photo',13)}图片</span></button>`;
  }
  if (msg.kind==='work') {
    const work=msg.work, current=getP(work.id), src=validCover(work.coverData)||covers[work.art]||covers.field;
    return `<button type="button" class="ac-work-message" data-msg-action="open-work" data-work="${e(work.id)}" aria-label="${current?'查看作品':'作品已不可用'}：${e(work.title)}"><span class="ac-work-message-main"><img src="${e(src)}" alt="" decoding="async"><span><strong>${e(work.title)}</strong><small>${e(work.short)}</small></span></span><span class="ac-work-message-meta"><span>${ic('layers',13)}${e(work.type||'作品')}</span><span>${e(work.authorName)}</span>${ic('chevron',12)}</span>${!current?'<span class="ac-work-unavailable">作品已不可用</span>':''}</button>`;
  }
  return `<p class="bubble ${msg.mine?'mine':''}"><span class="visually">${msg.mine?'我':e(getA(peer).name)}：</span>${e(msg.text)}</p>`;
}
const chatEmojis=[['😊','微笑'],['😄','开心'],['😂','笑哭'],['🥰','喜欢'],['🤔','思考'],['😎','酷'],['🥳','庆祝'],['👍','赞'],['👏','鼓掌'],['🙌','举手'],['🤝','握手'],['💪','加油'],['🙏','感谢'],['✌️','胜利'],['❤️','爱心'],['✨','闪光'],['🎉','礼花'],['🔥','火热'],['🌱','成长'],['💡','灵感'],['🚀','出发']];
function chatComposerPanels() {
  return `<section id="ac-compose-tools" class="ac-compose-panels ac-tools-panel" aria-label="发送内容" hidden><button type="button" data-msg-action="images"><span>${ic('photo',26)}</span>图片</button><button type="button" data-msg-action="works"><span>${ic('layers',26)}</span>作品卡片</button></section><section id="ac-compose-emoji" class="ac-compose-panels ac-emoji-panel" aria-label="常用表情" hidden>${chatEmojis.map(([symbol,label])=>`<button type="button" data-msg-action="insert-emoji" data-emoji="${e(symbol)}" aria-label="${e(label)}">${symbol}</button>`).join('')}</section>`;
}

const planetMessages=(()=>{
  const sheet=document.createElement('dialog'), viewer=document.createElement('dialog');
  const sheetContent=document.createElement('div'), viewerContent=document.createElement('div');
  sheetContent.className='mm-content';viewerContent.className='mm-content';
  sheet.id='planet-message-sheet';sheet.setAttribute('aria-labelledby','mm-title');
  viewer.id='planet-message-viewer';viewer.setAttribute('aria-label','图片预览');
  sheet.append(sheetContent);viewer.append(viewerContent);
  root.append(sheet,viewer);
  const imageDrafts=new Map();
  let context=null, trigger=null, job=null, sequence=0, closing=false, closeTimer=0;
  let viewerTrigger=null, viewerImages=[], viewerIndex=0, backdropStart=false, viewBackdropStart=false;
  let emojiSelection=null;
  const currentPeer=()=>curr().page==='chat'&&chatPeerExists(curr().id)?curr().id:'';
  const draftFor=peer=>{
    if(!imageDrafts.has(peer))imageDrafts.set(peer,{images:[],note:''});
    return imageDrafts.get(peer);
  };
  function error(text) {
    const node=sheet.querySelector('.mm-error');
    if(node)node.textContent=text;else announce(text);
  }
  function collapseTools() {
    body.querySelectorAll('.ac-compose-panels').forEach(node=>{node.hidden=true});
    body.querySelectorAll('.ac-compose [aria-expanded]').forEach(node=>node.setAttribute('aria-expanded','false'));
  }
  function restoreMediaFocus(preferred) {
    const candidates=[preferred,sheet.open?sheet.querySelector('[data-mm=close]'):null,body.querySelector('.ac-compose [data-msg-action=tools]')];
    for(const node of candidates){
      if(!node?.isConnected||node.disabled||node.closest('[hidden],[inert],dialog:not([open])')||!node.getClientRects().length)continue;
      if(sheet.open&&!sheet.contains(node))continue;
      const style=getComputedStyle(node);
      if(style.visibility==='hidden'||style.visibility==='collapse')continue;
      node.focus({preventScroll:true});
      if(document.activeElement===node)return;
    }
  }
  function toggleTools(kind) {
    const target=body.querySelector(kind==='emoji'?'#ac-compose-emoji':'#ac-compose-tools');
    if(!target)return;
    const open=target.hidden, field=body.querySelector(messageField);
    if(field)emojiSelection={start:field.selectionStart,end:field.selectionEnd};
    collapseTools();
    target.hidden=!open;
    body.querySelector(`[data-msg-action="${kind}"]`)?.setAttribute('aria-expanded',String(open));
    if(open&&kind!=='emoji')field?.blur();
    if(open)requestAnimationFrame(()=>{const transcript=body.querySelector('.ac-talk-scroll');if(transcript)transcript.scrollTop=transcript.scrollHeight});
  }
  function sheetFrame(title,contents,footer='',back=false) {
    return `<header class="mm-head">${back?`<button type="button" data-mm="back" aria-label="返回作品列表">${ic('back',21)}</button>`:'<span></span>'}<h2 id="mm-title" tabindex="-1">${e(title)}</h2><button type="button" data-mm="close" aria-label="关闭">${ic('close',18)}</button></header><div class="mm-body">${contents}</div><footer class="mm-foot"><p class="mm-error" role="alert"></p>${footer}</footer>`;
  }
  function noteField(value) {
    return `<label class="mm-note"><span class="visually">附言</span><textarea rows="1" maxlength="200" name="messageNote" placeholder="说点什么（可选）">${e(value)}</textarea></label>`;
  }
  function renderImages() {
    const draft=draftFor(context.peer), count=draft.images.length;
    sheetContent.innerHTML=sheetFrame('发送图片',`<p class="mm-to">发给 <strong>${e(getA(context.peer).name)}</strong></p><div class="mm-image-grid">${draft.images.map((image,index)=>`<div class="mm-image-item"><button type="button" data-mm="preview-draft" data-index="${index}" aria-label="预览第 ${index+1} 张图片"><img src="${e(image.data)}" alt="${e(image.name)}"></button><button type="button" class="mm-image-remove" data-mm="remove-image" data-index="${index}" aria-label="移除第 ${index+1} 张图片">${ic('close',15)}</button></div>`).join('')}${count<3?`<button type="button" class="mm-image-add" data-mm="choose-images" aria-label="选择图片">${ic('plus',26)}<span>${count?'添加图片':'选择图片'}</span></button>`:''}</div><input type="file" name="chatImages" accept="image/jpeg,image/png,image/webp" multiple hidden><p class="mm-hint">JPG、PNG、WebP · 每张最多 8 MB · 最多 3 张</p>${noteField(draft.note)}`,`<div class="mm-sendline"><span>压缩发送 · 本机预览</span><button type="button" class="mm-primary" data-mm="send-images" ${count?'':'disabled'}>发送${count?` (${count})`:''}</button></div>`);
  }
  function workTile(p,selected=false) {
    return `<button type="button" class="mm-work-choice${selected?' is-selected':''}" data-mm="select-work" data-work="${e(p.id)}"><span class="mm-work-cover">${cover(p)}</span><span class="mm-work-info"><strong>${e(p.title)}</strong><small>${e(p.type)} · ${e(getA(p.author).name)}</small></span>${ic('chevron',17)}</button>`;
  }
  function renderWorkResults() {
    const q=context.query.trim().toLocaleLowerCase(), list=works.filter(p=>(context.scope!=='mine'||p.author==='me')&&(!q||[p.title,p.short,p.type].some(t=>String(t||'').toLocaleLowerCase().includes(q))));
    const area=sheet.querySelector('.mm-work-results');
    area.innerHTML=list.length?list.map(p=>workTile(p)).join(''):`<div class="mm-empty">${ic(q?'search':'layers',30)}<strong>${q?'没有找到匹配作品':context.scope==='mine'?'还没有自己的作品':'暂无可选作品'}</strong><p>${q?'换个词试试':context.scope==='mine'?'可以切换到全部作品，选择感兴趣的内容。':'稍后再来看看。'}</p></div>`;
    sheet.querySelector('.mm-count').textContent=`${list.length} 件作品`;
  }
  function renderWorks() {
    sheetContent.innerHTML=sheetFrame('选择作品',`<div class="mm-search">${ic('search',18)}<input name="chatWorkSearch" type="search" placeholder="搜索作品" aria-label="搜索作品" value="${e(context.query)}" autocomplete="off"></div><div class="mm-work-controls"><div class="mm-tabs" role="group" aria-label="作品范围">${[['mine','我的作品'],['all','全部作品']].map(([id,label])=>`<button type="button" data-mm="scope" data-scope="${id}" aria-pressed="${context.scope===id}">${label}</button>`).join('')}</div><span class="mm-count"></span></div><div class="mm-work-results"></div>`,`<p class="mm-local">选择后可预览，再确认发送</p>`);
    renderWorkResults();
  }
  function renderWorkConfirm() {
    const p=getP(context.workId);
    if(!p){context.kind='works';renderWorks();error('这件作品已不可用，请重新选择。');return;}
    const w=chatWorkSnapshot(p);
    sheetContent.innerHTML=sheetFrame('发送作品',`<p class="mm-to">发给 <strong>${e(getA(context.peer).name)}</strong></p><div class="mm-work-preview"><span>${cover(p)}</span><div><small>${e(p.type)}</small><strong>${e(p.title)}</strong><p>${e(p.short)}</p><small>${e(w.authorName)}</small></div></div>${noteField(context.note||'')}`,`<div class="mm-sendline"><span>演示会话 · 本机保存</span><button type="button" class="mm-primary" data-mm="send-work">发送</button></div>`,true);
  }
  function show(kind,button) {
    const peer=currentPeer();if(!peer)return;
    if(sheet.open)return;
    if(typeof planetShare!=='undefined' && planetShare.isOpen())planetShare.dismiss();
    collapseTools();trigger=button;closing=false;
    context={kind,peer,scope:'mine',query:'',note:''};
    if(kind==='images')renderImages();else renderWorks();
    sheet.classList.remove('mm-closing');sheet.showModal();
    sheet.querySelector('h2').focus({preventScroll:true});reflectNavigation();
  }
  function finishClose() {
    clearTimeout(closeTimer);sheet.close();sheet.removeAttribute('aria-busy');sheet.classList.remove('mm-closing');closing=false;context=null;
    const original=trigger;trigger=null;restoreMediaFocus(original);reflectNavigation();
  }
  function closeSheet(immediate=false) {
    if(!sheet.open)return false;
    job?.abort();job=null;sequence++;
    if(closing)return true;
    if(immediate||motionPref.matches){finishClose();return true;}
    closing=true;sheet.classList.add('mm-closing');closeTimer=setTimeout(finishClose,160);return true;
  }
  function dismiss() {
    if(viewer.open){closeViewer();return true;}
    if(sheet.open)return closeSheet();
    const panel=body.querySelector('.ac-compose-panels:not([hidden])');
    if(panel){collapseTools();return true;}
    return false;
  }
  function openViewer(images,index,opener) {
    viewerImages=images;viewerIndex=index;viewerTrigger=opener;
    renderViewer();viewer.showModal();viewer.querySelector('[data-mv=close]').focus({preventScroll:true});reflectNavigation();
  }
  function renderViewer() {
    const image=viewerImages[viewerIndex];
    const focusAction=viewer.contains(document.activeElement)?document.activeElement.dataset.mv:'';
    viewerContent.innerHTML=`<header class="mm-view-head"><span>${viewerIndex+1} / ${viewerImages.length}</span><button type="button" data-mv="close" aria-label="关闭图片预览">${ic('close',22)}</button></header><div class="mm-view-stage"><img src="${e(image.data)}" alt="${e(image.name||'聊天图片')}"></div><footer class="mm-view-foot">${viewerImages.length>1?`<button type="button" data-mv="previous" aria-label="上一张图片" ${viewerIndex===0?'disabled':''}>${ic('back',22)}</button>`:''}<span>${e(image.name||'图片')}</span>${viewerImages.length>1?`<button type="button" data-mv="next" aria-label="下一张图片" ${viewerIndex===viewerImages.length-1?'disabled':''}>${ic('chevron',22)}</button>`:''}</footer>`;
    if(viewer.open)(viewer.querySelector(`[data-mv="${focusAction||'close'}"]:not([disabled])`)||viewer.querySelector('[data-mv=close]')).focus({preventScroll:true});
  }
  function closeViewer() {
    viewer.close();viewerImages=[];
    const original=viewerTrigger;viewerTrigger=null;restoreMediaFocus(original);reflectNavigation();
  }
  async function addImages(input) {
    const files=Array.from(input.files||[]);input.value='';
    if(!files.length||!context||closing)return;
    const draft=draftFor(context.peer);
    if(files.length+draft.images.length>3){error('一次最多发送 3 张图片，请减少选择。');return;}
    if(files.some(f=>f.size>8*1024*1024||!['image/jpeg','image/png','image/webp'].includes(f.type))){error('请选择每张 8 MB 以内的 JPG、PNG 或 WebP 图片。');return;}
    job?.abort();const ticket=++sequence, controller=new AbortController(), peer=context.peer;job=controller;
    error('');sheet.setAttribute('aria-busy','true');
    const status=document.createElement('p');status.className='mm-processing';status.setAttribute('role','status');status.textContent='正在处理图片…';sheet.querySelector('.mm-body').append(status);
    sheet.querySelectorAll('[data-mm]').forEach(b=>{if(b.dataset.mm!=='close')b.disabled=true});
    try {
      const additions=[];
      for(const file of files)additions.push({data:await compressPhoto(file,controller.signal),name:file.name});
      if(controller.signal.aborted||ticket!==sequence||context?.peer!==peer||!sheet.open)return;
      draft.images.push(...additions);renderImages();
      sheet.querySelector('[data-mm=send-images]')?.focus({preventScroll:true});
    } catch {
      if(!controller.signal.aborted&&ticket===sequence&&sheet.open){renderImages();error('这张图片无法读取，已保留之前的选择。请换一张重试。');}
    } finally {
      if(ticket===sequence){job=null;sheet.removeAttribute('aria-busy');status.remove();}
    }
  }
  function sendEntries(entries,button) {
    if(!context||job||button.disabled)return false;
    button.disabled=true;
    if(!appendChatMessages(context.peer,entries)){button.disabled=false;error(appendChatMessages.lastError);return false;}
    const peer=context.peer, kind=context.kind;
    if(kind==='images')imageDrafts.delete(peer);
    closeSheet(true);render();
    const latest=body.querySelector('.ac-turn:last-child');
    if(latest&&!motionPref.matches)latest.animate([{opacity:.3,transform:'translateY(7px)'},{opacity:1,transform:'translateY(0)'}],{duration:200,easing:'ease-out'});
    confirmation('已保存到本机会话');
    return true;
  }
  function outside(dialog,event) {
    if(event.target!==dialog)return false;
    const r=dialog.getBoundingClientRect();
    return event.clientX<r.left||event.clientX>r.right||event.clientY<r.top||event.clientY>r.bottom;
  }
  body.addEventListener('pointerdown',event=>{
    if(!event.target.closest('[data-msg-action=emoji]'))return;
    const field=body.querySelector(messageField);
    if(field)emojiSelection={start:field.selectionStart,end:field.selectionEnd};
  });
  body.addEventListener('click',event=>{
    const button=event.target.closest('[data-msg-action]');
    if(!button||button.disabled)return;
    const action=button.dataset.msgAction;
    if(action==='tools'||action==='emoji'){toggleTools(action);return;}
    if(action==='images'||action==='works'){show(action,button);return;}
    if(action==='insert-emoji'){
      const field=body.querySelector(messageField);if(!field)return;
      const symbol=button.dataset.emoji,start=emojiSelection?.start??field.value.length,end=emojiSelection?.end??start;
      if(field.value.length-(end-start)+symbol.length>500){announce('消息最多 500 个字符。');return;}
      field.setRangeText(symbol,start,end,'end');emojiSelection={start:field.selectionStart,end:field.selectionEnd};
      field.dispatchEvent(new Event('input',{bubbles:true}));return;
    }
    if(action==='view-image'){
      const rows=threads[button.dataset.peer]||[],images=rows.filter(msg=>msg.kind==='image'&&validCover(msg.data)),index=images.findIndex(msg=>msg.id===button.dataset.message);
      if(index>=0)openViewer(images,index,button);return;
    }
    if(action==='open-work'){
      const p=getP(button.dataset.work);
      if(p)go('detail',p.id);else confirmation('这件作品已不可用，聊天记录仍保留。');
    }
  });
  sheet.addEventListener('input',event=>{
    if(!context)return;
    if(event.target.name==='messageNote'){
      if(context.kind==='images')draftFor(context.peer).note=event.target.value;else context.note=event.target.value;
    }
    if(event.target.name==='chatWorkSearch'){context.query=event.target.value;renderWorkResults();}
  });
  sheet.addEventListener('change',event=>{if(event.target.name==='chatImages')void addImages(event.target)});
  sheet.addEventListener('click',event=>{
    const button=event.target.closest('[data-mm]');
    if(!button||button.disabled||closing)return;
    const action=button.dataset.mm;
    if(action==='close'){closeSheet();return;}
    if(action==='choose-images'){sheet.querySelector('[name=chatImages]').click();return;}
    if(action==='remove-image'){
      const index=Number(button.dataset.index);draftFor(context.peer).images.splice(index,1);renderImages();
      (sheet.querySelector(`[data-mm=remove-image][data-index="${Math.max(0,index-1)}"]`)||sheet.querySelector('[data-mm=choose-images]'))?.focus({preventScroll:true});return;
    }
    if(action==='preview-draft'){openViewer(draftFor(context.peer).images,Number(button.dataset.index),button);return;}
    if(action==='scope'){context.scope=button.dataset.scope==='all'?'all':'mine';renderWorks();sheet.querySelector(`[data-mm=scope][data-scope="${context.scope}"]`)?.focus({preventScroll:true});return;}
    if(action==='select-work'){context.kind='work-confirm';context.workId=button.dataset.work;renderWorkConfirm();sheet.querySelector('h2').focus({preventScroll:true});return;}
    if(action==='back'){context.kind='works';renderWorks();sheet.querySelector('h2').focus({preventScroll:true});return;}
    if(action==='send-images'){
      const d=draftFor(context.peer),entries=d.images.map(img=>({kind:'image',...img}));
      if(d.note.trim())entries.push({kind:'text',text:d.note.trim()});
      if(entries.length)sendEntries(entries,button);return;
    }
    if(action==='send-work'){
      const work=chatWorkSnapshot(getP(context.workId));if(!work){error('作品已不可用，请重新选择。');return;}
      const entries=[{kind:'work',work}];
      if(context.note.trim())entries.push({kind:'text',text:context.note.trim()});
      sendEntries(entries,button);
    }
  });
  sheet.addEventListener('cancel',event=>{event.preventDefault();closeSheet()});
  sheet.addEventListener('pointerdown',event=>{backdropStart=outside(sheet,event)});
  sheet.addEventListener('click',event=>{if(backdropStart&&outside(sheet,event))closeSheet();backdropStart=false});
  viewer.addEventListener('cancel',event=>{event.preventDefault();closeViewer()});
  viewer.addEventListener('click',event=>{
    const action=event.target.closest('[data-mv]')?.dataset.mv;
    if(action==='close'){closeViewer();return;}
    if(action==='next'&&viewerIndex<viewerImages.length-1){viewerIndex++;renderViewer();}
    if(action==='previous'&&viewerIndex>0){viewerIndex--;renderViewer();}
  });
  viewer.addEventListener('pointerdown',event=>{viewBackdropStart=outside(viewer,event)});
  viewer.addEventListener('click',event=>{if(viewBackdropStart&&outside(viewer,event))closeViewer();viewBackdropStart=false});
  viewer.addEventListener('keydown',event=>{
    if(event.key==='ArrowRight'&&viewerIndex<viewerImages.length-1){event.preventDefault();viewerIndex++;renderViewer();}
    if(event.key==='ArrowLeft'&&viewerIndex>0){event.preventDefault();viewerIndex--;renderViewer();}
  });
  let swipe=null;
  viewer.addEventListener('pointerdown',event=>{
    if(event.pointerType==='touch'&&event.isPrimary&&event.target.closest('.mm-view-stage'))swipe={x:event.clientX,y:event.clientY,id:event.pointerId};
  });
  viewer.addEventListener('pointerup',event=>{
    if(!swipe||swipe.id!==event.pointerId)return;
    const dx=event.clientX-swipe.x,dy=event.clientY-swipe.y;swipe=null;
    if(Math.abs(dx)<65||Math.abs(dx)<Math.abs(dy)*1.5)return;
    const next=viewerIndex+(dx<0?1:-1);
    if(next>=0&&next<viewerImages.length){viewerIndex=next;renderViewer();}
  });
  viewer.addEventListener('pointercancel',()=>{swipe=null});
  // Dialog-native focus containment remains intact; the review adapter can move
  // its own controls into the active top layer without an app-specific trap.
  return {dismiss,isOpen:()=>sheet.open||viewer.open,collapseTools};
})();
