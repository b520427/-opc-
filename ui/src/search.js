const popularQueries = ['整理野外实习记录', '做一张招新海报', '给访谈录音分段', '整理文献摘录'];
let searchHistory = [];
let searchSequence = 0;
const isSearchRoute = () => ['search','search-results'].includes(curr().page);

function filtersInUse() {
  if (isSearchRoute()) return curr();
  if (curr().page === 'home') return homeFilters;
  return {college:chosenCo, type:chosenType, task:chosenTask};
}
function applyDirectoryFilters(college, type, task) {
  if (isSearchRoute()) Object.assign(curr(), {college, type, task});
  else { chosenCo=college; chosenType=type; chosenTask=task; }
  render(); body.scrollTop=0;
}
function openGlobalSearch() {
  if (curr().page === 'search-results') { editSearch(); return; }
  if (curr().page !== 'search') {
    const fromPlaza = curr().page === 'discover';
    remember();
    routes[active].push({page:'search',id:'',searchId:`input-${Date.now()}-${++searchSequence}`,q:'',draft:'',college:fromPlaza?chosenCo:'',type:fromPlaza?chosenType:'',task:fromPlaza?chosenTask:''});
    scrollPositions.delete(routeKey()); render();
  }
  body.querySelector('[name=q]')?.focus({preventScroll:true});
}
function focusSearchInput() {
  const focus = () => {
    const field = body.querySelector(searchInputSelector);
    if (curr().page !== 'search' || !field) return false;
    field.focus({preventScroll:true});
    return true;
  };
  if (focus()) return;
  const observer = new MutationObserver(() => { if (focus()) observer.disconnect(); });
  observer.observe(body,{childList:true});
  setTimeout(() => observer.disconnect(),1500);
}
function editSearch() {
  if (curr().page !== 'search-results') { focusSearchInput(); return; }
  const result = curr(), previous = routes[active].at(-2);
  if (previous?.page === 'search') {
    backWithRouteUpdate({draft:result.q,college:result.college,type:result.type,task:result.task},focusSearchInput);
  } else {
    remember();
    routes[active].push({...result,page:'search',draft:result.q,searchId:`input-${Date.now()}-${++searchSequence}`});
    render(); focusSearchInput();
  }
}
function runSearch(text, clearOnly = false) {
  const q = text.trim().slice(0,100);
  if (clearOnly || !q) {
    curr().draft=q; render(); focusSearchInput();
    if (!q && !clearOnly) announce('请输入作品名、作者或关键词');
    return;
  }
  const source = curr();
  source.draft=q;
  const filters = {college:source.college || '',type:source.type || '',task:source.task || ''};
  searchHistory=[q,...searchHistory.filter(term=>term!==q)].slice(0,10); saveWorkspace();
  body.querySelector(searchInputSelector)?.blur();
  remember();
  routes[active].push({page:'search-results',id:'',searchId:`results-${Date.now()}-${++searchSequence}`,q,draft:q,sort:'relevance',...filters});
  scrollPositions.delete(routeKey());
  render(); body.scrollTop=0;
  const outcome = body.querySelector('[data-search-outcome]');
  outcome?.focus({preventScroll:true});
  announce(outcome?.getAttribute('aria-label') || '搜索结果');
}
function searchPage() { return ''; } // The reading module owns the page template.
function searchAction(action,id) {
  switch(action) {
    case 'search-term':runSearch(id);break;
    case 'clear-query':runSearch('',true);break;
    case 'edit-search':editSearch();break;
    case 'search-sort':
      if (!['relevance','new','hot'].includes(id) || curr().page !== 'search-results') break;
      curr().sort=id; render(); body.scrollTop=0;
      body.querySelector(`[data-act="search-sort"][data-id="${id}"]`)?.focus({preventScroll:true});
      break;
    case 'clear-search-filters':
      Object.assign(curr(),{college:'',type:'',task:''}); render(); body.scrollTop=0;
      body.querySelector('[data-act=filters]')?.focus({preventScroll:true});
      break;
    case 'forget-term': {
      const index = searchHistory.indexOf(id);
      searchHistory = searchHistory.filter(t => t !== id);
      saveWorkspace(); render();
      const tokens = body.querySelectorAll('.history-token [data-act=forget-term]');
      (tokens[Math.min(index,tokens.length-1)] || body.querySelector(searchInputSelector))?.focus({preventScroll:true});
      announce('已删除这条搜索记录');
      break;
    }
    case 'forget-all':
      searchHistory=[];saveWorkspace();render();
      body.querySelector(searchInputSelector)?.focus({preventScroll:true});
      announce('已清空搜索记录');
      break;
    case 'reset-search':editSearch();break;
    default:return false;
  }
  return true;
}
const searchInputSelector = 'form[data-form="search"] input[name=q]';
body.addEventListener('input', event => {
  const input = event.target;
  if (!input.matches(searchInputSelector)) return;
  curr().draft = input.value;
  const clear = input.form.querySelector('[data-act="clear-query"]');
  if (clear) clear.hidden = !input.value;
});

// Keep candidate selection inside the IME. The shell also uses Escape to go back.
body.addEventListener('compositionstart', event => {
  if (event.target.matches(searchInputSelector)) event.target.form.dataset.composing = 'true';
});
body.addEventListener('compositionend', event => {
  if (event.target.matches(searchInputSelector)) delete event.target.form.dataset.composing;
});
body.addEventListener('keydown', event => {
  const input = event.target;
  if (!input.matches(searchInputSelector) || !['Enter','Escape'].includes(event.key)) return;
  if (event.isComposing || event.keyCode === 229 || input.form.dataset.composing) {
    event.stopPropagation();
    return;
  }
  if (event.key === 'Escape' && input.value) {
    event.preventDefault();
    event.stopPropagation();
    runSearch('', true);
  }
});
body.addEventListener('submit', event => {
  if (event.target.dataset.form === 'search' && event.target.dataset.composing) {
    event.preventDefault();
    event.stopPropagation();
  }
});

