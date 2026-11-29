// The selected capsule is a window onto a second, decorative set of labels.
// A letter stays legible on either side of the moving edge, even mid-interruption.
const planetInteraction = (() => {
  const modes = ['hot','new','rank'];
  const traySelector = '.planet-tab-tray';
  let flight = null, press = null;
  function before(changed) {
    if (changed || root.dataset.page !== 'home') return null;
    const layer = body.querySelector('.planet-selection-ink');
    if (!layer) return null;
    return {clip:getComputedStyle(layer).clipPath,
      value:layer.parentNode.querySelector('[aria-pressed=true]')?.dataset.id,
      focus:document.activeElement?.matches('[data-act=home-mode]')};
  }
  function after(previous) {
    flight?.cancel(); flight=null;
    if (root.dataset.page !== 'home') return;
    const tray=body.querySelector(traySelector);
    if (!tray) return;
    const buttons=[...tray.querySelectorAll('[data-act=home-mode]')];
    const i=buttons.findIndex(b=>b.getAttribute('aria-pressed')==='true');
    if (i<0) return;
    let ink=tray.querySelector('.planet-selection-ink');
    if (!ink) {
      ink=document.createElement('span');
      ink.className='planet-selection-ink'; ink.setAttribute('aria-hidden','true');
      for (const button of buttons) {
        const label=document.createElement('span');
        label.className='planet-ink-label';
        for(const part of button.childNodes) label.appendChild(part.cloneNode(true));
        ink.appendChild(label);
      }
      tray.appendChild(ink);
    }
    tray.dataset.slot=String(i);
    if(previous?.focus) buttons[i].focus({preventScroll:true});
    if(!motionPref.matches && previous && previous.value!==modes[i] && previous.clip!=='none' && ink.animate){
      const end=getComputedStyle(ink).clipPath;
      flight=ink.animate([{clipPath:previous.clip},{clipPath:end}],
        {duration:215,easing:'cubic-bezier(.22,.68,.22,1)'});
    }
  }
  function choose(id,button){
    if(!modes.includes(id)||homeMode===id)return;
    const tabs=button.closest('.planet-tabs');
    const results=body.querySelector('.planet-home-results');
    if(!tabs||!results){homeMode=id;visibleHome=5;render();return;}
    const previous=before(false);
    homeMode=id;visibleHome=5;
    tabs.querySelectorAll('[data-act=home-mode]').forEach(node=>{
      const selected=node.dataset.id===id;
      node.classList.toggle('selected',selected);node.setAttribute('aria-pressed',String(selected));
    });
    // Keep the mascot, discussion card and focused control in place.
    // Top navigation no longer owns the rest of the homepage DOM.
    // Updating only this region preserves the announcement's playback state.
    results.innerHTML=planetHomeContent();
    after(previous);announce(button.textContent.trim());
  }
  body.addEventListener('keydown',event=>{
    const button=event.target.closest('[data-act=home-mode]');
    if (!button || event.altKey || event.metaKey || event.ctrlKey) return;
    const current=modes.indexOf(button.dataset.id);
    const next={ArrowRight:(current+1)%3,ArrowLeft:(current+2)%3,Home:0,End:2}[event.key];
    if(next===undefined)return;
    event.preventDefault();
    button.parentNode.querySelector(`[data-id="${modes[next]}"]`).click();
  });
  function release() {
    if (press) {delete press.node.dataset.contact;press=null;}
  }
  const buttonSelector='button:is(.primary,.secondary,.planet-cta,.planet-filter,.filterbtn,.pr-primary)';
  root.addEventListener('pointerdown',event=>{
    const node=event.target.closest(buttonSelector);
    release();
    if(!node||node.disabled||!event.isPrimary||event.button!==0)return;
    press={node,id:event.pointerId,x:event.clientX,y:event.clientY};
    node.dataset.contact='down';
  },{passive:true});
  window.addEventListener('pointermove',event=>{
    if(press && event.pointerId===press.id && Math.hypot(event.clientX-press.x,event.clientY-press.y)>9)release();
  },{passive:true});
  for(const type of ['pointerup','pointercancel','lostpointercapture']){
    window.addEventListener(type,event=>{if(press?.id===event.pointerId)release();},{capture:true,passive:true});
  }
  window.addEventListener('blur',release);
  motionPref.addEventListener('change',()=>{if(motionPref.matches){flight?.cancel(); flight=null;release();}});
  return {before,after,choose};
})();
