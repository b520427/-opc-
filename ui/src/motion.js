const JZMotion = (() => {
  const dragSpec = Object.freeze({k:1200,c:80,m:1,clamp:true});
  const tickSpec = Object.freeze({k:380,c:18,m:1,clamp:false});
  const limit=(v,lo,hi)=>Math.max(lo,Math.min(hi,v));
  const running=new Set();
  function create(spec,initial,paint){
    let x=initial,v=0,target=initial,frame=0,last=0,done=null;
    function halt(){if(frame)cancelAnimationFrame(frame);frame=0;running.delete(api)}
    function finish(){halt();x=target;v=0;paint(x,v);const fn=done;done=null;if(fn)fn()}
    function update(now){
      frame=0;const dt=Math.max(0,(now-last)/1000);last=now;
      const old=x-target,alpha=spec.c/(2*spec.m),omega2=spec.k/spec.m,disc=alpha*alpha-omega2;
      let y,w;
      if(disc>0){const s=Math.sqrt(disc),r1=-alpha+s,r2=-alpha-s,A=(v-r2*old)/(r1-r2),B=old-A,U=A*Math.exp(r1*dt),V=B*Math.exp(r2*dt);y=U+V;w=r1*U+r2*V}
      else{const beta=Math.sqrt(-disc),z=Math.exp(-alpha*dt),angle=beta*dt,C=Math.cos(angle),S=Math.sin(angle),B=(v+alpha*old)/beta;y=z*(old*C+B*S);w=z*((B*beta-alpha*old)*C+(-old*beta-alpha*B)*S)}
      if((spec.clamp&&old*y<=0)||(Math.abs(y)<.00045&&Math.abs(w)<.006)){finish();return}
      x=target+y;v=w;paint(x,v);frame=requestAnimationFrame(update);
    }
    const api={get x(){return x},get v(){return v},get target(){return target},stop(){halt();done=null},jump(n,vel=0){halt();done=null;target=x=n;v=vel;paint(x,v)},to(n,velocity,callback){
      target=n;done=callback||null;if(velocity!==undefined)v=velocity;
      if(motionPref.matches||document.hidden||Math.abs(target-x)<.0001&&Math.abs(v)<.001){finish();return}
      if(!frame){last=performance.now();running.add(api);frame=requestAnimationFrame(update)}
    },finish};return api;
  }
  const finishAll=()=>{for(const motor of [...running])motor.finish()};
  motionPref.addEventListener('change',()=>{if(motionPref.matches)finishAll()});
  document.addEventListener('visibilitychange',()=>{if(document.hidden)finishAll()});
  const ticks=new WeakMap();
  function affirm(el){if(!el)return;const last=ticks.get(el);last?.stop();if(motionPref.matches){el.style.removeProperty('transform');return}const motor=create(tickSpec,.80,x=>{el.style.transform=`scale(${x})`});ticks.set(el,motor);motor.jump(.80);motor.to(1,0,()=>{el.style.removeProperty('transform');ticks.delete(el)})}
  return {create,affirm,limit,drag:dragSpec,tick:tickSpec};
})();

