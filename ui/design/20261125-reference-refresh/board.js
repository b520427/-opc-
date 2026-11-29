(() => {
  'use strict';
  const icons = {
    search:'<circle cx="10" cy="10" r="6.5"/><path d="m15 15 5 5"/>',
    filter:'<path d="M3 6h18M6 12h12M9 18h6"/><circle cx="8" cy="6" r="2" fill="white"/><circle cx="16" cy="12" r="2" fill="white"/>',
    home:'<path d="m3 10 9-7 9 7v10H3z"/><path d="M9 20v-7h6v7"/>',
    forum:'<path d="M4 4h16v13H9l-5 4V4Z"/><path d="M8 9h8M8 13h5"/>',
    detail:'<rect x="5" y="2" width="14" height="20" rx="2"/><path d="M9 7h6M9 11h6M9 15h4"/>',
    profile:'<circle cx="12" cy="7" r="4"/><path d="M4 22v-3a8 8 0 0 1 16 0v3"/>',
    chat:'<path d="M21 11a9 9 0 0 1-9 9c-1.5 0-3-.4-4.2-1L3 21l1.5-4.9A9 9 0 1 1 21 11Z"/><path d="M7 11h.01M12 11h.01M17 11h.01" stroke-width="2.5"/>',
    system:'<path d="M12 3v3M12 18v3M3 12h3M18 12h3"/><circle cx="12" cy="12" r="5"/><path d="m5.5 5.5 2 2m9 9 2 2m0-13-2 2m-9 9-2 2"/>'
  };
  const shot = (file, label, caption, alt) => ({file, label, caption, alt:alt || label});
  const data = [
    {
      id:'search',label:'搜索与输入',icon:'search',kicker:'SEARCH / INPUT',title:'把搜索放回第一操作位。',subtitle:'缩短进入输入的路径；区分输入、历史与筛选，减少容器的重复强调。',scope:'结构重组\n保留搜索能力',
      current:[
        shot('current/search-393.png','默认状态','标题、吉祥物、搜索框、分类和历史卡分占多层；空历史仍有较大的独立底板。','当前搜索页：顶部标题与吉祥物，下一行搜索框与分类'),
        shot('current/search-focus-393.png','输入聚焦','焦点截图没有出现旧式粗蓝方框；后续重点是统一输入边界，避免边框、底板和焦点重复。','当前搜索输入聚焦截图')
      ],
      reference:[shot('references/ref-04.jpg','搜索页面','返回、输入、搜索同在一行；历史与推荐按标题分区，输入承担首屏主任务。','观猹搜索参考截图：顶端一行搜索，下面历史和热门搜索')],
      observations:[
        ['首屏任务被分散','当前标题和吉祥物在输入上方；搜索、类型和空历史卡各有较强容器。','建议将返回、输入、提交并为一行。初始页按历史、编辑推荐分区，结果直接接在类型栏下。'],
        ['“清空”需要明确对象','清输入、删历史、清条件是三种动作，不能靠同一按钮混用。','输入清空放框内；历史清空放历史标题侧；筛选条件独立可移除。键盘焦点仍需清楚。'],
        ['同类控件已有字号差异','运行时实测：搜索分类为 12px，广场同类分类为 14px。相同任务呈现两套密度。','统一交互文字的字重、字号和基线；建议用“搜索”命名，避免将本地匹配说成模型能力。']
      ],
      preserve:'历史单删/清空、类型与完整筛选、结果高亮、中文输入法保护、广场携带条件、返回位置。',
      boundary:'新方案建议搜索作为独立任务页隐藏主 dock，返回后恢复来源与滚动，尚未实施。聚焦图不能证明所有浏览器表现；字号来自本地运行时实测记录。'
    },
    {
      id:'filter',label:'分类与筛选',icon:'filter',kicker:'DIRECTORY / FILTER',title:'用层级区分选择，而不是更多胶囊。',subtitle:'类型决定看什么，排序决定先看谁，周期补充统计范围；三者需要不同的视觉权重。',scope:'组件重组\n保留数据语义',
      current:[
        shot('current/discover-393.png','作品广场','类型、排序、筛选与周期同时出现在封面上方；选中底板与文字标记的形式较多。','当前广场截图：搜索、多层筛选和双列作品'),
        shot('current/filters-393.png','筛选展开','学院选项套在字段边框内，字段再放入大弹层；选项与边框层次可再精简。','当前筛选弹层：学院选项、类型、用途与底部查看按钮')
      ],
      reference:[
        shot('references/ref-06.jpg','列表结构','类型按钮、排序与列表形成主次；列表主要靠信息排列与分隔线建立秩序。','观猹产品图鉴参考：类型排序与单列产品列表'),
        shot('references/ref-07.jpg','类型菜单','单层选项列表以勾选表示当前值，避免每个选项都套独立底板。','观猹类型下拉参考：单层选项与勾选标记')
      ],
      observations:[
        ['类型与排序过于接近','当前两个区域都有图标与强调底板，容易让不同维度看起来像同级频道。','类型用主文字栏；排序为次操作；周期靠近结果数；筛选保持独立入口和条件数量。'],
        ['展开菜单需要减层','学院选择同时有外框、字段框、选项框与选中底色。','借鉴参考的单层菜单与固定勾选位置。触摸区域保持充足，不靠压缩字号提高密度。'],
        ['保留双列作品的优势','参考是单列产品目录，我们的封面更适合继续在双列展示。','借鉴其层次，不强改栏目与卡片类型。统一标题行数、作者和指标基线。']
      ],
      preserve:'全部/智能体/网页/工作流/Skill/安卓应用；学院/类型/用途；7/30天；草稿、取消、重置、应用和横向位置。',
      boundary:'参考菜单截图只能证明展开形态，不能证明其手势和转场。新增列表/网格切换并非本轮默认功能。'
    },
    {
      id:'home',label:'首页与内容',icon:'home',kicker:'HOME / CONTENT',title:'品牌有位置，内容也要尽早出现。',subtitle:'保留蓝色 IP 推荐区，让推荐、最新和排行清楚接住用户的下一步。',scope:'现有品牌保留\n内容层级优化',
      current:[shot('current/home-393.png','首页','当前蓝色龙形 IP 与封面形成鲜明品牌；hero、分段底板和作品卡都较强，需校准权重。','当前首页截图：蓝色龙吉祥物和双列作品推荐')],
      reference:[shot('references/ref-02.jpg','推荐内容','推荐展示与社区帖子使用不同结构；作者、标题、摘要、关联产品和操作从上到下清楚排列。','观猹首页推荐参考：推荐产品和下方社区帖子')],
      observations:[
        ['保留自己的品牌识别','当前龙形 IP 与蓝色作品视觉已经建立辨识，不需要换成参考的绿色和熊。','保留首页主 IP，收敛高光、阴影与大底板，让推荐分段和作品内容承担操作导向。'],
        ['作品和文章应各有结构','参考用身份、正文、关联内容、操作组织帖子；这与作品卡职责不同。','作品突出封面和用途，讨论突出作者与正文。混排时用结构区分，不再增加一组颜色标签。'],
        ['统计需要贴合来源','当前样例作品有试用数字，不等于真实平台实时热度。','保留已有排行与周期，把数据范围标清楚；不补评分、关注动态或全网热门。']
      ],
      preserve:'推荐/最新/排行；人气/上升/新作；7/30天；搜索、私信、精选作品入口和讨论入口。',
      boundary:'没有照搬参考的“关注”频道。截图中的轮播指示器不能证明轮播手势、自动播放时序或点击转场。'
    },
    {
      id:'forum',label:'论坛与文章',icon:'forum',kicker:'FORUM / READING',title:'先读内容，再进行互动。',subtitle:'保留已经清楚的帖子结构，把字形、行距、引用作品和操作区统一到同一阅读节奏。',scope:'现有结构精修\n完整保留讨论',
      current:[shot('current/forum-393.png','社区帖子','当前已按作者、标题、正文、关联作品、互动排列；主要差异在字形密度、行距和操作视觉一致性。','当前论坛截图：多个帖子含关联作品和互动按钮')],
      reference:[
        shot('references/ref-02.jpg','帖子层级','作者、文章标题、正文、关联产品与操作形成连续阅读顺序，可参考其主次关系。','观猹推荐流中的社区帖子结构'),
        shot('references/ref-03.jpg','社区聚合','此图展示活动与话题的聚合；仅参考分区密度，不把活动榜单和数据移植进我们的论坛。','观猹社区广场：活动横幅、榜单入口和热门话题')
      ],
      observations:[
        ['无需推倒已有内容顺序','当前帖子已具备清楚的基本顺序，不应为了“像参考”搬入活动和话题榜。','保留作者、正文、关联作品与操作；重点统一正文行高、标题字重、图片间距和引用卡样式。'],
        ['已核实：一个词混用两套字形','运行时记录显示“互动”两个字分别由圆体和正文体渲染；Round 字体子集缺少“互”。','先修字体覆盖与回退，再收敛标题和标签角色。不能只查 CSS 字体名，就认定实际字形一致。'],
        ['两级分类要能一眼分辨','社区/私信/互动是主要分段，讨论类型是内容筛选。','保留现有层次，控制字号和强调幅度。配图与关联作品缺省时自然收拢，不留下占位。']
      ],
      preserve:'社区/私信/互动；三类讨论；配图、关联作品、回复、点赞、作者私信；标题/正文限制与本机草稿。',
      boundary:'不新增未经实现的关注关系、活动报名或全站通知。截图不能证明滚动吸顶和回复栏的键盘行为。'
    },
    {
      id:'detail',label:'作品详情',icon:'detail',kicker:'DETAIL / ACTION',title:'先说明作品，再邀请体验。',subtitle:'将身份、简介、视觉内容与主要操作排出优先级，让版本和试用反馈依然可达。',scope:'信息顺序重组\n试用链路保留',
      current:[shot('current/detail-393.png','作品详情','封面与 IP 先出现，身份卡叠在图片上；统计与次操作各有大底板，首屏层次较多。','当前作品详情截图：封面、吉祥物、作品信息、指标和操作')],
      reference:[shot('references/ref-08.jpg','产品详情','身份与介绍在视觉内容之前；收藏分享收拢，底部主次操作明确，暂无评分也直接说明。','观猹产品详情参考：身份简介优先、图片展示和底部主操作')],
      observations:[
        ['作品身份应先被读到','当前封面、吉祥物与叠加身份卡占据首屏上半部，信息在多个表面间切换。','先名称、作者、类型与一句简介，再展示封面。IP 缩为局部辅助，不抢作品主体。'],
        ['底部有两层固定操作','收藏、赞同、复制、引用分成多块；底部任务栏和四导航又占两层空间。','新方案建议详情隐藏主 dock，只留一组体验与作者私信行动栏；返回恢复主导航与来源位置。'],
        ['没有数据也能成立','参考展示“暂无评分”，不以填满指标追求完成感。','沿用现有真实样例/本机范围。档案、版本、反馈、评分都保留，无数据按事实呈现。']
      ],
      preserve:'作者与学院、来源许可、输入输出样例、版本、试用反馈、评分评论、导师候选、收藏分享和安全体验链接。',
      boundary:'隐藏详情 dock 是待实施的新策略，需回归返回、深链和聊天卡跳转。本轮未改变产品行为；参考没有我们的版本复测链路，仍需完整保留。'
    },
    {
      id:'profile',label:'资料与表单',icon:'profile',kicker:'PROFILE / FORM',title:'让字段成为页面主体。',subtitle:'保留熟悉的品牌，减少“表单套卡片”；把标签、约束、计数与保存状态放在用户需要的位置。',scope:'字段与状态设计\n不新增账号规则',
      current:[
        shot('current/profile-393.png','编辑资料','头像和较大的 IP 占据输入上方；昵称与学院套在一张卡里，简介又是一张卡。','当前编辑资料截图：头像吉祥物、昵称学院简介和保存'),
        shot('current/profile-focus-393.png','字段聚焦','当前聚焦是细蓝边界；可以继续收敛外层底板，但必须保留可辨识的键盘焦点。','当前昵称字段聚焦截图'),
        shot('current/mine-393.png','个人中心','身份、工具入口、作品空间分组已成立；不增加虚构粉丝和关注数字。','当前个人中心截图：资料、导师候选、认证、私信和作品空间')
      ],
      reference:[shot('references/ref-10.jpg','编辑资料','字段名、输入、规则和计数各有位置；取消与保存的职责清楚。头像和封面能力不直接移植。','观猹编辑资料参考：头像封面和字段规则计数')],
      observations:[
        ['输入不需要每层都套卡','当前资料区有大卡边缘、字段边缘和聚焦边缘，多层容器带来装饰负担。','以标签、间距和分组线组织表单。编辑页建议隐藏主 dock、缩小 IP，让字段与保存成为任务主体。'],
        ['保存应展示真实状态','参考的保存按钮有不可用状态，说明状态也是设计的一部分。','明确未修改、已修改、校验错误、处理与失败；错误贴近字段。取消时如何保留草稿也需定义。'],
        ['借鉴布局，不复制业务规则','参考有封面、头像、用户名和修改次数限制，当前项目没有这些能力。','只设计昵称16字、学院、简介120字等已有规则。头像上传若要加入，应单独立项。']
      ],
      preserve:'昵称、学院、简介、设置；我的作品/点赞/收藏/足迹；导师候选、认证与私信入口。',
      boundary:'编辑页隐藏主 dock 属于新方案，需回归未保存离开、键盘和返回恢复。头像上传、个人封面、用户名唯一性和修改次数限制均未新增。'
    },
    {
      id:'chat',label:'消息与分享',icon:'chat',kicker:'MESSAGING / CONTINUITY',title:'保护完整链路，不只换一个发送框。',subtitle:'这里是本项目两级界面对照。提供的参考图没有聊天页面，不能把无关图当成聊天参考。',scope:'既有能力保护\n外部证据另列',
      current:[shot('current/inbox-393.png','私信列表','当前私信列表是进入会话的入口；头像、摘要与时间需保持稳定基线。','当前私信列表截图')],
      reference:[shot('current/chat-393.png','聊天页面','这是本项目会话页面，不是外部产品参考。图片、作品与分享链路已存在于当前源码。','当前聊天页面截图')],
      referenceHeading:'本项目 · 会话',sourceOverride:'CURRENT',observations:[
        ['列表与会话是一条流程','两张图分别展示私信入口与会话，不应设计成两套互不相干的组件。','统一身份、时间和摘要语义；进出会话恢复滚动与草稿，键盘打开后输入和最后一条消息仍可达。'],
        ['附件能力已经存在','当前源码已有图片选择、预览、附言，以及我的/全部作品选择和卡片发送。','下一轮复用这些能力，检查预览、错误、取消和返回，避免回退成只有文本发送。'],
        ['分享结果必须真实','应用内消息为本机预览；微信/朋友圈有演示流程，系统分享依赖浏览器能力。','不画已读、送达或“对方在线”。复制失败可手动完成，取消不能提示分享成功。']
      ],
      preserve:'文字、图片、作品卡、表情、附件预览、存储失败回滚、分享确认、系统分享与链接复制、会话位置恢复。',
      boundary:'右侧同样是当前项目截图。聊天/分享的外部产品研究需要单独证据；本页不能证明抖音、微博或微信的原始行为。'
    },
    {
      id:'system',label:'IP 与导航',icon:'system',kicker:'BRAND / NAVIGATION',title:'角色有情境，导航有稳定基准。',subtitle:'保留自己的龙形 IP 和蓝色品牌；参考的是角色参与方式，不是照搬外形与颜色。',scope:'品牌保持\n动效需样机验证',
      current:[
        shot('current/home-393.png','首页 IP','首页主 IP 有品牌辨识；下方导航与中央发布建立主要路径。','当前首页和底部导航截图'),
        shot('current/mine-393.png','个人 IP','个人页已有不同姿态；下一轮检查动作与任务是否匹配，以及是否挤压资料。','当前个人页的龙形吉祥物和导航'),
        shot('current/discover-393.png','导航基准','切换页面时底部位置应稳定；弹层、输入与滚动恢复不能误触收放。','当前广场与底部导航截图')
      ],
      reference:[shot('references/ref-03.jpg','情境使用','不同入口配有不同角色姿态，IP服务于具体功能。参考的绿色与熊形象不迁入本项目。','观猹社区参考：不同功能卡上的熊形吉祥物')],
      observations:[
        ['IP 按任务分配角色','重复把大吉祥物放在搜索、编辑、详情，会消耗用户进入任务的空间。','首页保留主形象；空状态和少量入口用情境动作；表单和阅读区优先让出空间。'],
        ['根页与任务页职责分开','四根页需要稳定的导航基准；搜索、编辑和详情的任务不必一直与四导航竞争。','新策略：四根页保留 dock；独立任务页隐藏，详情保留一组行动栏。返回选中项、滚动和深链必须回归。'],
        ['动作不是同一种跳动','当前源码已经为各导航定义不同短动效，不需要凭静态参考重新猜一套。','后续在样机上校准轨迹、节奏和打断；减少动态模式仍能理解选中状态。']
      ],
      preserve:'首页/广场/论坛/个人中心四导航；加号发布两种内容；每页路由与位置；蓝色品牌、现有龙形IP。',
      boundary:'静态截图无法证明图标跳动、星球光环旋转、手势阈值和转场曲线。本轮不宣称完成原产品动效复刻。'
    }
  ];
  const tabs = document.getElementById('theme-tabs');
  const panel = document.getElementById('review-panel');
  const dialog = document.getElementById('image-dialog');
  let selected = data[0];
  let variants = {current:0,reference:0};
  let lastTrigger = null;
  const text = (id,value) => { document.getElementById(id).textContent = value; };
  const svg = name => `<svg viewBox="0 0 24 24" aria-hidden="true">${icons[name] || icons.detail}</svg>`;

  data.forEach(topic => {
    const button = document.createElement('button');
    button.type='button';
    button.id=`tab-${topic.id}`;
    button.className='theme-tab';
    button.setAttribute('role','tab');
    button.setAttribute('aria-controls','review-panel');
    button.setAttribute('aria-selected','false');
    button.tabIndex=-1;
    button.dataset.theme=topic.id;
    button.innerHTML=`<span class="nav-icon">${svg(topic.icon)}</span><span class="nav-label"></span><span class="tab-dot" aria-hidden="true"></span>`;
    button.querySelector('.nav-label').textContent=topic.label;
    button.addEventListener('click',()=>selectTopic(topic.id,true));
    tabs.append(button);
  });

  function updateShot(kind) {
    const items=selected[kind];
    const item=items[variants[kind]];
    const image=document.getElementById(`${kind}-image`);
    image.src=item.file;
    image.alt=item.alt;
    image.removeAttribute('width');
    image.removeAttribute('height');
    document.getElementById(`${kind}-open`).setAttribute('aria-label',`放大${kind==='current'?'当前':'对照'}原图：${selected.label} · ${item.label}`);
    text(`${kind}-caption`,item.caption);
    text(`${kind}-source`,kind==='current'?'393 × 852':selected.sourceOverride||item.file.match(/ref-\d+/)?.[0].toUpperCase()||'参考图');
    const controls=document.getElementById(`${kind}-variants`);
    controls.replaceChildren();
    if(items.length===1) {
      const span=document.createElement('span');
      span.className='single-state';
      span.textContent=item.label;
      controls.append(span);
    } else {
      items.forEach((entry,index)=>{
        const button=document.createElement('button');
        button.type='button';
        button.textContent=entry.label;
        button.setAttribute('aria-pressed',String(index===variants[kind]));
        button.addEventListener('click',()=>{
          variants[kind]=index;
          updateShot(kind);
          controls.children[index]?.focus({preventScroll:true});
          text('review-status',`已显示${selected.label}：${entry.label}`);
        });
        controls.append(button);
      });
    }
    image.onload=()=>{ image.closest('.shot-window').scrollTop=0; };
  }

  function selectTopic(id,writeHash=false) {
    const found=data.find(topic=>topic.id===id);
    if(!found)return;
    selected=found;
    variants={current:0,reference:0};
    for(const tab of tabs.children) {
      const active=tab.dataset.theme===id;
      tab.setAttribute('aria-selected',String(active));
      tab.tabIndex=active?0:-1;
    }
    panel.setAttribute('aria-labelledby',`tab-${id}`);
    text('topic-kicker',selected.kicker);
    text('topic-title',selected.title);
    text('topic-subtitle',selected.subtitle);
    text('topic-scope',selected.scope.replace('\n',' · '));
    text('reference-heading',selected.referenceHeading||'参考结构');
    text('preserve-copy',selected.preserve);
    text('topic-boundary',selected.boundary);
    const area=document.getElementById('observations');
    area.replaceChildren();
    selected.observations.forEach(([heading,observation,recommendation],index)=>{
      const article=document.createElement('article');
      article.className='observation-item';
      const h=document.createElement('h4');
      const number=document.createElement('span');
      number.className='point-index';
      number.textContent=String(index+1).padStart(2,'0');
      number.setAttribute('aria-hidden','true');
      h.append(number,document.createTextNode(heading));
      const p=document.createElement('p');
      p.textContent=observation;
      const next=document.createElement('p');
      next.className='recommendation';
      next.textContent=recommendation;
      article.append(h,p,next);
      area.append(article);
    });
    updateShot('current');
    updateShot('reference');
    text('review-status',`当前审查主题：${selected.label}`);
    if(writeHash)history.replaceState(null,'',`#${id}`);
  }

  tabs.addEventListener('keydown',event=>{
    if(!['ArrowDown','ArrowUp','ArrowLeft','ArrowRight','Home','End'].includes(event.key))return;
    event.preventDefault();
    let index=data.findIndex(topic=>topic.id===selected.id);
    if(event.key==='Home')index=0;
    else if(event.key==='End')index=data.length-1;
    else index=(index+(['ArrowDown','ArrowRight'].includes(event.key)?1:-1)+data.length)%data.length;
    selectTopic(data[index].id,true);
    tabs.children[index].focus();
  });
  const media=matchMedia('(max-width:760px)');
  const orientation=()=>tabs.setAttribute('aria-orientation',media.matches?'horizontal':'vertical');
  media.addEventListener('change',orientation);
  orientation();

  function openImage(kind) {
    const item=selected[kind][variants[kind]];
    lastTrigger=document.activeElement;
    const title=`${selected.label} · ${item.label}`;
    text('image-dialog-title',title);
    const image=document.getElementById('dialog-image');
    image.src=item.file;
    image.alt=item.alt;
    document.getElementById('image-original').href=item.file;
    dialog.classList.remove('actual-pixels');
    text('zoom-toggle','实际像素');
    document.getElementById('zoom-toggle').setAttribute('aria-pressed','false');
    dialog.showModal();
    document.getElementById('image-close').focus({preventScroll:true});
  }
  ['current','reference'].forEach(kind=>document.getElementById(`${kind}-open`).addEventListener('click',()=>openImage(kind)));
  document.getElementById('image-close').addEventListener('click',()=>dialog.close());
  document.getElementById('zoom-toggle').addEventListener('click',event=>{
    const actual=dialog.classList.toggle('actual-pixels');
    event.currentTarget.setAttribute('aria-pressed',String(actual));
    event.currentTarget.textContent=actual?'适配屏幕':'实际像素';
    document.querySelector('.dialog-image-area').scrollTo(0,0);
  });
  dialog.addEventListener('click',event=>{
    if(event.target!==dialog)return;
    const r=dialog.getBoundingClientRect();
    if(event.clientX<r.left||event.clientX>r.right||event.clientY<r.top||event.clientY>r.bottom)dialog.close();
  });
  dialog.addEventListener('close',()=>lastTrigger?.isConnected&&lastTrigger.focus({preventScroll:true}));
  window.addEventListener('hashchange',()=>selectTopic(location.hash.slice(1)));
  selectTopic(data.some(topic=>topic.id===location.hash.slice(1))?location.hash.slice(1):'search');
})();
