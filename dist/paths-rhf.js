// Render recorded structures only. No geometry generation, playback clock or interpolation.
(function () {
  'use strict';
  const panel = document.getElementById('rhf-paths');
  if (!panel) return;
  const box = panel.querySelector('#mp-view');
  const parent = panel.closest('#model-response');
  const get = s => box.querySelector(s);
  const all = s => Array.from(box.querySelectorAll(s));
  const source = document.currentScript?.src;
  const link = document.createElement('a');
  link.href = '#rhf-paths';
  link.textContent = 'Trace the RHF paths ↓';
  link.className = 'mp-entry';
  const intro = parent?.querySelector('.fr-intro');
  if (intro) intro.append(' · ',link);
  const channels = {back:'Backside SN2',anti:'Anti-E2',tilt:'E2 tilt',methyl:'CH₃ turn'};
  const metrics = {w:'Wiberg',d:'Length',charges:'Charge',E:'Energy',shape:'Shape',turn:'Turn',height:'Cl tilt'};
  const titles = {height:'Cl height from Cβ–Cα–F plane (Å)',turn:'Signed methyl torsion (°)',w:'Wiberg index',d:'Distance (Å)',charges:'Löwdin charge (e)',E:'ΔE from this saddle (kcal/mol)'};
  const atoms = ['Cβ','Cα','H','H','H','H','H','Cl','F'];
  const order = {back:[4,3,2,1,0],anti:[0,1,2,3,4],tilt:[2,0,1,3,4],methyl:[2,4,1,3,0]};
  const downloads = {'paths.zip':'Replay ZIP','frames.csv':'Accepted CSV','evaluations.csv':'All trials CSV',
                     'landmarks.csv':'Changes CSV',
                     'frames.xyz':'Coordinates XYZ','summary.json':'Data JSON'};
  const dot = (a,b) => a.reduce((s,x,j) => s + x*b[j],0);
  const sub = (a,b) => a.map((x,i) => x-b[i]);
  const cross = ([x,y,z],[u,v,w]) => [y*w-z*v,z*u-x*w,x*v-y*u];
  const unit = a => a.map(x => x/Math.hypot(...a));
  const mix = (a,c,b,d) => a.map((x,i) => x*c + b[i]*d);
  const rad = a => a*Math.PI/180;
  const fmt = (v,n=3) => (Math.abs(v)<0.5*10**(-n)?0:v).toFixed(n).replace('-','−');
  const signed = (v,n=3) => (v>=0.5*10**(-n)?'+':'')+fmt(v,n);
  const exp = v => v.toExponential(2).replace('e-','e−');
  const energyText = v => v!==0 && Math.abs(v)<.0005?exp(v).replace(/^-/,'−'):signed(v);
  const freq = v => `${fmt(Math.abs(v),2)}${v<0?'i':''} cm⁻¹`;
  const energy = (f,c) => (f.E-c.E)*627.509474;
  const btn = (key,val,txt) => `<button type="button" data-mp-${key}="${val}">${txt}</button>`;
  let data, pairs, keys, mounted=false, loading=false;
  let code='back', metric='w', pair=4, theta=0, fine=false;
  let frames=[], zero=0, index=0, view, range, base, chart;
  const state = {};
  const current = () => frames[index];
  const center = () => frames[zero];
  const tag = side => code+'-'+side+(side==='plus' && fine?'-fine':'');
  function press(group,selected) {
    for (const b of all(`[data-mp-${group}]`))
      b.setAttribute('aria-pressed',String(b.getAttribute('data-mp-'+group)===String(selected)));
  }
  function planeFoot(x,ids,atom) {
    const [a,b,c]=ids.map(i=>x[i]);
    const normal=unit(cross(sub(b,a),sub(c,a)));
    return mix(x[atom],1,normal,-dot(sub(x[atom],a),normal));
  }
  function camera() {
    // One orientation, scale and origin for the entire branch pair at the selected view.
    const x=center().x, e=unit(sub(x[1],x[0]));
    const n=unit(cross(e,sub(x[8],x[0]))), u=cross(n,e);
    const t=rad(({back:63,anti:-56,tilt:40,methyl:-48})[code]+theta);
    const yaw=rad(({back:27,anti:-28,tilt:3,methyl:-46})[code]);
    const roll=rad(({back:86,anti:86,tilt:67,methyl:67})[code]);
    const across=mix(u,-Math.cos(t),n,-Math.sin(t));
    const inward=mix(u,-Math.sin(t),n,Math.cos(t));
    const down=mix(e,Math.cos(yaw),inward,Math.sin(yaw));
    const depth=cross(across,down);
    const horizontal=mix(across,Math.cos(roll),down,Math.sin(roll));
    const vertical=mix(down,Math.cos(roll),across,-Math.sin(roll));
    const project = r => [dot(r,horizontal),dot(r,vertical),dot(r,depth)];
    // Fit every displayed contact and guide at once. Switching metrics never alters the scale.
    const mapped=frames.flatMap(({x})=>{
      const pts=x.map(project);
      pts.push(project(planeFoot(x,[0,1,8],code==='anti'||code==='tilt'?7:2)));
      if (code==='back'||code==='anti') pts.push(project(planeFoot(x,[0,5,6],1)));
      return pts;
    });
    const bounds=j=>{
      const vals=mapped.map(r=>r[j]);
      const lo=Math.min(...vals),hi=Math.max(...vals);
      return [(hi+lo)/2,hi-lo];
    };
    const [cx,w]=bounds(0),[cy,h]=bounds(1);
    const scale=Math.min(342/w,184/h);
    view = r => {
      const [x,y,z]=project(r);
      return [200+(x-cx)*scale,120+(y-cy)*scale,z];
    };
  }
  function newman(f) {
    // Orthogonal view down Cβ → Cα. Preserve projected azimuths from the saved geometry.
    const area=get('.mp-newman');
    area.hidden=metric!=='turn'&&(metric!=='shape'||code!=='methyl');
    if (area.hidden) { area.replaceChildren(); return; }
    const x=f.x, axis=unit(sub(x[1],x[0])), right=unit(cross(axis,sub(x[8],x[1]))), up=cross(right,axis);
    const line=(i,front)=>{
      const w=sub(x[i],x[front?0:1]), a=Math.atan2(dot(w,right),dot(w,up));
      const dx=Math.sin(a),dy=-Math.cos(a);
      const r=front?43:68, start=front?0:26;
      const c=i===2?'var(--mp-accent)':i===8?'var(--mp-green)':'var(--ink)';
      const label=i===8?'F':i===2?'H*':'H';
      return `<g data-mp-ray="${i}" transform="translate(80 80)" fill="${c}">
        <line x1="${start*dx}" y1="${start*dy}" x2="${(r-6)*dx}" y2="${(r-6)*dy}" stroke="${c}" stroke-width="${i===2||i===8?3:1.6}"/>
        <circle cx="${r*dx}" cy="${r*dy}" r="8" fill="var(--mp-plot)"/>
        <text x="${r*dx}" y="${r*dy+4}" text-anchor="middle">${label}</text></g>`;
    };
    const label='Newman projection looking from Cβ to Cα. H relative to F, torsion '+signed(f.shape.methylDeg,2)+' degrees.';
    area.innerHTML=`<svg role="img" viewBox="0 0 160 160" aria-label="${label}">
      <circle cx="80" cy="80" r="26" stroke="var(--mp-green)" stroke-width="2" fill="var(--mp-plot)"/>
      ${[8,5,6].map(i=>line(i,false)).join('')}${[2,3,4].map(i=>line(i,true)).join('')}
      <circle cx="80" cy="80" r="3.3" fill="var(--ink)"/></svg>
      <span><strong>Newman view</strong><br>Cβ in front, Cα behind. Read H* clockwise from F. Rays keep their calculated angles.</span>`;
  }
  function shapeAxis() {
    if (code==='methyl'||metric==='turn') return {key:'methylDeg',label:'F → H*',ids:[0,1,8],atom:2,
      note:'The shaded plane contains both carbons and F. Zero torsion aligns the projected H* and F bonds.'};
    return code==='tilt'||metric==='height'? {key:'chlorideA', label:'Cl', ids:[0,1,8], atom:7,
      note:'Cl relative to the Cβ–Cα–F plane. Opposite signs place Cl on opposite sides.'} :
      {key:'alphaA', label:'Cα', ids:[0,5,6], atom:1,
      note:'Cα relative to the plane through Cβ and the two H atoms on Cα. '+
        (code==='back'?'A sign change shows inversion.':'Approaching zero shows flattening.')};
  }
  function planeSVG(f,points) {
    if (!['shape','turn','height'].includes(metric)) return '';
    const {ids,atom}=shapeAxis();
    const foot=view(planeFoot(f.x,ids,atom));
    const p=points[atom];
    return `<g class="mp-plane"><polygon points="${ids.map(i=>points[i].slice(0,2).join(',')).join(' ')}"/><line x1="${p[0]}" y1="${p[1]}" x2="${foot[0]}" y2="${foot[1]}"/><circle cx="${foot[0]}" cy="${foot[1]}" r="3.3"/></g>`;
  }
  function picture() {
    const f=current(), points=f.x.map(view), chosen=pairs[keys[pair]];
    const bonds=[];
    function segment(a,b,w,marked) {
      const [x1,y1]=points[a], [x2,y2]=points[b];
      const width=marked?3.2:Math.max(1.3,Math.min(4,w*2.5));
      const faded=w<.55;
      if (!marked && w<.15) return;
      bonds.push(`<line class="${marked?'mp-focus-link':'mp-link'}" x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke-width="${width}" ${faded?'stroke-dasharray="4 5"':''}/>`);
    }
    for (const [a,b] of [[0,3],[0,4],[1,5],[1,6]]) segment(a,b,.72,false);
    keys.forEach((k,j)=>{ if (j!==pair) segment(...pairs[k],f.w[j],false); });
    segment(...chosen,f.w[pair],true);
    const rings=points.map((p,j)=>({p,j})).sort((a,b)=>a.p[2]-b.p[2] ||
        Number(chosen.includes(a.j))-Number(chosen.includes(b.j))).map(({p:[x,y],j})=>{
      const small=j>2&&j<7, marked=chosen.includes(j);
      const radius=small?5.8:j===2?11.5:15.4;
      return `<g transform="translate(${x} ${y})" class="mp-atom mp-${data.atoms[j]}${marked?' mp-selected':''}" data-mp-atom="${j}"><title>${atoms[j]} · site ${j+1} · q ${signed(f.charges[j])} e</title><circle r="${radius}"/>${small?'':`<text y="4.6" text-anchor="middle">${j===2&&(code==='methyl'||metric==='turn')?'H*':atoms[j]}</text>`}</g>`;
    }).join('');
    const alt=`${channels[code]}, ${position()}. ${keys[pair]} ${fmt(f.d[pair])} angstroms, Wiberg index ${fmt(f.w[pair])}.`;
    get('.mp-structure').innerHTML=`<svg viewBox="0 0 400 240" aria-label="${alt}" role="img">${planeSVG(f,points)}${bonds.join('')}${rings}</svg>`;
    get('.mp-pick').textContent=keys[pair];
    get('.mp-distance').textContent=fmt(f.d[pair])+' Å';
    get('.mp-order').textContent=fmt(f.w[pair]);
    const q=get('.mp-paircharge');
    q.hidden=metric!=='charges';
    q.textContent=chosen.map(k=>(k===2?'H*':atoms[k])+' '+signed(f.charges[k])+' e').join('  ·  ');
    get('.mp-rotation').textContent=theta+'°';
    press('pair',pair);
    newman(f);
  }
  function curves() {
    if (metric==='height') {
      const free={name:'Free path',values:frames.map(f=>f.shape.chlorideA)};
      const held=data.eliminationControl?.height;
      return [free,...(held?[{name:'Plane held +',values:held.map(q=>q[1]),grid:held.map(q=>q[0])}]:[])];
    }
    if (metric==='turn') {
      const active={name:fine?'Smaller steps':'Nominal steps',values:frames.map(f=>f.shape.methylDeg)};
      const other=data.tracks[fine?'back-plus':'back-plus-fine'].frames;
      const test={name:fine?'Nominal +':'Smaller +',values:other.map(f=>f.shape.methylDeg),grid:other.map(f=>f.arc)};
      const held=data.reflection?.turn;
      return [active,test,...(held?[{name:'Plane held +',values:held.map(q=>q[1]),grid:held.map(q=>q[0])}]:[])];
    }
    if (metric==='shape') {
      const {key,label}=shapeAxis();
      return [{name:label+(code==='methyl'?'':' height'),values:frames.map(f=>f.shape[key])}];
    }
    if (metric==='E') return [{name:'ΔE',values:frames.map(f=>energy(f,center()))}];
    const ids=metric==='charges'?[8,7]:[pair,pair===order[code][0]?order[code][1]:order[code][0]];
    return ids.map(k=>({name:metric==='charges'?atoms[k]:keys[k],values:frames.map(f=>f[metric][k])}));
  }
  function chartBase() {
    const series=curves();
    const vals=series.flatMap(t=>t.values);
    const x0=frames[0].arc,x1=Math.max(frames.at(-1).arc,...series.map(s=>s.grid?.at(-1)??0));
    let y0=Math.min(...vals),y1=Math.max(...vals);
    if (['shape','turn','height'].includes(metric)) {
      y0=Math.min(-.01,y0);
      y1=Math.max(.01,y1);
    }
    const span=Math.max(y1-y0,.002);
    const pad=span*.07;
    y0=(metric==='w'||metric==='d')?Math.max(0,y0-pad):y0-pad;
    y1+=pad;
    const x=s=>57+345*(s-x0)/(x1-x0);
    const y=v=>17+145*(y1-v)/(y1-y0);
    const digits=span>=3?1:span>=.3?2:3;
    const lines=[0,.5,1].map(t=>{
      const v=y0+(y1-y0)*t;
      return `<line class="mp-grid" x1="57" x2="402" y1="${y(v)}" y2="${y(v)}"/><text x="51" y="${y(v)+4}" text-anchor="end">${fmt(v,digits)}</text>`;
    }).join('');
    const zeroLine=`<line class="mp-datum" x1="${x(0)}" y1="17" x2="${x(0)}" y2="162"/>`;
    const ticks=[x0,0,x1].map((s,j)=>{
      if (j===1 && (x(0)<114||x(0)>346)) return '';
      return `<text x="${x(s)}" y="181" text-anchor="${['start','middle','end'][j]}">${j===1?'0':signed(s,2)}</text>`;
    }).join('');
    const bracket=metric==='turn'?data.transverse?.bracket:metric==='height'?data.eliminationTransverse?.bracket:null;
    const band=bracket?.signsResolved?` Purple marks bracket a sign change in the control’s transverse curvature (${fmt(bracket.arcs[0],3)} to ${fmt(bracket.arcs[1],3)} Å √u).`:'';
    let signBand='';
    if (bracket?.signsResolved) {
      const [a,b]=bracket.arcs.map(x);
      signBand=`<rect class="mp-crossing" x="${a}" y="17" width="${b-a}" height="145"><title>Two adjacent control frames with opposite transverse curvature</title></rect>`+
        `<path class="mp-ticks" d="M${a-5},7h10l-5,9z M${b-5},166h10l-5,-8z"/>`;
    }
    const paths=series.map(({values,grid,name},i)=>{
      const coords=values.map((v,k)=>[x(grid?grid[k]:frames[k].arc),y(v)]);
      const dots=coords.map(([cx,cy])=>`<circle cx="${cx}" cy="${cy}" r="${grid ? .72 : 1.65}"/>`).join('');
      return `<g data-mp-curve="${i}"${name==='Plane held +'?' class="mp-held"':''}><polyline points="${coords.map(r=>r.join(',')).join(' ')}"/>${dots}</g>`;
    });
    // Draw the dashed plane control last so its true coincidence with a free trace is visible.
    if (!['turn','height'].includes(metric)) paths.reverse();
    chart={series,x,y,x0,x1};
    get('.mp-axis-title').textContent=metric==='shape'?
      (code==='methyl'?'Signed methyl torsion (°)':'Signed height of '+shapeAxis().label+' (Å)'):titles[metric];
    get('.mp-shape-note').hidden=!['shape','turn','height'].includes(metric);
    get('.mp-shape-note').textContent=metric==='height'?
      'The green guide measures Cl height from the plane through both carbons and F.'+
      (data.eliminationControl?' Dashes show a separate positive-side control held in the plane.':'')+
      ' E2 tilt starts separately at the secondary saddle.'+band:metric==='turn'?
      'Orange follows the slider. Compare free step sizes on the + side.'+
      (data.reflection?' The dotted line holds a mirror plane as a separate control.':'')+
      band:shapeAxis().note;
    const planeLine=['shape','turn','height'].includes(metric)?`<line class="mp-datum" x1="57" x2="402" y1="${y(0)}" y2="${y(0)}"/>`:'';
    get('.mp-plot').innerHTML=`<svg viewBox="0 0 425 213" role="img">${lines}${zeroLine}${planeLine}${ticks}${signBand}${paths.join('')}<g class="mp-cursor"></g><text x="230" text-anchor="middle" y="205">Signed arc (Å √u)</text></svg>`;
    press('metric',metric);
  }
  function cursor() {
    const {x,y,series}=chart, ux=x(current().arc);
    const suffix={height:' Å',turn:'°',d:' Å',w:'',charges:' e',E:' kcal/mol',shape:code==='methyl'?'°':' Å'}[metric];
    const num=v=>(metric==='E'?energyText(v):['charges','shape','turn','height'].includes(metric)?signed(v):fmt(v))+suffix;
    get('.mp-cursor').innerHTML=`<line x1="${ux}" y1="12" x2="${ux}" y2="165"/>`+
      series.filter(s=>!s.grid).map(({values},i)=>`<circle data-mp-curve="${i}" cx="${ux}" cy="${y(values[index])}" r="5.3"/>`).join('');
    get('.mp-legend').innerHTML=series.map(({name,values,grid},i)=>`<span><i data-mp-curve="${i}"></i>${name}${grid?'':` <b>${num(values[index])}</b>`}</span>`).join('');
    get('.mp-plot svg').setAttribute('aria-label',`${get('.mp-axis-title').textContent} versus signed arc in angstrom root u. `+
       series.map(({name,values,grid})=>grid?`${name}, comparison only`:`${name} at the selected point ${num(values[index])}`).join('. '));
  }
  function position() {
    if (index===zero) return 'Saddle';
    const side=index<zero?'−':'+';
    if (index===0||index===frames.length-1) {
      const t=data.tracks[tag(index===0?'minus':'plus')].terminal;
      return side+' '+(!t?'last sample':t.imaginary?'saddle':'minimum');
    }
    return `Step ${side}${current().k}`;
  }
  function move(j) {
    index=Math.min(frames.length-1,Math.max(0,j));
    const f=current();
    range.value=String(index);
    get('[data-mp-move="prev"]').disabled=!index;
    get('[data-mp-move="next"]').disabled=index===frames.length-1;
    const s=signed(f.arc,4)+' Å √u', offset=energyText(energy(f,center()))+' kcal/mol';
    range.setAttribute('aria-valuetext',`${position()}, arc ${s}, electronic energy change ${offset}`);
    get('.mp-point').textContent=position();
    get('.mp-arc').textContent='s = '+s;
    get('.mp-energy').textContent='ΔE '+offset;
    get('.mp-frame').textContent=index===zero?'Refined center':`Evaluation ${f.i} · ${index<zero?'−':'+'} direction`;
    get('.mp-orientation').textContent=code==='back'||code==='methyl'?
      'H* relative to F '+signed(f.shape.methylDeg,2)+'° · fixed-pair mirror RMSD '+fmt(f.shape.fixedMirrorA,5)+' Å':
      'Cl height above the Cβ–Cα–F plane '+signed(f.shape.chlorideA,4)+' Å';
    get('.mp-detail').textContent=index===zero?`${freq(base.frequency)} · one imaginary mode`:
      `Min. overlap ${fmt(f.overlap,5)}`+(f.angle===null?'':` · tangent angle ${fmt(f.angle,2)}°`);
    press('index',index);
    press('move',!index?'first':index===zero?'zero':index===frames.length-1?'last':'');
    picture();
    cursor();
  }
  function controlNote() {
    if (code==='anti'&&data.eliminationControl?.tiltControl) {
      const e=data.eliminationControl, held=e.tiltControl, free=data.relationships.tiltComparison;
      const checks=data.eliminationTransverse, cut=checks?.bracket;
      const note=cut?.signsResolved?` A small out-of-plane motion goes from uphill to downhill between control samples ${cut.steps.join(' and ')}. Both finite probes confirm the signs.`:'';
      return `<p><strong>Plane held · separate control.</strong> With a fixed mirror plane, the + direction took ${e.meta.accepted} accepted steps. The lowest final mode is ${freq(e.frequency)}. The last geometry ${held.matched?'matches':'is compared with'} the independently refined tilt saddle at ${fmt(held.mappedA,6)} Å fixed-label RMSD.</p>
      <p>The nearest saved free + sample to that saddle was step ${free.closest.k}, at ${fmt(free.closest.mappedA,5)} Å fixed-label RMSD. The secondary saddle has its own two integrations. No segments were joined.${note}</p>`;
    }
    if (code!=='back'||!data.transverse?.samples) return '';
    const s=data.reflection, r=s.torsionalControl;
    const checks=data.transverse;
    const odd=[checks.start,...checks.samples,checks.end].map(p=>p.eigenvalues[0]);
    const change=odd[0]>0&&odd.some(v=>v<0);
    const cut=checks.bracket;
    const label=cut?.signsResolved?`The two adjacent control frames at ${fmt(cut.arcs[0],3)} and ${fmt(cut.arcs[1],3)} Å √u have opposite signs. `:'';
    return `<p><strong>Plane held · separate control.</strong> With a fixed mirror plane the + side took ${s.meta.accepted} accepted steps. The last geometry has ${s.imaginary} imaginary mode${s.imaginary===1?'':'s'} (lowest ${freq(s.frequency)}). ${r.matched?'It matches':'It is compared with'} the independent torsion saddle at ${fmt(r.equivalentA,6)} Å RMSD. This control cannot establish a unique free path.</p>
      <p>The lowest transverse curvature was ${signed(odd[0]*1000,3)} at the start and ${signed(odd.at(-1)*1000,3)} at the end, in 10⁻³ Eh/(u bohr²). ${change?'A negative value means that a small motion out of the plane can lower the energy locally. ':''}${label}The replay includes three fixed interior tests and ${checks.refinement.length} follow-up checks using energy and force differences.</p>`;
  }
  function direction(side) {
    const r=data.tracks[tag(side)], m=r.meta, tail=r.frames.at(-1), t=r.terminal;
    const graph={entrance:'F⁻ with chloroethane',substitution:'Fluoroethane with Cl⁻',elimination:'Ethene with HF and Cl⁻'};
    return `<article><h5>${side==='plus'?'+':'−'} direction · ${!t?'in progress':t.imaginary?'saddle':'minimum'}</h5>
      <p>${m.accepted} accepted displacements · ${m.evaluations} evaluations · ${m.rejected} rejected trials${m.interrupted?` · ${m.interrupted} interrupted`:''}</p>
      <p>Largest step ${fmt(m.maxStep,4)} Å √u · min. occupied overlap ${fmt(m.minOverlap,5)} (${fmt(m.minAlignedOverlap,5)} after alignment)<br>
      Tangent angle ${fmt(m.medianAngle,2)}° median · ${fmt(m.maxAngle,2)}° max.</p>`+
      (t?`<p><strong>${graph[t.name]}</strong></p><p>Final |g| ${exp(tail.gnorm)} Eh/bohr · lowest mode ${freq(t.frequency)} · ${t.imaginary} imaginary out of 21</p>
      <p>${t.matched?'Matches':'Nearest reference'} <code>${t.nearest}</code> · ${fmt(t.equivalentA,6)} Å aligned RMSD · |ΔE| ${exp(Math.abs(t.deltaEh))} Eh</p>`:'')+`</article>`;
  }
  function evidence() {
    const fineTest=data.checks[code+'-plus'];
    const src=data.centers[code];
    const ready=data.kind==='accepted-frame-replay';
    const extra=data.tight?.[tag('plus')]||data.tight?.[tag('minus')];
    const warnings=[];
    if (!ready) warnings.push('Calculation in progress. Each trace stops at its latest accepted sample. Endpoints remain unverified.');
    const t=data.tracks[tag('plus')].terminal;
    if (t?.imaginary) warnings.push(`The + direction ends near a second saddle (${freq(t.frequency)}). It still has one downhill direction.`);
    if (ready&&code==='back'&&data.reflection?.imaginary) warnings.push('Late methyl rotation is sensitive to symmetry. Turn compares two step sizes with a plane-held control.');
    if (ready&&code==='anti'&&data.eliminationControl?.imaginary&&!t?.imaginary) warnings.push('The plane-held control ends at a saddle. Cl tilt compares it with the free integration.');
    if (code==='methyl') warnings.push('Separate torsion study. Both directions start at a newly located saddle of the substitution complex.');
    if (code==='tilt') warnings.push('Each direction starts again at the refined secondary saddle. These are separate integrations.');
    get('.mp-warning').textContent=warnings.join(' ');
    get('.mp-warning').hidden=!warnings.length;
    const start=code==='methyl'?
      `Starting from <code>${src.initial}</code>, rotate the methyl group to line up H* with F, then find a stationary point with every atom free. This saddle has one imaginary mode at ${freq(src.signedRefined)}. Its electronic energy is ${fmt(src.control.minimumOffsetKcalMol)} kcal/mol above that separate RHF minimum.`:
      `Starting point <code>${src.initial}</code>. RHF refinement displaced the nine atoms by ${fmt(src.shiftA,7)} Å in total Cartesian norm. The imaginary frequency changed from ${freq(src.signedOriginal)} to ${freq(src.signedRefined)}.`;
    const rot=data.relationships.methylComparison?.[tag('plus')];
    const entrance=['anti','back'].includes(code)&&data.relationships.negativeEnds;
    const fit=code==='methyl'?data.relationships.methylEnds:code==='tilt'?data.relationships.secondaryEnds:null;
    get('.mp-report').innerHTML=`<p>${start}</p>
      <div class="mp-direction">${direction('minus')}${direction('plus')}</div>
      ${entrance?`<p>The SN2 and anti-E2 − ends align within ${fmt(entrance.proper.equivalentA,6)} Å RMSD after equivalent H exchanges, compared with ${fmt(entrance.proper.mappedA,4)} Å with all labels fixed. Their electronic energies differ by ${exp(Math.abs(entrance.deltaEh))} Eh.</p>`:''}
      ${rot?`<p>Closest saved + sample to the independent torsion saddle is step ${rot.closest.k}, at ${fmt(rot.closest.mappedA,5)} Å RMSD with labels fixed. Proximity alone cannot establish a connection.</p>`:''}
      ${controlNote()}
      ${ready&&['back','anti'].includes(code)?'<p>An exactly symmetric path can stay in the plane. Tiny numerical departures can grow on the free + trace. Its continuation does not establish the unique route from the saddle.</p>':''}
      ${fit?`<p>With carbon labels fixed and equivalent H labels allowed, the ends differ by ${fmt(fit.proper.equivalentA,5)} Å RMSD after rotation, or ${fmt(fit.reflected.equivalentA,5)} Å after reflection. ${fit.fullGraph?`Allowing the ethene ends to switch still leaves ${fmt(fit.fullGraph.bestProper.proper,4)} Å without reflection. The mirror relation concerns the whole complex.`:'The three H atoms on the methyl carbon can exchange labels in this fit.'}</p>`:''}
      <p>${code==='methyl'?'Shape shows the signed angle between the projected H* and F bonds.':'Shape measures the signed distance to the shaded plane.'} The sign depends on atom order. Compare changes within a trace. The mirror check exchanges only the two spectator H atoms on each carbon.</p>
      <p>The small unlabeled circles are H atoms. Orange marks the selected distance. Among tracked pairs, dashes indicate a Wiberg index below 0.55. Unselected pairs below 0.15 are hidden. These drawing conventions carry no formal bond-order assignment.</p>
      <p>Two-stage implicit integration follows the projected negative mass-weighted gradient. The angle compares a centered geometric tangent with that gradient. Overlap is the smallest singular value between adjacent accepted occupied spaces. The aligned check rotates the orbitals with the nuclei.</p>
      ${ready?'<p>Fresh Hessians classify the final frames without moving the nuclei. Reference fits compare like connectivities with proper rotation, translation and equivalent H permutations. The replay also reports the fit with all labels fixed.</p>':''}
      ${fineTest&&ready?`<p>Step check on the + side. With half the seed and step limit, the terminal geometry differs by ${fmt(fineTest.endMappedRMSD,6)} Å RMSD with atom labels fixed. At ${fineTest.points} shared arc samples the largest pair-distance difference was ${fmt(fineTest.maxima.pair,5)} Å. This check uses linear interpolation of the finer results only for comparison.</p>`:''}
      ${ready&&fineTest?.firstAbove?.every(Boolean)?`<p>The first saved fixed-pair mirror RMSD above 0.01 Å occurs at ${fmt(fineTest.firstAbove[0].arc,3)} Å √u with nominal steps and ${fmt(fineTest.firstAbove[1].arc,3)} Å √u with smaller steps. This threshold is descriptive.</p>`:''}
      ${extra?`<p>At step ${extra.name.includes('minus')?'−':'+'}${extra.k}, a fresh solution with a 40× tighter orbital-gradient target gave a maximum absolute change across the five Wiberg indices of ${exp(extra.maxWibergDifference)}. All three tested RHF stability blocks were positive there.</p>`:''}
      <p>These finite gas-phase paths cannot establish a unique connection, a free-energy barrier, selectivity or reaction rates. RHF omits dynamical correlation. Population measures depend on the basis.</p>
      <p class="mp-hash">${data.downloads['paths.zip']?`Replay SHA-256 <code>${data.downloads['paths.zip'].sha256}</code>`:''}</p>`;
  }
  function changes() {
    const list=data.landmarks[tag('plus')]||[];
    get('.mp-when').hidden=!list.length;
    get('.mp-landmarks').innerHTML=list.map((m,j)=>{
      const buttons=m.arcs.map((s,k)=>`<button type="button" data-mp-hit="${j},${k}" data-mp-index="${m.index+k}"
        aria-label="${m.title}, ${k?'after':'before'}, signed arc ${signed(s,4)}">${signed(s,4)}</button>`).join('');
      return `<div><div><strong>${m.title}</strong><small>${m.measure}<br>${signed(m.values[0],4)} → ${signed(m.values[1],4)}</small></div>
        <div class="mp-bounds">${buttons}</div></div>`;
    }).join('');
    get('.mp-limits').textContent=code==='back'?
      'Equal distances need not imply equal electron sharing for F and Cl.':
      'The 1.50 and 0.50 markers are comparison thresholds. They do not define formal bond orders.';
  }
  function loadChannel(reset=true) {
    const neg=data.tracks[tag('minus')], pos=data.tracks[tag('plus')];
    base=neg;
    const old=index;
    const atCenter=old===zero;
    const match=center() && !atCenter?current()?.arc:0;
    frames=[...neg.frames].reverse().concat(pos.frames.slice(1));
    zero=neg.frames.length-1;
    range.max=String(frames.length-1);
    get('.mp-pairs').innerHTML=order[code].map(j=>btn('pair',j,keys[j])).join('');
    get('.mp-fine').hidden=!data.checks[code+'-plus'];
    get('[data-mp-metric="turn"]').hidden=code!=='back';
    get('[data-mp-metric="height"]').hidden=code!=='anti';
    get('.mp-metrics').classList.toggle('mp-six',code==='back'||code==='anti');
    get('#mp-resolution').checked=fine;
    get('#mp-rotate').value=String(theta);
    get('.mp-help').textContent=code==='back'?'Compare the arriving F with the departing Cl at Cα.':
      code==='anti'?'Track H from Cβ to F and check the C–C bond.':
      code==='methyl'?'Inspect the methyl group from both directions of rotation.':'Rotate the view to compare the two out-of-plane directions.';
    press('channel',code);
    camera();
    chartBase();
    evidence();
    changes();
    move(reset?(state[code]?.index??zero):closest(match||0));
  }
  function closest(s) {
    return frames.reduce((best,f,j)=>Math.abs(f.arc-s)<Math.abs(frames[best].arc-s)?j:best,0);
  }
  function mount() {
    if (mounted || !data) return;
    pairs=data.pairs;
    keys=Object.keys(pairs);
    const nav=Object.keys(data.centers).map(k=>btn('channel',k,channels[k])).join('');
    const tools=Object.entries(metrics).map(([k,v])=>btn('metric',k,v)).join('');
    const links=Object.entries(downloads).filter(([name])=>name==='summary.json'||data.downloads[name])
      .map(([name,label])=>`<a href="fluoride-paths/${name}" download="${name}">${label} ↓</a>`).join('');
    box.innerHTML=`<div class="mp-top"><div class="mp-group" role="group" aria-label="Choose a saddle">${nav}</div>
        <span>RHF/6-31+G(d,p) · gas phase · −1 · 44 e⁻</span></div>
      <p class="mp-warning" hidden></p>
      <div class="mp-controls">
        <div class="mp-reading" role="status"><strong class="mp-point"></strong><span class="mp-arc"></span><span class="mp-energy"></span></div>
        <div class="mp-slider"><button type="button" data-mp-move="prev" aria-label="Previous saved frame">‹</button>
          <input id="mp-frame" type="range" min="0" step="1" aria-label="Saved path frame">
          <button type="button" data-mp-move="next" aria-label="Next saved frame">›</button></div>
        <div class="mp-jumps" role="group" aria-label="Jump to a recorded geometry">${btn('move','first','− end')}${btn('move','zero','Saddle')}${btn('move','last','+ end')}</div>
      </div>
      <div class="mp-main">
        <div class="mp-model">
          <div class="mp-pairs mp-group" role="group" aria-label="Highlight an atom pair"></div>
          <div class="mp-structure"></div>
          <div class="mp-measure"><b class="mp-pick"></b><strong class="mp-distance"></strong><span>Wiberg <b class="mp-order"></b></span></div>
          <div class="mp-paircharge" hidden></div>
          <label class="mp-spin" for="mp-rotate">Rotate <input id="mp-rotate" type="range" min="-180" max="180" step="2" value="0"><span class="mp-rotation"></span></label>
        </div>
        <div class="mp-profile">
          <div class="mp-group mp-metrics" role="group" aria-label="Choose a plot">${tools}</div>
          <strong class="mp-axis-title"></strong><div class="mp-plot"></div>
          <div class="mp-legend"></div>
          <div class="mp-shape-note" hidden></div>
          <div class="mp-newman" hidden></div>
          <label class="mp-fine" hidden><input type="checkbox" id="mp-resolution"> Show smaller steps on the + side</label>
        </div>
      </div>
      <p class="mp-note"><strong class="mp-help"></strong> Tap the graph or move the slider to choose a saved step on the active path. Both directions start at the saddle. Arc measures displacement and has no time scale.</p>
      <details class="mp-checks mp-when" hidden>
        <summary>Which change comes first?</summary>
        <p>Follow the signed arc from − to +. Choose either saved point bracketing each change (Å √u). Only the two calculated values are shown.</p>
        <div class="mp-landmarks"></div>
        <p class="mp-limits"></p>
      </details>
      <details class="mp-checks mp-quality">
        <summary>How reliable is this path?</summary>
        <p><strong class="mp-frame"></strong> · <span class="mp-detail"></span></p>
        <p class="mp-orientation"></p>
        <div class="mp-report"></div>
      </details>
      <div class="mp-download">${links}</div>`;
    range=get('#mp-frame');
    range.addEventListener('input',()=>move(Number(range.value)));
    get('#mp-rotate').addEventListener('input',e=>{
      theta=Number(e.target.value);
      camera();
      picture();
    });
    get('#mp-resolution').addEventListener('change',e=>{
      fine=e.target.checked;
      loadChannel(false);
    });
    get('.mp-plot').addEventListener('click',e=>{
      const svg=get('.mp-plot svg');
      const x=new DOMPoint(e.clientX,e.clientY).matrixTransform(svg.getScreenCTM().inverse()).x;
      // Terminal steps can be much closer together than one screen pixel.
      // Keep both ends and the saddle reachable even with integer touch coordinates.
      const tol=2/Math.max(.01,Math.abs(svg.getScreenCTM().a));
      if (x<=chart.x(frames[0].arc)+tol) move(0);
      else if (x>=chart.x(frames.at(-1).arc)-tol) move(frames.length-1);
      else if (Math.abs(x-chart.x(0))<=tol) move(zero);
      else move(closest(chart.x0+(chart.x1-chart.x0)*(x-57)/345));
    });
    box.addEventListener('click',e=>{
      const b=e.target.closest('button');
      if (!b) return;
      const {mpMove,mpChannel,mpPair,mpMetric,mpHit}=b.dataset;
      if (mpHit!==undefined) {
        const [i,k]=mpHit.split(',').map(Number);
        const target=data.landmarks[tag('plus')][i];
        pair=target.pair;
        metric=target.metric;
        chartBase();
        move(target.index+k);
        range.focus({preventScroll:true});
        const anchor=matchMedia('(max-width:650px)').matches?get('.mp-model'):get('.mp-controls');
        anchor.scrollIntoView({block:'start',behavior:'instant'});
      }
      if (mpMove) move(({prev:index-1,next:index+1,first:0,last:frames.length-1,zero})[mpMove]);
      if (mpChannel && mpChannel!==code) {
        state[code]={pair,index,theta,fine,metric};
        code=mpChannel;
        pair=state[code]?.pair??order[code][0];
        fine=state[code]?.fine??false;
        theta=state[code]?.theta??0;
        metric=state[code]?.metric??(['tilt','methyl'].includes(code)?'shape':'w');
        loadChannel();
      }
      if (mpPair!==undefined) {
        pair=Number(mpPair);
        if (!['d','w','charges'].includes(metric)) metric='w';
        chartBase();
        move(index);
      }
      if (mpMetric) {
        metric=mpMetric;
        picture();
        chartBase();
        cursor();
      }
    });
    loadChannel();
    mounted=true;
  }
  function readData() {
    if (mounted||loading) return;
    const saved=window.SorgRHFPaths;
    if (saved?.schema===1) {
      data=saved;
      mount();
      return;
    }
    if (!source) return;
    loading=true;
    const script=document.createElement('script');
    script.src=new URL('fluoride-paths/summary.js',source).href;
    script.onload=()=>{
      loading=false;
      if (window.SorgRHFPaths?.schema===1) readData();
    };
    script.onerror=()=>{loading=false;};
    document.head.appendChild(script);
  }
  function reveal() {
    if (location.hash!=='#rhf-paths') return;
    if (parent) parent.open=true;
    panel.open=true;
    readData();
    panel.scrollIntoView({block:'start',behavior:'instant'});
    panel.querySelector('summary').focus({preventScroll:true});
  }
  panel.addEventListener('toggle',()=>{if(panel.open) readData();});
  link.addEventListener('click',reveal);
  window.addEventListener('hashchange',reveal);
  window.addEventListener('pageshow',()=>{if(location.hash==='#rhf-paths') requestAnimationFrame(reveal);});
  if(panel.open) readData();
  reveal();
})();