const dockSlots=[0,1,null,2,3];
const dockMotion=(()=>{
  const lens=track.querySelector('.marker');let gesture=null,eatClick=false,candidate=active;
  const clamp=(n)=>JZMotion.limit(n,0,dockSlots.length-1);
  function preview(slot){const i=clamp(Math.round(slot));if(candidate===i&&track.dataset.preview===String(i))return;candidate=i;track.dataset.preview=String(i);for(const [n,button] of [...track.querySelectorAll('.dockbtn')].entries())button.toggleAttribute('data-under-lens',n===i)}
  const position=JZMotion.create(JZMotion.drag,active,x=>{
    const slot=clamp(x);
    track.style.setProperty('--dock-position',String(slot));
    lens.style.transform=`translate3d(${slot*100}%,0,0)`;
    preview(x);
  });
  function select(i,vel){const slot=dockSlots.indexOf(i);position.to(slot,vel,()=>preview(slot))}
  function endCapture(g){if(g&&track.hasPointerCapture(g.id))track.releasePointerCapture(g.id)}
  function cancel(){if(!gesture)return;const g=gesture;gesture=null;delete track.dataset.dragging;eatClick=g.phase!=='tap';endCapture(g);select(active,0)}
  function install(){
    position.jump(dockSlots.indexOf(active));preview(dockSlots.indexOf(active));
    track.addEventListener('pointerdown',ev=>{
      if(!ev.isPrimary||ev.button!==0||!ev.target.closest('.dockbtn'))return;
      if(gesture)cancel();eatClick=false;
      const rect=track.getBoundingClientRect(),width=rect.width/dockSlots.length,raw=(ev.clientX-rect.left)/width-.5,now=performance.now();
      const grabbed=Math.abs(raw-position.x)<.54;
      gesture={id:ev.pointerId,button:ev.target.closest('.dockbtn'),x:ev.clientX,y:ev.clientY,width,left:rect.left,offset:grabbed?position.x-raw:0,phase:'tap',time:now,last:position.x,v:0,held:grabbed};
      if(grabbed)position.stop();
    });
    track.addEventListener('pointermove',ev=>{
      const g=gesture;if(!g||g.id!==ev.pointerId)return;
      const dx=ev.clientX-g.x,dy=ev.clientY-g.y;
      if(g.phase==='tap'){
        if(Math.max(Math.abs(dx),Math.abs(dy))<5)return;
        if(Math.abs(dy)>Math.abs(dx)*1.15){g.phase='scroll';cancel();return}
        g.phase='drag';track.dataset.dragging='true';track.setPointerCapture(g.id);
      }
      const now=performance.now(),dt=Math.max(.002,(now-g.time)/1000),next=clamp((ev.clientX-g.left)/g.width-.5+g.offset);
      g.v+=(JZMotion.limit((next-g.last)/dt,-18,18)-g.v)*(1-Math.exp(-dt/.034));g.last=next;g.time=now;
      position.jump(next,g.v);
    });
    track.addEventListener('pointerup',ev=>{
      const g=gesture;if(!g||g.id!==ev.pointerId)return;gesture=null;delete track.dataset.dragging;endCapture(g);
      if(g.phase!=='drag'){
        if(g.held)select(active,0);
        if(ev.pointerType==='touch' && document.elementFromPoint(ev.clientX,ev.clientY)?.closest('.dockbtn')===g.button){
          // A recent pan can suppress the browser's compatibility click.
          // Activate this completed tap once and ignore that click if it follows.
          eatClick=true;planetDockFeedback.touchTick(ev);
          if(ev.isTrusted)planetDockFeedback.bounce(g.button);
          g.button.focus({preventScroll:true});g.button.click();
        }
        return;
      }
      eatClick=true;
      const now=performance.now(),next=clamp((ev.clientX-g.left)/g.width-.5+g.offset);const velocity=g.v*Math.exp(-Math.max(0,now-g.time)/55);
      if(Math.abs(next-position.x)>.001)position.jump(next,velocity);
      const i=dockSlots[clamp(Math.round(next))];
      if(i!==null){
        planetDockFeedback.touchTick(ev);
        if(ev.isTrusted)planetDockFeedback.bounce(track.querySelector(`[data-act="tab"][data-id="${i}"]`));
      }
      if(i!==null&&i!==active)changeTab(i,velocity);else select(active,velocity);
    });
    track.addEventListener('click',ev=>{if(eatClick&&ev.detail>0){ev.stopPropagation();eatClick=false}},true);
    track.addEventListener('pointercancel',cancel);
    track.addEventListener('lostpointercapture',ev=>{
      // Touch first grants implicit capture to the pressed icon. Its bubbling
      // loss during transfer to the track is part of starting a normal drag.
      if(ev.target===track && gesture?.id===ev.pointerId)cancel();
    });
    window.addEventListener('blur',cancel);window.addEventListener('resize',cancel);
    track.addEventListener('pointerleave',()=>{if(gesture?.phase==='tap')cancel()});
    motionPref.addEventListener('change',()=>{if(motionPref.matches){cancel();position.jump(dockSlots.indexOf(active))}});
  }
  return {select,install,cancel};
})();

function dockGlyph(i){
  const strokes=[
    '<path d="m3.3 10 8-6.6a1.1 1.1 0 0 1 1.4 0l8 6.6v9a1.7 1.7 0 0 1-1.7 1.7h-4.2v-6.1H9.2v6.1H5A1.7 1.7 0 0 1 3.3 19z"/>',
    '<rect x="3" y="3.5" width="7.4" height="7.4" rx="2"/><rect x="13.6" y="3.5" width="7.4" height="7.4" rx="2"/><rect x="3" y="14" width="7.4" height="7.4" rx="2"/><rect x="13.6" y="14" width="7.4" height="7.4" rx="2"/>',
    '<path d="M19.8 12a6 6 0 0 1-6 6H9l-4.9 3v-4.2A6.2 6.2 0 0 1 2.5 12V9.6a6 6 0 0 1 6-6h5.4a6 6 0 0 1 5.9 6z"/><path d="M7.1 9.8h8.2m-8.2 3.1h4.5"/>',
    '<circle cx="12" cy="7.4" r="4.1"/><path d="M4.1 20c.5-4 3.2-6.2 7.9-6.2s7.4 2.2 7.9 6.2c.1.5-.4.8-.9.8H5c-.5 0-1-.3-.9-.8z"/>'
  ];
  const fills=[
    '<path d="m2.5 10.1 8.4-7a1.7 1.7 0 0 1 2.2 0l8.4 7v9.1a2.3 2.3 0 0 1-2.3 2.3h-5.1v-6.2H9.9v6.2H4.8a2.3 2.3 0 0 1-2.3-2.3z"/>',
    strokes[1],
    '<path fill-rule="evenodd" d="M20.7 12.1a6.8 6.8 0 0 1-6.8 6.8H9.2l-5.8 3.5v-5.2A7.5 7.5 0 0 1 1.6 12V9.6a6.8 6.8 0 0 1 6.8-6.8h5.5a6.8 6.8 0 0 1 6.8 6.8zM7 9v1.5h8.5V9zm0 3.2v1.5h4.7v-1.5z"/>',
    '<circle cx="12" cy="7.3" r="4.8"/><path d="M3.3 20.1c.4-4.4 3.7-7.1 8.7-7.1s8.3 2.7 8.7 7.1c.1 1-.5 1.5-1.5 1.5H4.8c-1 0-1.6-.5-1.5-1.5z"/>'
  ];
  return `<svg class="nav-symbol" width="23" height="23" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><g class="symbol-line" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linejoin="round" stroke-linecap="round">${strokes[i]}</g><g class="symbol-ink" fill="currentColor">${fills[i]}</g></svg>`;
}

