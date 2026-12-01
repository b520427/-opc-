const root=document.getElementById('jz-pocket-062'),body=root.querySelector('main'),track=root.querySelector('.track'),gel=root.querySelector('.gel'),notice=root.querySelector('[role=status]');
const e=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const glyph={
  home:'<path d="M4 10.5 12 4l8 6.5v8a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2z"/><path d="M9.5 20.5v-5.5a1.5 1.5 0 0 1 1.5-1.5h2a1.5 1.5 0 0 1 1.5 1.5v5.5"/>',
  square:'<rect x="4" y="4" width="6.5" height="6.5" rx="1.8"/><rect x="13.5" y="4" width="6.5" height="6.5" rx="1.8"/><rect x="4" y="13.5" width="6.5" height="6.5" rx="1.8"/><rect x="13.5" y="13.5" width="6.5" height="6.5" rx="1.8"/>',
  forum:'<path d="M5.5 4.5h13A2.5 2.5 0 0 1 21 7v8a2.5 2.5 0 0 1-2.5 2.5H10l-4.5 3v-3H5.5A2.5 2.5 0 0 1 3 15V7a2.5 2.5 0 0 1 2.5-2.5Z"/><path d="M8 9.8h8M8 13.2h5"/>',
  user:'<circle cx="12" cy="8" r="3.6"/><path d="M5 19.5c.9-3.6 3.5-5.5 7-5.5s6.1 1.9 7 5.5"/>',
  plus:'M12 5v14M5 12h14',
  chat:'<path d="M5.5 5h13A2.5 2.5 0 0 1 21 7.5v7.5a2.5 2.5 0 0 1-2.5 2.5H10l-4.5 3v-3H5.5A2.5 2.5 0 0 1 3 15V7.5A2.5 2.5 0 0 1 5.5 5Z"/><path d="M8.5 11.2h.01M12 11.2h.01M15.5 11.2h.01" stroke-width="2.4"/>',
  back:'m14.5 6-6 6 6 6',
  chevron:'m9.5 6 6 6-6 6',
  arrow:'M5 12h14m-5.5-5.5L19 12l-5.5 5.5',
  search:'<circle cx="11" cy="11" r="6.5"/><path d="m16 16 4.5 4.5"/>',
  note:'<path d="M14.5 3.5H6.5A2 2 0 0 0 4.5 5.5v13a2 2 0 0 0 2 2h11a2 2 0 0 0 2-2V10"/><path d="M8.5 9.5h4M8.5 13.5h5.5M13.5 15.5l6.2-6.2a1.4 1.4 0 0 0-2-2l-6.2 6.2-.6 2.6 2.6-.6Z"/>',
  seal:'<path d="M12 3.2 14.5 5l3.1.4.8 3 2 2.4-1.2 2.9.4 3.1-3 .8-2.4 2-2.2-1.2-2.2 1.2-2.4-2-3-.8.4-3.1-1.2-2.9 2-2.4.8-3 3.1-.4L12 3.2Z"/><path d="m9 12 2 2 4.2-4.2"/>',
  star:'M12 3.2l2.62 5.31 5.86.85-4.24 4.13 1 5.84L12 16.57l-5.24 2.76 1-5.84-4.24-4.13 5.86-.85L12 3.2Z',
  link:'<path d="M10 14l4-4"/><path d="m9 16-2 2a3.5 3.5 0 0 1-5-5l4-4a3.5 3.5 0 0 1 5 0M15 8l2-2a3.5 3.5 0 0 1 5 5l-4 4a3.5 3.5 0 0 1-5 0"/>',
  users:'<circle cx="9.8" cy="8.2" r="3.1"/><path d="M3.8 19.5c.8-3.4 3-5.2 6-5.2s5.2 1.8 6 5.2"/><path d="M15.8 5.8a2.8 2.8 0 0 1 .4 5.4M17.5 14.8c2 .6 3.1 2 3.5 4.7"/>',
  download:'<path d="M12 4v11.5m-4.5-4.5L12 15.5l4.5-4.5"/><path d="M4.5 16.5v1.5a2 2 0 0 0 2 2h11a2 2 0 0 0 2-2v-1.5"/>',
  book:'<path d="M4.5 5.5A2 2 0 0 1 6.5 4H11a2 2 0 0 1 2 2v13.5l-1-.5H6.5a2 2 0 0 1-2-2v-11.5ZM19.5 5.5A2 2 0 0 0 17.5 4H13a2 2 0 0 0-2 2v13.5l1-.5h5.5a2 2 0 0 0 2-2v-11.5Z"/>',
  exit:'<path d="M14.5 4.5h4A1.5 1.5 0 0 1 20 6v4M19.5 5 11 13.5"/><path d="M11 5.5H6.5a2 2 0 0 0-2 2v10a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V13"/>',
  logout:'<path d="M10 4.5H6.5a2 2 0 0 0-2 2v11a2 2 0 0 0 2 2H10"/><path d="M14.5 8.5 19 12l-4.5 3.5M18.5 12H9.5"/>',
  send:'<path d="M20.2 4.3 3.8 10.6c-.8.3-.7 1.4.1 1.6l5.8 1.7 1.7 5.8c.2.8 1.3.9 1.6.1l6.3-16.4c.2-.7-.4-1.3-1.1-1.1Z"/><path d="m10 14 9.5-9.5"/>',
  key:'<circle cx="8.5" cy="14.5" r="4"/><path d="m11.5 11.5 7.8-7.8M16.5 6.5l2 2M14.2 8.8l2 2"/>',
  lock:'<rect x="5" y="10.5" width="14" height="9.5" rx="2.5"/><path d="M8.5 10.5V8a3.5 3.5 0 0 1 7 0v2.5"/><circle cx="12" cy="15.2" r="1" fill="currentColor" stroke="none"/>',
  spark:'<path d="M12 3.2c.6 4.4 3.4 7.2 7.8 7.8-4.4.6-7.2 3.4-7.8 7.8-.6-4.4-3.4-7.2-7.8-7.8 4.4-.6 7.2-3.4 7.8-7.8Z"/>',
  tray:'<rect x="3" y="5.5" width="18" height="13" rx="2.5"/><path d="m4 7.5 6.8 4.8a2.1 2.1 0 0 0 2.4 0L20 7.5"/>'
};
function ic(k,n=20){const body=glyph[k]||glyph.chat;return `<svg class="jz-ic" aria-hidden="true" focusable="false" width="${n}" height="${n}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">${body[0]==='<'?body:`<path d="${body}"/>`}</svg>`}
function btn(a,l,k='',id='',style='secondary'){return `<button type="button" class="${e(style)}" data-act="${e(a)}" data-id="${e(id)}">${k?ic(k,17):''}${e(l)}</button>`}
function ib(a,label,k,id='',style=''){return `<button type="button" class="iconbtn ${style}" aria-label="${e(label)}" title="${e(label)}" data-act="${e(a)}" data-id="${e(id)}">${ic(k)}</button>`}
function top(title,extra=''){return `<header class="bar"><div class="left">${ib('back','返回','back','','mainback')}<h1>${e(title)}</h1></div>${extra}</header>`}
const co=['地球科学学院','艺术学院','信息工程学院','管理学院','宝石与材料学院'],types=['智能体','网页','工作流','Skill','安卓应用'];
const people=JSON.parse(document.getElementById('jz-authors').textContent);
const me={id:'me',name:'小满',initial:'满',role:'',school:'信息工程学院',bio:'',color:'#d2e1ff'};
function getA(id){if(id==='me')return me;const a=people[id]||people.lin;return {id,name:a[0],initial:a[0].slice(0,1),role:a[1],school:a[2],color:a[3]}}
function avatar(id){const a=getA(id);return `<span class="avatar" style="--av-bg:${a.color}" aria-hidden="true">${e(a.initial)}</span>`}
function verifiedMark(id,showLabel=false,roleOverride=''){
  const role=roleOverride||(id==='me'?(me.role||''):getA(id).role);
  if(!role)return '';
  const tier=role==='高校'?'school':role==='企业'?'company':'student';
  const label=role==='高校'?'高校认证':role==='企业'?'机构认证':'校园认证';
  const svg=`<svg class="v-badge-svg" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path class="v-badge-fill" d="M22.25 12c0-1.43-.88-2.67-2.19-3.34.46-1.39.2-2.9-.81-3.91s-2.52-1.27-3.91-.81c-.66-1.31-1.91-2.19-3.34-2.19s-2.67.88-3.33 2.19c-1.4-.46-2.91-.2-3.92.81s-1.26 2.52-.8 3.91c-1.31.67-2.2 1.91-2.2 3.34s.89 2.67 2.2 3.34c-.46 1.39-.21 2.9.8 3.91s2.52 1.26 3.91.81c.67 1.31 1.91 2.19 3.34 2.19s2.68-.88 3.34-2.19c1.39.45 2.9.2 3.91-.81s1.27-2.52.81-3.91c1.31-.67 2.19-1.91 2.19-3.34z"/><path class="v-badge-tick" d="M9.9 15.75 6.55 12.5a1.15 1.15 0 0 1 1.6-1.65l1.78 1.73 5.88-5.76a1.15 1.15 0 0 1 1.62 1.64l-6.67 7.28a1.15 1.15 0 0 1-1.66.01z"/></svg>`;
  return showLabel
    ? `<span class="v-badge v-badge-pill v-tier-${tier}" role="img" aria-label="${e(label)}" title="${e(label)}">${svg}<span>${e(label)}</span></span>`
    : `<span class="v-badge v-badge-icon v-tier-${tier}" role="img" aria-label="${e(label)}" title="${e(label)}">${svg}</span>`;
}
function badge(id){return verifiedMark(id,true)}
const works=JSON.parse(document.getElementById('jz-catalog').textContent);
const getP=id=>works.find(w=>w.id===id);
const _now=Date.now();
const reviews={field:[{id:'nan',n:5,text:'这版没有再把空栏补成砂岩，拿来核对实习记录很顺手。'}],poster:[{id:'lin',n:5,text:'招新海报的标题换起来很快。'}]},mineReviews={},authStates={},threads={teacher:[{id:'seed-t1',mine:false,time:_now-42*60*1000,text:'想约你聊聊地学作品的下一轮试用。'}],lab:[{id:'seed-l1',mine:false,time:_now-185*60*1000,text:'你们的校园作品展什么时候开放体验？'}]},joinedReads=new Set();
const pages=['home','discover','forum','mine'],navnames=['首页','广场','论坛','个人中心'];
let active=0,routes=pages.map(page=>[{page,id:''}]),homeMode='hot',visibleHome=5,query='',chosenCo='',chosenType='',rank='hot',askText='',rating=0,seq=0;
const curr=()=>routes[active][routes[active].length-1];
function announce(t){notice.textContent=t}
function err(t){const slot=body.querySelector('.formerror');if(slot)slot.textContent=t;else announce(t)}
function chips(rows,sel,a,style='chip'){return rows.map(([v,l])=>`<button type="button" class="${style} ${v===sel?'active':''}" aria-pressed="${v===sel}" data-act="${a}" data-id="${e(v)}">${e(l)}</button>`).join('')}
function selectOpts(rows,val,first=''){return (first?`<option value="">${e(first)}</option>`:'')+rows.map(x=>`<option ${x===val?'selected':''} value="${e(x)}">${e(x)}</option>`).join('')}
function normalized(q){return q.toLowerCase().replace(/\s/g,'')}
function relevance(p,q){const key=normalized(q);if(!key)return 0;const hay=normalized([p.title,p.short,p.type,p.college,getA(p.author).name,p.task||'',p.desc,...p.tags].join(' '));let v=hay.includes(key)?6:0;for(const word of [p.title,p.type,p.college,...p.tags])if(key.includes(normalized(word)))v+=word.length>1?3:1;return v}
function collection(q='', filters={college:chosenCo,type:chosenType,task:chosenTask}) {
  return works.filter(p=>(!filters.college||p.college===filters.college)&&(!filters.type||p.type===filters.type)&&(!filters.task||p.task===filters.task)&&(!q||relevance(p,q)>0));
}
function assistant(){
  const rows=askText?collection(askText).sort((a,b)=>relevance(b,askText)-relevance(a,askText)||b.heat-a.heat).slice(0,3):[];
  const fresh=replyFresh;replyFresh=false;
  const sentence=rows.length?`可以先试《${rows[0].title}》：${rows[0].short}`:'这一组作品没有匹配到，换个用途再找找。';
  return `${top('项目搜索助手')}<form class="searchform" data-form="ask">${ic('search',18)}<input name="q" aria-label="想找什么项目" maxlength="100" value="${e(askText)}" placeholder="想用作品解决什么问题？"><button type="submit">推荐</button></form><div class="chips">${btn('suggest','整理野外实习记录','','整理野外实习记录','ghost')}${btn('suggest','做一张招新海报','','做一张招新海报','ghost')}</div>${chosenCo||chosenType||chosenTask?`<div class="split row"><span class="meta">${e([chosenCo,chosenType,chosenTask].filter(Boolean).join(' · '))}</span>${btn('clear-ask-filter','不限学院和类型','','','ghost')}</div>`:''}${askText?`<section class="section assistant-answer">${streamed(sentence,fresh)}${rows.map(p=>listRow(p,0,'查看',p.short)).join('')}</section>`:''}`;
}
function mean(p){const m=mineReviews[p.id];return !m&&!p.count?'暂无评分':((p.base*p.count+(m?.n||0))/(p.count+(m?1:0))).toFixed(1)+' 分'}
function reviewPage(p){return `${top('评价作品')}<div class="tile"><h2>${e(p.title)}</h2></div><form data-form="review" class="stack"><fieldset style="border:0;padding:0"><legend>你的评分</legend><div class="rating" role="group" aria-label="选择评分">${[1,2,3,4,5].map(n=>`<button type="button" data-act="rate" data-id="${n}" aria-label="${n} 分" aria-pressed="${rating===n}"><svg aria-hidden="true" width="28" height="28" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.5" fill="${n<=rating?'currentColor':'none'}"><path d="${glyph.star}"/></svg></button>`).join('')}</div></fieldset><label class="field">评论<textarea name="text" maxlength="500">${e(mineReviews[p.id]?.text||'')}</textarea></label><p class="formerror" role="alert"></p><button type="submit" class="primary">发布评价</button></form>`}

let feedMode='全部',postSeq=3;
const posts=[
  {id:'p1',author:'tang',kind:'观点评价',title:'招新海报上，二维码应该留多大？',text:'昨晚把两版海报贴在食堂门口，远一点就扫不到小的那张。你们印 A3 时会留多大？',ref:'poster',time:_now-78*60*1000,likes:28,saves:11,reply:[
    {id:'r1',author:'lin',text:'我们留了四厘米，还会拿到走廊尽头试扫，顺便给二维码留一圈白边识别快很多。',time:_now-52*60*1000,likes:12,replies:[
      {id:'r1-1',author:'tang',replyTo:'lin',text:'太实用了！刚加了 6mm 静区白边，在两米外秒扫出来。',time:_now-36*60*1000,likes:5},
      {id:'r1-2',author:'he',replyTo:'lin',text:'A3 海报建议至少 4.5cm × 4.5cm，食堂反光重最好选哑光铜版纸。',time:_now-21*60*1000,likes:3}
    ]},
    {id:'r2',author:'teacher',text:'如果二维码链接带了很长的参数，码点太密会降识别率，建议先转短链再出图。',time:_now-29*60*1000,likes:9,replies:[
      {id:'r2-1',author:'tang',replyTo:'teacher',text:'收到赵老师！马上去缩短链接重新生成一版。',time:_now-14*60*1000,likes:4}
    ]}
  ]},
  {id:'p2',author:'lin',kind:'比赛组队',title:'挑战杯组队｜想找一位爱做田野访谈的同学',text:'地图和记录表已经能跑了。周三去实习课旁听，想找一位同学一起做访谈、记下大家用不顺的地方。',ref:'field',time:_now-215*60*1000,likes:19,saves:8,reply:[
    {id:'r3',author:'nan',text:'管理学院大三，之前做过两次用户访谈和问卷整理，周三下午有空可以一起去旁听！',time:_now-140*60*1000,likes:7,replies:[
      {id:'r3-1',author:'lin',replyTo:'nan',text:'太好了！晚上把这周的访谈提纲发你一起看～',time:_now-95*60*1000,likes:4}
    ]},
    {id:'r4',author:'club',text:'支持！后面整理访谈记录时可以试试接入我们的卡片归档模板。',time:_now-88*60*1000,likes:5,replies:[]}
  ]},
  {id:'p3',author:'club',kind:'经验分享',title:'同一个主题的读书卡，怎么合并才不丢出处？',text:'试了按题名合并，反倒把不同版次的摘录并在了一起。有人愿意互换一份样例看看吗？',ref:'index',time:_now-19*3600*1000,likes:14,saves:16,reply:[
    {id:'r5',author:'he',text:'给每张摘录加一个「版次 + 页码」联合键，合并时只归并主题标签、保留独立来源数组最稳。',time:_now-14*3600*1000,likes:8,replies:[]}
  ]}
];
const getPost=id=>posts.find(p=>p.id===id);
function refButton(id){const p=getP(id);return p?`<button class="quoted" type="button" data-act="open" data-id="${e(p.id)}" aria-label="查看引用作品：${e(p.title)}">${ic('link',17)}<span class="grow">${e(p.title)}</span>${ic('chevron',14)}</button>`:''}
function sheet(a,l,id='',right=''){return `<button type="button" class="sheetrow" data-act="${e(a)}" data-id="${e(id)}"><span>${e(l)}</span><span class="row meta">${e(right)}${ic('chevron',15)}</span></button>`}
function mine(){return `<header class="bar"><h1>个人中心</h1>${ib('settings','设置','settings')}</header><div class="profilecard">${avatar('me')}<div class="grow"><h2>${e(me.name)} ${badge('me')}</h2><p class="muted">${e(me.school)}</p>${me.bio?`<p>${e(me.bio)}</p>`:''}</div>${btn('profile','编辑资料','edit','','secondary')}</div><div class="profile-shortcuts">${sheet('mentors','导师候选夹','',candidates.size+' 件')}${sheet('certs','身份认证')}${sheet('inbox','我的私信','',Object.keys(threads).length+' 个会话')}${sheet('publish','发布作品')}</div>${profileShelf()}`}
function profile(){return `${top('编辑资料')}<form class="stack" data-form="profile"><label class="field">昵称<input name="name" maxlength="16" value="${e(me.name)}" required></label><label class="field">学院<select name="college">${selectOpts(co,me.school)}</select></label><label class="field">个人简介<textarea name="bio" maxlength="120">${e(me.bio)}</textarea></label><p class="formerror" role="alert"></p><button class="primary" type="submit">保存资料</button></form>`}
const certKinds={student:'学生认证',school:'高校认证',company:'企业认证'};
function certs(){return `${top('身份认证')}${Object.entries(certKinds).map(([k,l])=>sheet('cert',l,k,authStates[k]?'待审核':'未申请')).join('')}`}
function cert(id){const l=certKinds[id];return `${top(l)}${authStates[id]?`<div class="tile"><h2>待审核</h2><p class="meta">${e(authStates[id])}</p></div>`:`<form class="stack" data-form="cert"><label class="field">${id==='company'?'企业名称':'学校名称'}<input name="org" required maxlength="48" placeholder="填写示例名称"></label><label class="field">${id==='student'?'所在学院':'所属部门'}<input name="unit" required maxlength="48"></label><p class="meta">仅演示申请，不收证件、不提交审核。</p><p class="formerror" role="alert"></p><button type="submit" class="primary">预览申请</button></form>`}`}
function inbox(standalone=true){return `${standalone?top('私信'):''}<div class="message-list">${Object.entries(threads).sort((a,b)=>(b[1].at(-1)?.time||0)-(a[1].at(-1)?.time||0)).map(([id,msgs])=>`<button type="button" class="listrow" data-act="dm" data-id="${e(id)}">${avatar(id)}<span class="grow"><span class="name">${e(getA(id).name)}</span> ${badge(id)}<small>${e(msgs.at(-1)?.text||'')}</small></span>${!joinedReads.has(id)?'<span class="dot" aria-label="未读"></span>':ic('chevron',16)}</button>`).join('')}</div>`}
function chat(id){const a=getA(id);return `${top(a.name,badge(id))}<p class="meta">${e(a.school)} · 对话仅保存在本机，不会发送给对方</p><div class="bubbles">${(threads[id]||[]).map(m=>`<p class="bubble ${m.mine?'mine':''}">${e(m.text)}</p>`).join('')}</div><form class="searchform" data-form="message"><input name="text" aria-label="私信内容" maxlength="500" placeholder="写私信"><button type="submit">发送</button></form><p class="formerror" role="alert"></p>`}
function publishPage(p){
  const legacySample = p?.sample && !p.url;
  return `${top(p?'编辑作品':'发布作品')}<form data-form="${p?'edit-work':'publish'}" class="stack work-form"><p class="form-note">作品与上传的封面保存在本机。${legacySample?'原有样例会保留，也可补充体验链接。':'请上传作品封面，并填写可访问的体验或下载链接。'}</p><label class="field">作品名称<input name="title" required maxlength="26" value="${e(p?.title)}"></label><label class="field">一句话介绍<input name="short" required maxlength="65" value="${e(p?.short)}"></label><div class="filterrow"><label class="field">类型<select name="type">${selectOpts(types,p?.type||types[0])}</select></label><label class="field">学院<select name="college">${selectOpts(co,p?.college||me.school)}</select></label></div><label class="field">作品介绍<textarea name="desc" required maxlength="600">${e(p?.desc)}</textarea></label><label class="field">体验或下载地址<input type="url" name="url" inputmode="url" placeholder="https://" maxlength="350" ${legacySample?'':'required'} value="${e(p?.url)}"></label>${publishingFields(p)}<p class="formerror" role="alert"></p><button class="primary" type="submit">${p?'保存修改':'发布到本机'}</button></form>`;
}
const samples={field:['观察笔记','露头呈灰白色，可见层理。岩性未记录。'],poster:['活动标题','周五 · 社团招新'],index:['文献摘录','地质学概论｜观察记录应区分描述与推断。'],bench:['观察对象','薄片 A 与薄片 B'],grid:['讨论时段','周三 15:00—16:00']};
function experience(p){const liveRun=curr().run?.version===versionOf(p)?curr().run:null;if(p.delivery==='android'||p.url){return `${top(p.delivery==='android'?'安卓下载':'在线体验')}<div class="tile"><h2>${e(p.title)}</h2><p class="muted">${e(getA(p.author).name)} · ${p.delivery==='android'?'Android 应用':'网页'}</p></div><div class="section stack"><p class="copy">${p.url?'作者填写的地址':'作者下载地址（示意）'}</p><p class="demoout">${e(p.url||'/releases/huisheng/android-preview.apk')}</p>${p.url?copyButton('url','复制地址',p.id):''}${safeWorkUrl(p.url)?`<a class="primary external-work" data-trial="${e(p.id)}" href="${e(safeWorkUrl(p.url))}" target="_blank" rel="noopener noreferrer">${ic('exit',17)}在浏览器打开</a>`:'<p class="meta">这是示例地址，暂不提供应用下载。</p>'}${btn('feedback','提交试用反馈','note',p.id,'secondary')}</div>`}if(p.author==='me')return `${top('样例演示')}<div class="tile"><h2>${e(p.title)}</h2><p class="meta">作者提供的样例 · v${e(versionOf(p))}</p></div><section class="section"><h3>输入样例</h3><p class="demoout">${e(p.sample)}</p><h3>预期输出</h3><p class="demoout">${e(p.expected||'作者尚未填写')}</p>${btn('feedback','提交试用反馈','note',p.id,'primary')}</section>`;const cfg=samples[p.id];return `${top('在线体验')}<div class="section"><h2>${e(p.title)}</h2><p class="meta">作者入口 · 本地样例</p></div><form data-form="trial" class="stack section"><label class="field">${e(cfg[0])}<textarea name="sample" required maxlength="400">${e(liveRun?.input||p.sample||cfg[1])}</textarea></label><button type="submit" class="secondary">${p.id==='poster'?'预览版式':'运行样例'}</button></form>${liveRun?`<section class="section"><h3>体验结果</h3><div class="demoout">${e(liveRun.output)}</div><div class="detail-tools">${copyButton('result','复制结果',p.id)}${btn('feedback','提交试用反馈','note',p.id,'primary')}</div></section>`:''}`}
function trial(p,input){if(p.id==='field')return `观察描述：${input}\n岩性：待核实\n记录方式：保留原文`;if(p.id==='poster')return `社团招新海报\n${input}\n版式：双色横排`;if(p.id==='index'){const bits=input.split(/[｜|]/);return `题名：${bits[0]}\n摘录：${bits.slice(1).join('｜')||'待补充'}`}if(p.id==='bench')return `对照项目：${input}\n观察栏：纹理 / 边界 / 备注`;return `待确认的小组时段：${input}`}
const motionPref=window.matchMedia('(prefers-reduced-motion:reduce)');
function handleAction(a,id,node){if(a.startsWith('choice-')){operateChoice(node);return}if(a==='copy'){copyRequested(node);return}if(a==='like'){toggleLike(node,id);return}if(a==='filters'){openFilters(node);return}if(a==='cancel-filters'){closeFilters();return}if(a==='clear-filters'){resetFilterDraft();return}if(a.startsWith('forum-')){forumAct(a,id,node);return}switch(a){case 'tab':changeTab(Number(id));break;case 'back':back();break;case 'open':go('detail',id);break;case 'quote':go('newpost',id);break;case 'dm':go('chat',id);break;case 'home-mode':homeMode=id;visibleHome=5;render();break;case 'more':visibleHome+=4;render();break;case 'inbox':case 'publish':case 'ask':case 'profile':case 'certs':go(a);break;case 'experience':case 'review':case 'cert':go(a,id);break;case 'rank':rank=id;render();break;case 'reset':chosenCo=chosenType=chosenTask=query='';render();break;case 'suggest':askText=id;replyFresh=true;render();break;case 'clear-ask-filter':chosenCo=chosenType=chosenTask='';render();break;case 'rate':rating=Number(id);body.querySelectorAll('[data-act=rate]').forEach(el=>{const n=Number(el.dataset.id);el.setAttribute('aria-pressed',String(n===rating));el.querySelector('svg').setAttribute('fill',n<=rating?'currentColor':'none')});announce(rating+' 分');break;}}


