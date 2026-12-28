/* Workspace navigation. Existing lesson and instrument DOM is retained:
   switching views does not rebuild any control, reset a model, or change data. */
(() => {
  'use strict';
  const $ = s => document.querySelector(s);
  const groups = {
    home: {label:'Overview', tabs: [['home','Overview']]},
    atlas: {label:'Reaction index', tabs: [['atlas','Reaction atlas']]},
    learn: {label:'Learning', tabs: [['principles','SORG classification'],['foundations','Quantum foundations'],['reason','Reason through']]},
    tools: {label:'Interactive tools', tabs: [['electron-flow','Electron flow'],['map','Event map'],['compare','Compare codes'],['lab','Orbital lab'],['reaction-lab','Reaction lab']]},
    research: {label:'Research library', tabs: [['model-response','E2 / SN2 comparison'],['rhf-endpoints','RHF endpoints'],['rhf-paths','RHF paths'],['research','Published SN2'],['method','Methods & sources']]}
  };
  const pages = [...document.querySelectorAll('main > section')];
  const studies = ['model-response','rhf-endpoints','rhf-paths'];
  const entry = new Map(Object.entries(groups).flatMap(([group, g])=>g.tabs.map(([id])=>[id,group])));
  const bar = $('.workspace-bar'), sub = $('#workspace-nav'), label = $('#workspace-label');
  const parent = $('#model-response'), comparison = $('#fr-content');
  let active = '';
  const urlHash = () => {
    try { return decodeURIComponent(location.hash.slice(1)); } catch { return ''; }
  };
  function resolve(id) {
    if (!id || id==='home-guide' || id==='main-content') return 'home';
    if (id.startsWith('reaction/')) return active || 'atlas';
    if (id==='computed-evidence') return 'model-response';
    if (entry.has(id)) return id;
    const target = document.getElementById(id);
    const study = target?.closest('#rhf-paths,#rhf-endpoints,#model-response');
    if (study) return study.id;
    const section = target?.closest('main > section');
    return section ? (section.id==='home-guide'?'home':section.id==='computed-evidence'?'model-response':section.id) : (active||'home');
  }
  function activate(id) {
    const page=resolve(id);
    const group=entry.get(page)||'home';
    if (page===active) return page;
    const activeSections=page==='home'?['home','home-guide']:studies.includes(page)?['computed-evidence']:[page];
    pages.forEach(section=>section.hidden=!activeSections.includes(section.id));
    active=page;
    document.body.dataset.workspace=group;
    document.body.dataset.page=page;
    document.querySelectorAll('.primary-nav [data-group]').forEach(link=>{
      if(link.dataset.group===group) link.setAttribute('aria-current','page');
      else link.removeAttribute('aria-current');
    });
    bar.hidden=group==='home'||group==='atlas';
    label.textContent=groups[group].label;
    sub.replaceChildren(...groups[group].tabs.map(([id,text])=>{
      const a=document.createElement('a');a.href='#'+id;a.textContent=text;
      if(id===page) a.setAttribute('aria-current','page');
      return a;
    }));
    // One research module at a time; the nested details remain compatible
    // with older links and each study's existing rendering code.
    if(studies.includes(page)){
      parent.open=true;
      comparison.hidden=page!=='model-response';
      for(const id of studies.slice(1)){
        const detail=document.getElementById(id);
        detail.hidden=page!==id;
        if(page===id) detail.open=true;
      }
    }
    measure();
    return page;
  }
  function focusAnchor(id, {scroll=true}={}) {
    if(id.startsWith('reaction/')) return;
    const el=document.getElementById(id);
    if(el){
      for(let p=el.parentElement;p;p=p.parentElement) if(p.tagName==='DETAILS') p.open=true;
      if(el.tagName==='DETAILS'&&studies.includes(id)) el.open=true;
    }
    if(!scroll) return;
    requestAnimationFrame(()=>{
      // A page or deep anchor scrolls after its formerly hidden ancestors
      // become visible. The modal maintains its own focus and scroll.
      if(id===active && !studies.includes(id)){window.scrollTo({top:0,behavior:'instant'});return;}
      const target=document.getElementById(id);
      (target||document.getElementById(active==='home'?'home':active))?.scrollIntoView({block:'start',behavior:'instant'});
    });
  }
  function route({scroll=true}={}) {
    const id=urlHash();
    if(id.startsWith('reaction/')) { activate(id); return; }
    activate(id);
    focusAnchor(id||'home',{scroll});
  }
  // Capture same-document links before their native fragment navigation,
  // so the browser never tries to scroll to an invisible section.
  document.addEventListener('click', e=>{
    if(e.defaultPrevented||e.button!==0||e.metaKey||e.ctrlKey||e.shiftKey||e.altKey) return;
    const a=e.target.closest('a[href^="#"]');
    if(!a) return;
    const href=a.getAttribute('href');
    const id=href==='#'?'home':href.slice(1);
    if(!document.getElementById(id)) return;
    activate(id);
    if(urlHash()===id){e.preventDefault();focusAnchor(id);}
  },true);
  window.addEventListener('hashchange',()=>route());
  // The existing dialog uses replaceState without hashchange. Restore its
  // original workspace when it returns to the previous fragment.
  $('#reaction-dialog').addEventListener('close',()=>route({scroll:false}));
  const toggle=$('.mobile-filter-toggle'), filters=$('#atlas-filters');
  if(toggle && filters){
    toggle.hidden=false;
    toggle.addEventListener('click',()=>{
      const open=toggle.getAttribute('aria-expanded')!=='true';
      toggle.setAttribute('aria-expanded',String(open));
      toggle.querySelector('span').textContent=open?'−':'+';
      filters.classList.toggle('mobile-open',open);
    });
  }
  // Match fragment scroll offsets to the genuine masthead dimensions.
  const header=$('.header');
  function measure(){
    document.documentElement.style.setProperty('--masthead-height',header.offsetHeight+'px');
    document.documentElement.style.setProperty('--workspace-bar-height',bar.offsetHeight+'px');
  }
  if(typeof ResizeObserver==='function'){
    const ro=new ResizeObserver(measure);ro.observe(header);ro.observe(bar);
  }
  window.addEventListener('resize',measure);
  measure();
  window.SorgNavigation={activate};
  document.documentElement.classList.add('workspace-ready');
  route({scroll:Boolean(location.hash)});
})();
