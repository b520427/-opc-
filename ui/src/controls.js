const checkSvg='<svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true" class="jz-ic" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="m5 12 4.5 4.6L19 7"/></svg>';
let choiceSeq=0, replyFresh=false;
const liked=new Set(), copyJobs=new Map();
Object.assign(glyph,{
  layers:'<path d="m12 4 8.5 4.6L12 13.2 3.5 8.6 12 4Z"/><path d="m3.5 12.8 8.5 4.6 8.5-4.6M4.8 16.8l7.2 3.9 7.2-3.9"/>',
  browser:'<rect x="3.5" y="5" width="17" height="14" rx="2.5"/><path d="M3.5 9.5h17M7.2 7.3h.01M10 7.3h.01"/>',
  workflow:'<rect x="3.5" y="4.5" width="6" height="5" rx="1.5"/><rect x="14.5" y="14.5" width="6" height="5" rx="1.5"/><path d="M6.5 9.5V15a2 2 0 0 0 2 2h6m-2.5-2.5L14.5 17 12 19.5"/>',
  plugin:'<path d="M6 9.5h3V7a2.5 2.5 0 0 1 5 0v2.5h3.5a1.5 1.5 0 0 1 1.5 1.5v2.5h-1.8a2.2 2.2 0 0 0 0 4.4H19v1.1a1.5 1.5 0 0 1-1.5 1.5H6A1.5 1.5 0 0 1 4.5 19v-8A1.5 1.5 0 0 1 6 9.5Z"/>',
  phone:'<rect x="6.5" y="3.5" width="11" height="17" rx="2.5"/><path d="M10.5 6.5h3M11.2 17.5h1.6"/>',
  copy:'<rect x="9" y="8.5" width="11" height="11.5" rx="2"/><path d="M6 15.5H5.5a2 2 0 0 1-2-2v-8a2 2 0 0 1 2-2h8a2 2 0 0 1 2 2V6"/>',
  heart:'<path d="M12 20.2c-.3 0-.6-.1-.8-.3C7.1 16.6 3.5 13.5 3.5 9.4A4.6 4.6 0 0 1 8.1 4.8c1.6 0 3 .8 3.9 2.1.9-1.3 2.3-2.1 3.9-2.1a4.6 4.6 0 0 1 4.6 4.6c0 4.1-3.6 7.2-7.7 10.5-.2.2-.5.3-.8.3Z"/>'
});
const splitText=typeof Intl.Segmenter==='function'?new Intl.Segmenter('zh-CN',{granularity:'grapheme'}):null;
function streamed(text,fresh){
  if(!fresh||motionPref.matches)return `<p class="reply-line">${e(text)}</p>`;
  const chars=splitText?Array.from(splitText.segment(text),a=>a.segment):Array.from(text);
  return `<p class="reply-line"><span class="visually">${e(text)}</span><span aria-hidden="true" class="stream-visual">${chars.map((c,i)=>`<span class="stream-char" style="--i:${i}">${e(c)}</span>`).join('')}</span></p>`;
}
function copyButton(kind,label,id=''){return `<button type="button" class="ghost feedback-button" data-act="copy" data-kind="${kind}" data-id="${e(id)}" aria-label="${e(label)}"><span class="copy-idle" aria-hidden="true">${ic('copy',16)}${e(label)}</span><span class="copy-done" aria-hidden="true"><i class="pulse-icon">${checkSvg}</i>已复制</span></button>`}
function likeButton(id){const on=liked.has(id);return `<button type="button" class="ghost like-button" data-act="like" data-id="${e(id)}" aria-pressed="${on}"><i class="pulse-icon">${ic('heart',17)}</i><span>${on?'已赞同':'赞同'}</span></button>`}
function toggleLike(button,id){const on=!liked.has(id);if(on)liked.add(id);else liked.delete(id);button.setAttribute('aria-pressed',String(on));button.querySelector('span').textContent=on?'已赞同':'赞同';if(on)JZMotion.affirm(button.querySelector('i'));announce(on?'已赞同':'已取消赞同')}
function copyPayload(kind,id){const p=getP(id);if(kind==='brief'&&p)return `${p.title}\n${p.short}\n${getA(p.author).name} · ${p.college} · ${p.date}`;if(kind==='url'&&p?.url)return p.url;if(kind==='result'&&curr().id===id)return curr().run?.output || '';return ''}
function legacyCopy(text){const a=document.createElement('textarea'),focus=document.activeElement;a.value=text;a.readOnly=true;a.className='clipboard-bridge';document.body.append(a);a.focus({preventScroll:true});a.select();let ok=false;try{ok=document.execCommand('copy')}finally{a.remove();if(focus?.isConnected)focus.focus({preventScroll:true})}if(!ok)throw new Error('Clipboard unavailable')}
function releaseCopy(button){const job=copyJobs.get(button);if(job)clearTimeout(job.timer);copyJobs.delete(button);button.removeAttribute('data-copied');if(button.dataset.idleLabel)button.setAttribute('aria-label',button.dataset.idleLabel)}
async function copyRequested(button){
  const text=copyPayload(button.dataset.kind,button.dataset.id);if(!text)return;
  const idle=button.dataset.idleLabel||button.getAttribute('aria-label');releaseCopy(button);const job={timer:0};copyJobs.set(button,job);button.dataset.idleLabel=idle;
  try{if(navigator.clipboard?.writeText)await navigator.clipboard.writeText(text);else legacyCopy(text)}catch{
    if(button.isConnected&&copyJobs.get(button)===job){releaseCopy(button);let errNode=button.parentElement.querySelector('.copy-error');if(!errNode){errNode=document.createElement('span');errNode.className='copy-error';errNode.setAttribute('role','alert');button.after(errNode)}errNode.textContent='复制未完成，可长按原文复制。'}return;
  }
  if(!button.isConnected||copyJobs.get(button)!==job)return;
  button.parentElement.querySelector('.copy-error')?.remove();button.setAttribute('data-copied','true');button.setAttribute('aria-label','已复制');JZMotion.affirm(button.querySelector('.pulse-icon'));announce('已复制');job.timer=setTimeout(()=>releaseCopy(button),2500);
}
function pruneCopyJobs(){for(const b of copyJobs.keys())if(!b.isConnected)releaseCopy(b)}
function choiceGroup(name,title,entries,value,expanded=false){
  const uid='choice-'+(++choiceSeq),val=String(value??''),current=entries.find(o=>o[0]===val)||entries[0];
  return `<div class="choice-block" data-choice="${e(name)}"><input type="hidden" name="${e(name)}" value="${e(current[0])}"><button type="button" class="choice-head" data-act="choice-fold" aria-expanded="${expanded}" aria-controls="${uid}-body" id="${uid}-head"><span>${e(title)}</span><span class="choice-current">${e(current[1])}</span><i class="choice-chevron">${ic('chevron',14)}</i></button><div id="${uid}-body" class="choice-collapse" ${expanded?'':'inert'}><div class="choice-clip"><div class="choice-options" role="radiogroup" aria-label="${e(title)}">${entries.map(([v,l])=>`<button type="button" role="radio" aria-checked="${v===current[0]}" tabindex="${v===current[0]?'0':'-1'}" data-act="choice-pick" data-value="${e(v)}" class="choice-option"><span>${e(l)}</span><i class="choice-check">${checkSvg}</i></button>`).join('')}</div></div></div></div>`;
}
function setFold(group,on){const head=group.querySelector('.choice-head'),panel=group.querySelector('.choice-collapse');if(!on&&panel.contains(document.activeElement))head.focus({preventScroll:true});head.setAttribute('aria-expanded',String(on));panel.toggleAttribute('inert',!on);panel.setAttribute('aria-hidden',String(!on))}
function selectChoice(group,el,pulse=true){
  const val=el.dataset.value,hidden=group.querySelector(':scope > :is(select,input[type=hidden])'),different=hidden.value!==val;hidden.value=val;group.querySelector('.choice-current').textContent=el.querySelector('span').textContent;
  for(const row of group.querySelectorAll('[role=radio]')){row.setAttribute('aria-checked',String(row===el));row.tabIndex=row===el?0:-1}
  if(pulse&&different)JZMotion.affirm(el.querySelector('.choice-check'));
  hidden.dispatchEvent(new Event('input',{bubbles:true}));hidden.dispatchEvent(new Event('change',{bubbles:true}));
}
function operateChoice(button){const group=button.closest('.choice-block');if(!group)return false;
  if(button.dataset.act==='choice-fold'){const open=button.getAttribute('aria-expanded')!=='true';if(open)for(const sibling of group.closest('form').querySelectorAll('.choice-block'))if(sibling!==group)setFold(sibling,false);setFold(group,open);return true}
  if(button.dataset.act==='choice-pick'){selectChoice(group,button);if(!filterPanel.contains(button))setFold(group,false);return true}return false;
}
function upgradeChoices(){
  for(const select of body.querySelectorAll('label.field select:not([multiple])')){
    const label=select.closest('label');
    const title=[...label.childNodes].filter(n=>n!==select).map(n=>n.textContent.trim()).join(' ');
    const rows=[...select.options];
    label.insertAdjacentHTML('afterend',choiceGroup(select.name,title,rows.map(o=>[o.value,o.text]),select.value));
    const group=label.nextElementSibling;
    // Keep the real, named control for FormData, form resets, draft listeners and change events.
    group.querySelector('input[type=hidden]').replaceWith(select);
    select.hidden=true;
    group.dataset.picker='field';
    select.setAttribute('aria-label',title);
    group.querySelector('.choice-head').disabled=select.disabled;
    group.querySelectorAll('[role=radio]').forEach((radio,i)=>{radio.disabled=rows[i].disabled||!!rows[i].closest('optgroup:disabled')});
    label.remove();
  }
}
root.addEventListener('keydown',ev=>{const el=ev.target.closest('[role=radio]');if(!el||!el.closest('.choice-block')||!['ArrowUp','ArrowLeft','ArrowDown','ArrowRight','Home','End'].includes(ev.key))return;ev.preventDefault();const group=el.closest('.choice-block'),items=[...group.querySelectorAll('[role=radio]:not([disabled])')],at=items.indexOf(el);const next=ev.key==='Home'?0:ev.key==='End'?items.length-1:(at+(['ArrowUp','ArrowLeft'].includes(ev.key)?-1:1)+items.length)%items.length;items[next].focus({preventScroll:true});selectChoice(group,items[next])});

