const planetSectionRail = (() => {
  const selector='.com-forum .forum-tabs,.com-mine .desk-tabs';
  function snapshot() {
    const rail=body.querySelector(selector), ink=rail?.querySelector('.section-rail-ink');
    return ink ? {kind:rail.className, id:rail.querySelector('[aria-pressed=true]')?.dataset.id,
      x:ink.getBoundingClientRect().left-rail.getBoundingClientRect().left} : null;
  }
  function mount(prev) {
    const rail=body.querySelector(selector); if(!rail)return;
    const buttons=[...rail.querySelectorAll('button')], i=buttons.findIndex(b=>b.getAttribute('aria-pressed')==='true');
    if(i<0)return;
    if(rail.classList.contains('desk-tabs'))for(const b of buttons){
      const text=[...b.childNodes].find(n=>n.nodeType===Node.TEXT_NODE),match=text?.data.match(/^(.*?)\s+(\d+)$/u);
      if(match){text.data=match[1]+' ';const count=document.createElement('span');count.className='shelf-total';count.textContent=match[2];b.append(count);}
    }
    const ink=document.createElement('i');ink.className='section-rail-ink';ink.setAttribute('aria-hidden','true');
    const rRect=rail.getBoundingClientRect(), bRect=buttons[i].getBoundingClientRect();
    const centerX=rRect.width>0 ? (bRect.left-rRect.left+bRect.width/2) : 0;
    rail.style.setProperty('--rail-x',rRect.width>0 ? `${centerX.toFixed(1)}px` : `${100*(i+.5)/buttons.length}%`);rail.append(ink);
    if(!motionPref.matches && prev?.kind===rail.className && prev.id!==buttons[i].dataset.id) {
      const dx=prev.x-(ink.getBoundingClientRect().left-rail.getBoundingClientRect().left);
      if(Math.abs(dx)>1)ink.animate?.([{transform:`translateX(${dx}px)`},{transform:'translateX(0)'}],
        {duration:185,easing:'cubic-bezier(.2,.76,.24,1)'});
    }
  }
  body.addEventListener('keydown',event=>{
    const b=event.target.closest('button'), rail=b?.closest(selector);
    if(!rail||event.altKey||event.ctrlKey||event.metaKey)return;
    const buttons=[...rail.querySelectorAll('button')],i=buttons.indexOf(b);
    const index={ArrowLeft:(i+buttons.length-1)%buttons.length,ArrowRight:(i+1)%buttons.length,Home:0,End:buttons.length-1}[event.key];
    if(index===undefined)return;
    event.preventDefault();buttons[index].click();body.querySelector(selector)?.querySelector('[aria-pressed=true]')?.focus({preventScroll:true});
  });
  return {snapshot,mount};
})();
