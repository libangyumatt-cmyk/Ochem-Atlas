// The same mapped graphs power the comparison, practice reader and print diagrams.
(function () {
  'use strict';
  const data = window.SorgFlowData;
  if (!data) return;
  const {events,artwork} = data, catalog = window.SORG;
  const escape = text => String(text).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const all = (node, selector) => [...node.querySelectorAll(selector)];
  const keyFor = (slug,index) => `${slug}:${index}`;
  const has = (slug,index) => Boolean(events[keyFor(slug,index)]);
  const reactions = new Map(catalog.reactions.map(r=>[r.id,r]));
  const split = key => {
    const [id,index] = key.split(':');
    return [reactions.get(id),Number(index)];
  };
  const presets = [
    // The initial pair follows the two SORG orbital-interaction codes.
    ['e2:0','diels-alder:0','E2 / Diels–Alder',
     'Both use three pairs in one event. E2 couples a base and a departing group. Diels–Alder closes a cyclic array of six electrons. The O digit separates these models.'],
    ['sn2:0','carbonyl-add:0','SN2 / C=O',
     'Both start with donor–acceptor overlap. In SN2 a leaving group departs. In the formal hydride example a π pair moves onto oxygen as carbon becomes tetrahedral.'],
    ['e1:1','e2:0','E1 / E2',
     'The same 1133 label covers both alkene-forming events. In E1, chloride has already left. In E2, C–Br cleavage is part of the event.'],
    ['alkene-bromination:1','bromolactonization:1','Two ring openings',
     'Both open a bromonium ion. External bromide makes a dibromide on the left. A tethered carboxylate closes a lactone on the right.'],
    ['radical-combine:0','radical-disproportionation:0','Radical termination',
     'Two fishhooks can form one bond. In disproportionation the two radicals also divide the electrons of a C–H bond, making both an alkane and an alkene.'],
    ['amine-electron-transfer:0','thiol-ene:1','Electron or H atom?',
     'One electron passes from the amine to the N-oxyl radical. No bond changes. In the thiol chain an H nucleus also changes partners. The existing codebook lacks a full code for the electron-only step.'],
    ['imine-formation:5','enamine-formation:5','Imine / Enamine',
     'An N–H proton can leave the first iminium ion, retaining C=N. The second has no N–H bond. Removing an α proton creates C=C while the C=N pair returns to nitrogen.']
  ];

  function symbol(ev,i) {
    const label = ev.atoms[i-1];
    return (label==='Ph'?'Ph':label.match(/^[A-Z][a-z]?/)[0])+i;
  }
  function order(frame,[a,b]) {
    return frame.bonds.find(([u,v])=>a===u && b===v)?.[2]||0;
  }
  function pool(ev,site,source,n) {
    if(ev.exchange) return `${symbol(ev,site[0])} ${source?'lone pair':'singly occupied orbital'}`;
    if (site.length===1) return `${symbol(ev,site[0])} ${n===1?'radical':'lone pair'}`;
    const kind=order(source?ev.start:ev.end,site)>1?'π':'σ';
    return `${kind}(${site.map(i=>symbol(ev,i)).join('–')})`;
  }
  function flowLabel(ev,[from,to,n]) {
    return `${pool(ev,from,true,n)} → ${pool(ev,to,false,n)}`;
  }
  const net = q => q===0?'0':q<0?'−'+Math.abs(q):'+'+q;
  function ledger(ev) {
    const bonds = new Map([...ev.start.bonds,...ev.end.bonds].map(([a,b])=>[a+'-'+b,[a,b]]));
    const changes = [...bonds.values()].filter(p=>order(ev.start,p)!==order(ev.end,p));
    const rows = changes.map(pair=>`<li><b>${pair.map(i=>symbol(ev,i)).join('–')}</b> ${order(ev.start,pair)} → ${order(ev.end,pair)}</li>`);
    ev.atoms.forEach((_,i)=>{
      const site=i+1,a=ev.start.charges[site]||0,b=ev.end.charges[site]||0;
      if(a!==b) rows.push(`<li><b>${symbol(ev,site)} charge</b> ${net(a)} → ${net(b)}</li>`);
      const l=ev.start.radicals.includes(site),r=ev.end.radicals.includes(site);
      if(l!==r) rows.push(`<li><b>${symbol(ev,site)}</b> ${r?'gains':'loses'} radical</li>`);
    });
    return `<details class="flow-ledger"><summary>Bond orders &amp; charges · net ${net(ev.start.net)} → ${net(ev.end.net)}</summary>
      <ul>${rows.join('')}</ul>
      <p>Integers are Lewis bond orders. Atom IDs include fixed H groups with their parent atom. Moving H has its own ID. Only donor lone pairs are shown.</p></details>`;
  }
  function description(ev,phase) {
    return phase==='before'?ev.left:phase==='after'?ev.right:
      ev.left+'. '+ev.arrows.map(a=>flowLabel(ev,a)).join('. ')+'.';
  }
  function controls(practice=false) {
    return `<div class="flow-controls">
      <div class="flow-phases" role="group" aria-label="Drawing state">
        <button data-phase="before">Before</button><button data-phase="flow">Arrows</button><button data-phase="after">After</button>
      </div>
      <button class="flow-play" data-action="play"><span aria-hidden="true">▶</span> Play</button>
      <button data-action="map" aria-pressed="true">Atom IDs</button>
      ${practice?'<button data-action="practice" aria-pressed="false">Try it</button>':''}
    </div>`;
  }
  const legend = ev => ev.exchange?'One electron changes sites':ev.arrows[0][2]===1?'1 e⁻ per fishhook':'2 e⁻ per arrow';

  function renderView(box,key,phase,maps,active,playing) {
    const ev=events[key],post=phase==='after';
    box.dataset.phase=phase;
    box.classList.toggle('is-playing',playing);
    box.innerHTML=`<svg class="flow-molecule" viewBox="0 0 520 290" role="img" aria-label="${escape(description(ev,phase))}">
      ${artwork[key][post?1:0]}</svg>`;
    const svg=box.querySelector('svg');
    svg.querySelector('.flow-maps').style.display=maps?'':'none';
    const groups=all(svg,'[data-flow-index]');
    for(const [i,g] of groups.entries()) {
      if(phase==='before')g.style.display='none';
      if(active!=null && active!==i)g.classList.add('flow-muted');
      if(playing) {
        const line=g.querySelector('.flow-curve');
        line.setAttribute('pathLength','1');
        // All paths begin on the same rendering frame. No single-arrow intermediates.
        line.classList.add('flow-drawing');
      }
    }
    if(active!=null) {
      const [a,b]=ev.arrows[active];
      const emphasize=post?b:a;
      const target = emphasize.length===1?`[data-atom="${emphasize[0]}"]`:`[data-bond="${emphasize.join('-')}"]`;
      svg.querySelector(target)?.classList.add('flow-hot');
      for(const id of new Set(phase==='before'?a:[...a,...b])) svg.querySelector(`[data-badge="${id}"]`)?.classList.add('flow-hot');
    }
  }
  function player(root,draw) {
    const state={phase:'flow',maps:true,active:null,playing:false};
    let timer;
    function stop() {
      clearTimeout(timer);
      state.playing=false;
    }
    function update() {
      for(const b of all(root,'[data-phase]')) {
        if(b.tagName==='BUTTON') b.setAttribute('aria-pressed',String(b.dataset.phase===state.phase));
      }
      root.querySelector('[data-action="map"]').setAttribute('aria-pressed',String(state.maps));
      root.querySelector('[data-action="play"]').innerHTML=state.playing?'Stop':'<span aria-hidden="true">▶</span> Play';
      draw(state);
    }
    function change(values) {
      stop();
      Object.assign(state,values);
      update();
    }
    function play() {
      if(state.playing){change({phase:'flow'});return;}
      Object.assign(state,{phase:'flow',active:null,playing:true});
      update();
      timer=setTimeout(()=>{
        if(!root.isConnected)return;
        change({phase:'after'});
      },1800);
    }
    all(root,'button[data-phase]').forEach(b=>b.addEventListener('click',()=>change({phase:b.dataset.phase})));
    root.querySelector('[data-action="map"]').addEventListener('click',()=>change({maps:!state.maps}));
    root.querySelector('[data-action="play"]').addEventListener('click',play);
    return {state,change,stop,update};
  }

  function compare(root,open) {
    const options = Object.keys(events).map(key=>{
      const [r,i]=split(key);
      return `<option value="${key}">${escape(r.name)}${r.steps.length>1?' · '+(i+1)+'. '+escape(r.steps[i].title):''}</option>`;
    }).join('');
    root.innerHTML=`<div class="flow-presets" role="group" aria-label="Comparison examples">
        ${presets.map(([, ,name],i)=>`<button data-preset="${i}">${name}</button>`).join('')}</div>
      <div class="flow-workbench">
        ${controls()}
        <div class="flow-duo">${['Left','Right'].map((side,i)=>`<article class="flow-pane">
          <div class="flow-model"><select aria-label="${side} event" data-model="${i}">${options}</select><div class="flow-code"></div></div>
          <div class="flow-view"></div>
          <div class="flow-pane-meta"><span></span><button class="quiet-link" data-reader="${i}">Open event ↗</button></div>
        </article>`).join('')}</div>
        <div class="flow-reading"><div class="flow-axes" role="group" aria-label="Explore the four SORG axes"></div><p class="flow-note" id="compared-axis-note" aria-live="polite"></p></div>
        <p class="flow-caption" aria-live="polite"></p>
      </div>`;
    const panes=all(root,'.flow-pane'), selectors=all(root,'select');
    const getKeys=()=>selectors.map(s=>s.value);
    const activePreset=()=>presets.findIndex(p=>getKeys().every((v,i)=>p[i]===v));
    let selectedAxis=null, comparisonNote='';
    const note=root.querySelector('.flow-note');
    function explainAxis(index) {
      selectedAxis=index;
      all(root,'[data-flow-axis]').forEach((button,i)=>button.setAttribute('aria-pressed',String(index===i)));
      if(index===null) { note.textContent=comparisonNote; return; }
      const axis=catalog.axes[index];
      const values=getKeys().map(key=>events[key].code?.[index]);
      const describe=v=>v ? axis.key+v+' · '+axis.values[v] : 'Unassigned';
      const [a,b]=values.map(describe);
      const result=a===b?'Both · '+a:'First · '+a+'. Second · '+b;
      note.textContent=axis.question+' '+result+'.';
    }
    root.querySelector('.flow-axes').addEventListener('click',event=>{
      const button=event.target.closest('[data-flow-axis]');
      if(button) {
        const index=Number(button.dataset.flowAxis);
        explainAxis(index===selectedAxis?null:index);
      }
    });
    const playback=player(root,({phase,maps,playing})=>{
      getKeys().forEach((key,i)=>{
        const ev=events[key],box=panes[i], [r,j]=split(key);
        const code=ev.code;
        const status=code?catalog.codebook[code].status:'unassigned';
        box.querySelector('.flow-code').innerHTML=code?
          `<span class="code" aria-label="SORG ${code}, ${status}">${code.split('').map((v,k)=>`<span class="code-digit" title="${catalog.axes[k].key+v} · ${escape(catalog.axes[k].values[v])}">${v}</span>`).join('')}</span>`:
          '<span class="flow-uncoded">Unassigned</span>';
        const openButton=box.querySelector('[data-reader]');
        openButton.setAttribute('aria-label',`Open ${r.name}, event ${j+1}`);
        const info=phase==='flow'?`${ev.arrows.length} × ${ev.arrows[0][2]} e⁻ · ${status}`:description(ev,phase);
        box.querySelector('.flow-pane-meta span').textContent=info;
        renderView(box.querySelector('.flow-view'),key,phase,maps,null,playing);
      });
      const chosen=activePreset(), codes=getKeys().map(k=>events[k].code);
      all(root,'[data-preset]').forEach((b,i)=>b.setAttribute('aria-pressed',String(i===chosen)));
      root.querySelector('.flow-axes').innerHTML=catalog.axes.map((axis,i)=>{
        const a=codes[0]?.[i]||'?',b=codes[1]?.[i]||'?';
        const label=a===b?a:`${a} / ${b}`;
        const explanation=`${axis.name} · ${axis.values[a]||'unassigned'} / ${axis.values[b]||'unassigned'}`;
        return `<button type="button" data-flow-axis="${i}" aria-controls="compared-axis-note" class="flow-axis ${a!==b?'differs':''}" title="${escape(explanation)}" aria-label="Explain ${escape(explanation)}"><b>${axis.key}</b>${label}</button>`;
      }).join('');
      const different=catalog.axes.flatMap((a,i)=>codes[0]?.[i]!==codes[1]?.[i]?[a.name.toLowerCase()]:[]);
      const fallback=codes.includes(null)?'One or both events fall outside the current codebook. Inspect the mapped arrows and the event boundary.':
        different.length?'SORG labels differ in '+different.join(', ')+'. Open an event to inspect each electron source and destination.':
        'These events share a SORG code. Inspect the atoms, the bonds and the timing to see what the code omits.';
      comparisonNote=chosen>=0?presets[chosen][3]:fallback;
      explainAxis(selectedAxis);
      root.querySelector('.flow-caption').textContent=phase==='flow'?
        'Full arrows carry a pair. Fishhooks carry one electron. Dashes mark forming bonds. IDs are local. Select a SORG letter to compare its meaning.':
        phase==='after'?'Products of the selected event. New bonds and increases in bond order appear in teal.':'Starting structures. Dots mark donor pairs or radical electrons.';
    });
    function choose(i) {
      selectedAxis=null;
      selectors.forEach((s,k)=>s.value=presets[i][k]);
      playback.change({phase:'flow'});
    }
    all(root,'[data-preset]').forEach(b=>b.addEventListener('click',()=>choose(Number(b.dataset.preset))));
    selectors.forEach(s=>s.addEventListener('change',()=>{selectedAxis=null;playback.change({phase:'flow'});}));
    all(root,'[data-reader]').forEach((b,i)=>b.addEventListener('click',()=>{
      const [r,j]=split(getKeys()[i]);
      playback.change({});
      open(r.id,j);
    }));
    choose(0);
  }

  // Practice accepts either destination when a bond splits into two fishhooks.
  // The starting graph stays unchanged until every electron has a destination.
  function challenge(ev,remaining) {
    const [from,,n]=ev.arrows[remaining[0]];
    const sameSource=i=>ev.arrows[i][0].join('-')===from.join('-');
    const answers=remaining.filter(sameSource);
    const distinct=new Map();
    function add(site) { distinct.set(site.join('-'),site); }
    answers.forEach(i=>add(ev.arrows[i][1]));
    const poolSites=[...ev.arrows.map(a=>a[1]),...ev.start.bonds.map(([a,b])=>[a,b]),...ev.atoms.map((_,i)=>[i+1])];
    for(const site of poolSites) {
      if(distinct.size>=3)break;
      if(site.join('-')!==from.join('-'))add(site);
    }
    const options=[...distinct.values()];
    const pivot=(from[0]+remaining.length+ev.atoms.length)%options.length;
    return {from,n,answers,options:[...options.slice(pivot),...options.slice(0,pivot)]};
  }

  function reader(root,id,index) {
    const key=keyFor(id,index),ev=events[key];
    root.className='flow-reader';
    root.innerHTML=`${controls(true)}
      <div class="flow-view"></div>
      <p class="flow-key" aria-live="polite"></p>
      <div class="flow-traces" role="group" aria-label="Inspect an arrow">
        <button data-trace="all" aria-pressed="true">All</button>
        ${ev.arrows.map((a,i)=>`<button data-trace="${i}">${escape(flowLabel(ev,a))}</button>`).join('')}
      </div>
      <div class="flow-quiz" hidden></div>
      <div class="flow-extra"><p>${escape(ev.note)}</p>${ledger(ev)}</div>`;
    const view=root.querySelector('.flow-view'),quiz=root.querySelector('.flow-quiz');
    const button=root.querySelector('[data-action="practice"]');
    let remaining=null;
    const playback=player(root,({phase,maps,active,playing})=>{
      renderView(view,key,phase,maps,active,playing);
      for(const b of all(root,'[data-trace]'))b.setAttribute('aria-pressed',String(b.dataset.trace===(active==null?'all':String(active))));
      root.querySelector('.flow-key').textContent=remaining?'Practice · the starting structure stays fixed.':
        phase==='before'?ev.left:phase==='after'?ev.right+(ev.exchange?' · unchanged bonds':' · new bonds in teal'):
        active==null?legend(ev)+(ev.exchange?' · '+flowLabel(ev,ev.arrows[0]):' · dashes show forming bonds'):`${legend(ev)} · ${flowLabel(ev,ev.arrows[active])}`;
    });
    function focusArrow(i) {
      const active=playback.state.active===i?null:i;
      playback.change({active,phase:'flow',maps:true});
    }
    for(const b of all(root,'[data-trace]')) b.addEventListener('click',()=>{
      if(b.dataset.trace==='all')playback.change({phase:'flow',active:null});
      else focusArrow(Number(b.dataset.trace));
    });
    view.addEventListener('click',e=>{
      const g=e.target.closest('[data-flow-index]');
      if(g&&!remaining)focusArrow(Number(g.dataset.flowIndex));
    });
    function exercise() {
      const {from,n,answers,options}=challenge(ev,remaining);
      playback.change({phase:'before',active:remaining[0],maps:true});
      const target=site=>site.length===1?symbol(ev,site[0])+' (atom)':site.map(i=>symbol(ev,i)).join('–')+' (bond)';
      quiz.innerHTML=`<p tabindex="-1" class="flow-prompt">${ev.arrows.length-remaining.length} of ${ev.arrows.length} placed · Where does ${n===1?'one electron':'the pair'} from <b>${pool(ev,from,true,n)}</b> go?</p>
        <div class="flow-options">${options.map((s,i)=>`<button data-answer="${i}">${target(s)}</button>`).join('')}</div>
        <p class="flow-feedback" role="status">Choose a destination. Placement order is only for practice.</p>`;
      quiz.querySelector('.flow-prompt').focus({preventScroll:true});
      for(const b of all(quiz,'[data-answer]')) b.addEventListener('click',()=>{
        const site=options[Number(b.dataset.answer)];
        const correct=answers.find(i=>ev.arrows[i][1].join('-')===site.join('-'));
        if(correct===undefined) {
          b.setAttribute('aria-invalid','true');
          quiz.querySelector('.flow-feedback').textContent=ev.exchange?'Try again. Which site already has an unpaired electron?':
            `Try again. ${answers.some(i=>ev.arrows[i][1].length===2)?'Look for a bond gaining electrons.':'An atom gains nonbonding electrons.'}`;
          return;
        }
        remaining=remaining.filter(i=>i!==correct);
        if(remaining.length)exercise();
        else {
          finishPractice();
          root.querySelector('.flow-key').textContent='All arrows placed. Play the complete event or inspect the product.';
          root.querySelector('[data-action="play"]').focus({preventScroll:true});
        }
      });
    }
    function practiceMode(enabled) {
      button.setAttribute('aria-pressed',String(enabled));
      button.textContent=enabled?'Exit practice':'Try it';
      quiz.hidden=!enabled;
      root.querySelector('.flow-extra').hidden=enabled;
      root.querySelector('.flow-traces').hidden=enabled;
      for(const b of all(root,'.flow-controls button'))if(b!==button)b.disabled=enabled;
    }
    function finishPractice() {
      remaining=null;
      practiceMode(false);
      playback.change({phase:'flow',active:null});
    }
    button.addEventListener('click',()=>{
      if(remaining){finishPractice();return;}
      remaining=ev.arrows.map((_,i)=>i);
      practiceMode(true);
      exercise();
    });
    playback.update();
  }
  window.SorgFlow={has,compare,reader};
})();