let filterTrigger=null, panelPhase='closed', sheetGesture=null, afterDismiss=null;
const panelMotor=JZMotion.create(JZMotion.drag,1,p=>{const f=JZMotion.limit(p,0,1);filterPanel.style.transform=`translate3d(0,${100*f}%,0)`;filterPanel.style.setProperty('--veil',String(1-f))});
function openFilters(trigger){
  if(panelPhase!=='closed')return;filterTrigger=trigger;const filters=filtersInUse(), q=isSearchRoute()?curr().q:curr().page==='home'?'':query;
  filterPanel.innerHTML=`<form data-form="filters" class="panel-form"><div class="sheet-grab" aria-hidden="true"><i></i></div><header class="panelhead"><h2 id="jz-sheet-title" tabindex="-1">筛选作品</h2>${btn('cancel-filters','取消','','','ghost')}</header><div class="panelbody">${choiceGroup('college','学院',[['','全部学院'],...co.map(v=>[v,v])],filters.college,true)}${choiceGroup('type','作品类型',[['','全部类型'],...types.map(v=>[v,v])],filters.type)}${choiceGroup('task','用途',[['','全部用途'],...taskNames().map(v=>[v,v])],filters.task)}</div><div class="panelfoot">${btn('clear-filters','重置','','','secondary')}<button type="submit" class="primary" id="jz-apply">查看作品</button></div></form>`;
  filterPanel.setAttribute('aria-labelledby','jz-sheet-title');filterPanel.dataset.q=q;afterDismiss=null;sheetGesture=null;panelPhase='opening';filterPanel.dataset.phase=panelPhase;
  panelMotor.jump(1);root.classList.add('panel-open');filterPanel.showModal();filterPanel.querySelector('h2').focus({preventScroll:true});updateMatchCount();reflectNavigation();panelMotor.to(0,0,()=>{panelPhase='open';filterPanel.dataset.phase='open'});
}
function updateMatchCount(){
  const form=filterPanel.querySelector('form');if(!form)return;
  const filters=Object.fromEntries(new FormData(form));
  const matches=collection(filterPanel.dataset.q,filters);
  const count=curr().page==='discover'?rankedWorks(matches,rank,period).length:matches.length;
  form.querySelector('#jz-apply').textContent=`查看 ${count} 件作品`;
}
function resetFilterDraft(){for(const group of filterPanel.querySelectorAll('.choice-block'))selectChoice(group,group.querySelector('[role=radio]'),false);updateMatchCount()}
function finishSheet(){
  if(panelPhase==='closed')return;const callback=afterDismiss;afterDismiss=null;sheetGesture=null;panelPhase='closed';filterPanel.dataset.phase='closed';filterPanel.close();root.classList.remove('panel-open');
  if(callback)callback();const opener=filterTrigger?.isConnected?filterTrigger:body.querySelector('[data-act=filters]');filterTrigger=null;opener?.focus({preventScroll:true});reflectNavigation();
}
function closeFilters(callback=null,vel=0){if(panelPhase==='closed'||panelPhase==='closing')return;afterDismiss=callback;panelPhase='closing';filterPanel.dataset.phase='closing';sheetGesture=null;panelMotor.to(1,vel,finishSheet)}
function commitFilters(form){const {college,type,task}=Object.fromEntries(new FormData(form));closeFilters(()=>applyDirectoryFilters(college,type,task));}
function settleSheet(v=0){panelPhase='settling';filterPanel.dataset.phase='settling';panelMotor.to(0,v,()=>{panelPhase='open';filterPanel.dataset.phase='open'})}
filterPanel.addEventListener('cancel',ev=>{ev.preventDefault();closeFilters()});
filterPanel.addEventListener('change',updateMatchCount);
filterPanel.addEventListener('keydown',ev=>{if(ev.key!=='Tab')return;const nodes=[...filterPanel.querySelectorAll('button:not([disabled])')].filter(n=>!n.closest('[inert]')&&n.tabIndex!==-1);if(!nodes.length)return;const first=nodes[0],last=nodes.at(-1);if(ev.shiftKey&&(document.activeElement===first||document.activeElement===filterPanel.querySelector('h2'))){ev.preventDefault();last.focus()}else if(!ev.shiftKey&&document.activeElement===last){ev.preventDefault();first.focus()}});
filterPanel.addEventListener('pointerdown',ev=>{if(!ev.isPrimary||ev.button!==0||panelPhase==='closing'||!ev.target.closest('.sheet-grab,.panelhead')||ev.target.closest('button'))return;
  const h=filterPanel.getBoundingClientRect().height;sheetGesture={id:ev.pointerId,start:ev.clientY,initial:panelMotor.x,height:Math.max(1,h),last:ev.clientY,ms:performance.now(),v:0};filterPanel.setPointerCapture(ev.pointerId);panelMotor.stop();panelPhase='dragging';filterPanel.dataset.phase=panelPhase;
});
filterPanel.addEventListener('pointermove',ev=>{const g=sheetGesture;if(!g||g.id!==ev.pointerId)return;const now=performance.now(),dt=Math.max(.002,(now-g.ms)/1000),dy=ev.clientY-g.last;g.v+=((dy/g.height/dt)-g.v)*(1-Math.exp(-dt/.035));g.ms=now;g.last=ev.clientY;panelMotor.jump(JZMotion.limit(g.initial+(ev.clientY-g.start)/g.height,0,1),g.v)});
function releasePanel(ev,abort){const g=sheetGesture;if(!g||g.id!==ev.pointerId)return;sheetGesture=null;if(filterPanel.hasPointerCapture(ev.pointerId))filterPanel.releasePointerCapture(ev.pointerId);const dy=ev.clientY-g.start,v=JZMotion.limit(g.v*Math.exp(-(performance.now()-g.ms)/65),-6,6);if(!abort&&(panelMotor.x>.33||(dy>18&&v>1.1)))closeFilters(null,v);else settleSheet(abort?0:v)}
filterPanel.addEventListener('pointerup',ev=>releasePanel(ev,false));filterPanel.addEventListener('pointercancel',ev=>releasePanel(ev,true));filterPanel.addEventListener('lostpointercapture',ev=>releasePanel(ev,true));

