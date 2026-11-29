// Homepage announcements use existing local product destinations and approved art.
const planetAnnouncements = (() => {
  const slides = [
    {title:'发现校园 AI 新玩法',lines:['发现校园','AI 新玩法'],copy:['试用','分享','交流','进步'],art:'hero',alt:'小龙发现校园 AI 新玩法',action:'profile-plaza',label:'探索精选作品',theme:'discover'},
    {title:'把你的创作带到校园',lines:['把你的创作','带到校园'],copy:['分享作品，也交流方法'],art:'pose-guide',alt:'小龙邀请你分享校园创作',action:'compose-menu',label:'分享我的创作',theme:'create'},
    {title:'一起聊聊创作难题',lines:['一起聊聊','创作难题'],copy:['从海报排版到校园灵感'],art:'pose-wave',alt:'小龙邀请你加入校园讨论',action:'showcase-forum',label:'去校园论坛',theme:'discuss'}
  ];
  const interval=6000;
  let index=0, paused=motionPref.matches, host=null, timer=null;
  let controller=null, observer=null, inView=true, hovered=false, focused=false, gesture=null, explicitPlay=false;

  function rotationIcon() {
    return `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path class="planet-announcement-play" d="m9 5 11 7-11 7Z" fill="currentColor" stroke="none"/><path class="planet-announcement-pause" d="M9 6v12M15 6v12"/></svg>`;
  }
  function view() {
    return `<section class="planet-announcements" role="region" aria-roledescription="轮播" aria-label="校园公告与导览" data-index="${index}" data-rotation="${paused?'paused':'playing'}">
      <div class="planet-announcement-viewport"><div class="planet-announcement-track" style="transform:translate3d(${-index*100}%,0,0)">
        ${slides.map((slide,i)=>`<article id="planet-announcement-${i}" class="planet-hero planet-announcement-slide" data-theme="${slide.theme}" role="group" aria-roledescription="幻灯片" aria-label="${i+1} / ${slides.length}：${e(slide.title)}" ${i===index?'':'aria-hidden="true" inert'}><div class="planet-hero-copy"><h2>${e(slide.lines[0])}<br><span>${e(slide.lines[1])}</span></h2><p>${slide.copy.map(text=>`<span>${e(text)}</span>`).join(' ')}</p><button type="button" class="planet-cta" data-act="${slide.action}" ${slide.action==='compose-menu'?'aria-haspopup="dialog"':''}>${e(slide.label)}<svg class="planet-cta-badge" viewBox="0 0 20 20" width="18" height="18" aria-hidden="true" focusable="false"><circle cx="10" cy="10" r="9.5" fill="currentColor"/><path d="m8.3 6.6 3.4 3.4-3.4 3.4" fill="none" stroke="var(--cta-chevron, #1769b1)" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg></button></div><div class="planet-hero-art">${planetAsset(slide.art,slide.alt,'',i===0)}</div></article>`).join('')}
      </div></div>
      <div class="planet-announcement-controls"><span class="planet-announcement-label">校园公告</span><div class="planet-announcement-pages" role="group" aria-label="选择公告">${slides.map((slide,i)=>`<button type="button" data-announcement-page="${i}" aria-label="显示第 ${i+1} 条公告：${e(slide.title)}" aria-controls="planet-announcement-${i}" aria-pressed="${i===index}"><span aria-hidden="true"></span></button>`).join('')}</div><button type="button" class="planet-announcement-rotation" data-announcement-rotation aria-label="${paused?'开始':'暂停'}自动轮播">${rotationIcon()}</button></div>
      <p class="visually planet-announcement-status" role="status" aria-live="polite" aria-atomic="true"></p>
    </section>`;
  }
  function stopTimer() {
    clearTimeout(timer);timer=null;
  }
  function refreshRotation() {
    stopTimer();
    if(!host)return;
    const playbackFocus=explicitPlay&&document.activeElement?.matches('[data-announcement-rotation]');
    const blocked=root.querySelector('dialog[open],.app[inert]');
    const running=!paused&&(!hovered||explicitPlay)&&(!focused||playbackFocus)&&!gesture&&inView&&!document.hidden&&!blocked&&host.isConnected;
    host.dataset.running=String(running);
    host.dataset.rotation=paused?'paused':'playing';
    const button=host.querySelector('[data-announcement-rotation]');
    button.setAttribute('aria-label',`${paused?'开始':'暂停'}自动轮播`);
    if(running)timer=setTimeout(()=>{
      if(document.hidden||root.querySelector('dialog[open],.app[inert]')){refreshRotation();return;}
      show(index+1,false);
    },interval);
  }
  function show(next,manual=true) {
    if(!host||!Number.isInteger(next))return;
    index=(next%slides.length+slides.length)%slides.length;
    if(manual){paused=true;explicitPlay=false;}
    host.dataset.index=String(index);
    host.querySelector('.planet-announcement-track').style.transform=`translate3d(${-index*100}%,0,0)`;
    host.querySelectorAll('.planet-announcement-slide').forEach((slide,i)=>{
      slide.inert=i!==index;
      if(i===index)slide.removeAttribute('aria-hidden');else slide.setAttribute('aria-hidden','true');
    });
    host.querySelectorAll('[data-announcement-page]').forEach((button,i)=>button.setAttribute('aria-pressed',String(i===index)));
    if(manual)host.querySelector('.planet-announcement-status').textContent=`第 ${index+1} 条，共 ${slides.length} 条。${slides[index].title}`;
    refreshRotation();
  }
  function unmount() {
    stopTimer();controller?.abort();observer?.disconnect();
    host=null;controller=null;observer=null;gesture=null;hovered=false;focused=false;inView=true;explicitPlay=false;
  }
  function mount() {
    unmount();host=body.querySelector('.planet-announcements');
    if(!host)return;
    controller=new AbortController();const {signal}=controller;
    const viewport=host.querySelector('.planet-announcement-viewport');
    const canHover=matchMedia('(hover:hover)');
    hovered=canHover.matches&&host.matches(':hover');
    focused=host.contains(document.activeElement);
    host.addEventListener('click',event=>{
      const page=event.target.closest('[data-announcement-page]');
      if(page){show(Number(page.dataset.announcementPage));return;}
      if(event.target.closest('.planet-cta')){paused=true;explicitPlay=false;refreshRotation();return;}
      if(event.target.closest('[data-announcement-rotation]')){paused=!paused;explicitPlay=!paused;refreshRotation();}
    },{signal});
    host.addEventListener('keydown',event=>{
      if(event.altKey||event.metaKey||event.ctrlKey||!event.target.closest('[data-announcement-page]'))return;
      const next={ArrowLeft:index-1,ArrowRight:index+1,Home:0,End:slides.length-1}[event.key];
      if(next===undefined)return;
      event.preventDefault();show(next);
      host.querySelector(`[data-announcement-page="${index}"]`).focus({preventScroll:true});
    },{signal});
    host.addEventListener('pointerenter',event=>{if(canHover.matches&&event.pointerType!=='touch'){hovered=true;explicitPlay=false;refreshRotation();}},{signal,passive:true});
    host.addEventListener('pointerleave',()=>{hovered=false;refreshRotation();},{signal,passive:true});
    host.addEventListener('focusin',event=>{focused=true;if(!event.target.matches('[data-announcement-rotation]'))explicitPlay=false;refreshRotation();},{signal});
    host.addEventListener('focusout',()=>queueMicrotask(()=>{
      if(signal.aborted)return;focused=host.contains(document.activeElement);refreshRotation();
    }),{signal});
    let suppressClickUntil=0, touchActivation=null;
    viewport.addEventListener('pointerdown',event=>{
      suppressClickUntil=0;touchActivation=null;
      if(!event.isPrimary){gesture=null;refreshRotation();return;}
      if(event.pointerType==='mouse'||event.button!==0)return;
      gesture={id:event.pointerId,x:event.clientX,y:event.clientY,travel:0,button:event.target.closest('.planet-cta')};refreshRotation();
    },{signal,passive:true});
    viewport.addEventListener('touchstart',event=>{
      if(event.touches.length===1)return;
      gesture=null;touchActivation=null;refreshRotation();
    },{signal,passive:true});
    viewport.addEventListener('click',event=>{
      if(event.detail===0||performance.now()>suppressClickUntil)return;
      suppressClickUntil=0;event.preventDefault();event.stopPropagation();
    },{signal,capture:true});
    viewport.addEventListener('touchend',event=>{
      const button=touchActivation;touchActivation=null;
      if(!button||!event.cancelable||event.touches.length)return;
      // Block the native compatibility click before a destination can unmount
      // this listener. A completed touch tap has exactly one activation.
      event.preventDefault();
      button.focus({preventScroll:true});button.click();
    },{signal,passive:false});
    window.addEventListener('pointermove',event=>{
      if(gesture?.id===event.pointerId)gesture.travel=Math.max(gesture.travel,Math.hypot(event.clientX-gesture.x,event.clientY-gesture.y));
    },{signal,passive:true});
    window.addEventListener('pointerup',event=>{
      if(!gesture||event.pointerId!==gesture.id)return;
      const completed=gesture,dx=event.clientX-completed.x,dy=event.clientY-completed.y;gesture=null;
      if(Math.abs(dx)>40&&Math.abs(dx)>Math.abs(dy)*1.3){suppressClickUntil=performance.now()+350;show(index+(dx<0?1:-1));}
      else if(event.pointerType==='touch'&&completed.travel<=9&&Math.hypot(dx,dy)<=9&&completed.button?.isConnected&&
        !completed.button.disabled&&!completed.button.closest('[inert]')&&document.elementFromPoint(event.clientX,event.clientY)?.closest('.planet-cta')===completed.button){
        // A preceding pan can cancel Chrome's compatibility click. Activate the
        // completed tap at touchend, before its native click can follow.
        touchActivation=completed.button;suppressClickUntil=performance.now()+500;
      }else refreshRotation();
    },{signal,passive:true});
    window.addEventListener('pointercancel',()=>{gesture=null;touchActivation=null;refreshRotation();},{signal,passive:true});
    document.addEventListener('visibilitychange',refreshRotation,{signal});
    root.addEventListener('focusin',refreshRotation,{signal});
    root.addEventListener('close',refreshRotation,{signal,capture:true});
    window.addEventListener('pagehide',stopTimer,{signal});
    window.addEventListener('pageshow',refreshRotation,{signal});
    motionPref.addEventListener('change',()=>{if(motionPref.matches)paused=true;refreshRotation();},{signal});
    if(typeof IntersectionObserver!=='undefined'){
      observer=new IntersectionObserver(entries=>{
        inView=(entries[0]?.intersectionRatio||0)>=.5;refreshRotation();
      },{root:body,threshold:.5});observer.observe(host);
    }
    refreshRotation();
  }
  return {view,mount,unmount};
})();
