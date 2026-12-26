/* Two independently optimized saddle candidates. No client-side solver or path interpolation. */
(() => {
  'use strict';
  const data=window.SorgFluoride, panel=document.getElementById('model-response');
  if(!data||!panel) return;
  const root=document.getElementById('fr-content');
  const tracks=['anti','back'];
  const label={rhf:'RHF',dense:'B3LYP'};
  const entity={anti:'Anti-E2',back:'Backside SN2'};
  const tested=[0,1,3,5,6];
  const offsets=['−0.08','−0.04','0','+0.04','+0.08'];
  const pairs={
    'H–F':[2,8], 'Cβ–H':[0,2], 'Cβ–Cα':[0,1], 'Cα–X':[1,7], 'F–Cα':[8,1]
  };
  const pretty=key=>key.replace('X','Cl');
  const signed=(x,n=3)=>Math.abs(x)<.5*10**(-n)?(0).toFixed(n):(x<0?'−':'+')+Math.abs(x).toFixed(n);
  const exp=x=>x.toExponential(2).replace('e-','e−');
  let level=data.levels.at(-1), step=2, field='atoms';
  const focus={anti:'H–F',back:'F–Cα'};
  const current=track=>data.cases[level+'-'+track];
  const frame=c=>c.frames[tested[step]];
  const pair=(c,i,k)=>c.frames[i].bonds[k];
  function projection(c) {
    const {visible,projected}=c.plane;
    const pos=[];
    visible.forEach((index,j)=>{pos[index]=projected[step][j];});
    const path=c.path;
    const key=focus[path];
    const row=frame(c).bonds[key];
    const atomLabel={0:'Cβ',1:'Cα',2:'H',7:'Cl',8:'F'};
    const links=Object.keys(pairs).filter(k=>{
      const distant=path==='anti'?'F–Cα':'H–F';
      return k!==distant||k===key;
    }).map(k=>{
      const [a,b]=pairs[k];
      const contact=k==='Cα–X'||k==='H–F'||k==='F–Cα'||(path==='anti'&&k==='Cβ–H');
      const [x1,y1]=pos[a],[x2,y2]=pos[b];
      return `<line class="fr-link ${k===key?'fr-active':''}" x1="${x1}" x2="${x2}" y1="${y1}" y2="${y2}" ${contact?'stroke-dasharray="5 4"':''}/>`;
    }).join('');
    const atoms=visible.map(i=>{
      const [a,b]=pos[i];
      const highlight=pairs[key].includes(i);
      return `<g transform="translate(${a} ${b})" class="fr-atom fr-atom-${i} ${highlight?'fr-highlight':''}">
        <circle r="${i===2?12:15}"/><text y="5" text-anchor="middle">${atomLabel[i]}</text></g>`;
    }).join('');
    const alt=`${entity[path]}, ${offsets[step]} Å displacement. Highlighted ${pretty(key)}, ${row.angstrom.toFixed(3)} angstroms, Wiberg index ${row.wiberg.toFixed(3)}.`;
    return `<svg class="fr-projection" role="img" aria-label="${alt}" viewBox="0 0 360 152" xmlns="http://www.w3.org/2000/svg">${links}${atoms}</svg>`;
  }

  function table(c) {
    const path=c.path;
    const order=path==='anti'?Object.keys(pairs):['F–Cα','Cα–X','Cβ–Cα','Cβ–H','H–F'];
    const rows=order.map(k=>{
      const b=frame(c).bonds[k];
      const selected=focus[path]===k;
      return `<tr class="${selected?'fr-picked':''}">
        <th scope="row"><button type="button" data-atom-pair="${k}" aria-pressed="${selected}" aria-label="Highlight ${pretty(k)} in ${entity[path]}">${pretty(k)}</button></th>
        <td>${b.angstrom.toFixed(3)}</td><td>${b.wiberg.toFixed(3)}</td><td>${signed(b.wiberg-pair(c,0,k).wiberg)}</td></tr>`;
    }).join('');
    return `<table aria-label="${entity[path]} distances and Wiberg indices">
      <thead><tr><th scope="col">Pair</th><th scope="col">Å</th><th scope="col">WBI</th><th scope="col">ΔWBI</th></tr></thead>
      <tbody>${rows}</tbody></table>`;
  }

  function draw(el,c) {
    el.querySelector('.fr-picture').innerHTML=projection(c);
    window.SorgFluorideMap.show(el,c,step,field,pairs[focus[c.path]]);
  }
  function fillCard(path) {
    const el=root.querySelector(`[data-fr-path="${path}"]`);
    const c=current(path), f=frame(c);
    el.querySelector('.fr-vibration').textContent=`${Math.abs(c.frequencies[0]).toFixed(1)}i cm⁻¹`;
    const angles=c.geometryDegrees[tested[step]];
    el.querySelector('.fr-angle').textContent=path==='anti'?
      `F–H–Cβ ${angles.angle_F_H_Cbeta_deg.toFixed(1)}° · |H–Cβ–Cα–Cl| ${angles.abs_dihedral_H_Cbeta_Calpha_X_deg.toFixed(1)}°`:
      `F–Cα–Cl ${angles.angle_F_Calpha_X_deg.toFixed(1)}°`;
    draw(el,c);
    el.querySelector('.fr-measure').innerHTML=table(c);
    el.querySelector('.fr-values').innerHTML=`<span>q(F) <b>${signed(f.lowdin[8])} e</b></span><span>q(Cl) <b>${signed(f.lowdin[7])} e</b></span>
      <span>ΔE <b>${signed(f.deltaEV,4)} eV</b></span>`;
    el.querySelector('.fr-energy').textContent=`E = ${f.energyEh.toFixed(8)} Eh · SCF converged in ${f.cycles} cycles`;
  }

  function article(path) {
    return `<article class="fr-case" data-fr-path="${path}">
      <header><h3>${entity[path]}</h3><span class="fr-vibration"></span></header>
      <p>${path==='anti'?'F approaches a β hydrogen. Watch the C–H and C–C indices.':'F approaches Cα. Compare the entering and leaving contacts.'}</p>
      <div class="fr-picture"></div><output class="fr-sample" hidden></output><p class="fr-angle"></p><div class="fr-measure"></div>
      <div class="fr-values"></div><p class="fr-energy"></p>
    </article>`;
  }
  function methods() {
    const rows=tracks.map(path=>{
      const c=current(path),center=c.frames[3];
      return `<li><b>${entity[path]}</b> · ${c.optimization.evaluations} geometry evaluations · ‖g‖ = ${exp(center.gradientNorm)} Eh/bohr · lowest positive mode ${c.frequencies[1].toFixed(1)} cm⁻¹ · curvature ${c.curvature.hessian.toFixed(5)} Eh/bohr² (energy check ${c.curvature.energy.toFixed(5)}).
      ${c.stability?`Orbital screen (internal / spin breaking) ${c.stability.internal?'passed':'flagged'} / ${c.stability.toUnrestricted?'passed':'flagged'}.`:''}</li>`;
    }).join('');
    const example=current('anti');
    const attackAngles=tracks.map(t=>current(t).geometryDegrees[3].angle_F_Calpha_X_deg.toFixed(1)+'°');
    const gain=(t,k)=>signed(pair(current(t),6,k).wiberg-pair(current(t),0,k).wiberg,4);
    const gap=data.levels.map(id=>label[id]+' '+signed(data.centerDifferences[id].sn2MinusE2EV,4)+' eV');
    const ordering=new Set(data.levels.map(id=>Math.sign(data.centerDifferences[id].sn2MinusE2EV))).size>1;
    const identity=data.cases['b3lyp-identity'];
    return `<p><b>${example.method} / ${example.basis}</b> · PySCF ${example.pyscf} and geomeTRIC. Gas phase, −1 charge, singlet, 44 electrons, 101 spherical basis functions. ${level==='dense'?'Grid level 4, def2-universal-jkfit. The analytic RKS Hessian omits moving-grid response. ':''}The optimizations used no geometric constraints. One of 21 vibrational modes is imaginary at each center. Small displacements (±0.002 Å) independently check the curvature.</p>
      <ul>${rows}</ul>
      <p><b>Can an angle distinguish the two?</b> The center F–Cα–Cl angles are ${attackAngles[0]} (E2) and ${attackAngles[1]} (SN2). Compare the WBI changes from −0.08 to +0.08 Å. H–F changes by ${gain('anti','H–F')} and ${gain('back','H–F')}, respectively. F–Cα changes by ${gain('anti','F–Cα')} and ${gain('back','F–Cα')}.</p>
      <p><b>SN2 minus E2 at the centers</b> · ${gap.join(' · ')}. ${ordering?'The ordering reverses between methods. ':''}These differences compare separately optimized electronic energies for the same composition. They do not give activation free energies or product ratios.</p>
      <p>Positions are projected from calculated coordinates. Four spectator H atoms are hidden. Dashed lines mark selected contacts in the reaction, without assigning bond order. Distances and angles use all three dimensions. The absolute H–Cβ–Cα–Cl dihedral approaches 180° in an anti arrangement. WBI is the Wiberg index in the Löwdin orthogonalized basis. Atomic charges use the same partition. Both depend on the method and basis.</p>
      <p>Each slice uses the same plane for all five samples of a given calculation. It passes through Cα at the center and spans F→Cl and Cα→Cβ. The readout starts near the projected midpoint of the selected pair. Densities include all nine atoms. A plane cannot be integrated to recover the full electron count.</p>
      <p>A separate F⁻ + CH₃CH₂F search gave an identity SN2 saddle (${Math.abs(identity.frequencies[0]).toFixed(1)}i cm⁻¹ from numerical differentiation). Its softest real mode is sensitive to the Hessian method. The anti-E2 searches on that substrate failed the acceptance tests and are included as rejected trials.</p>
      <p>Background only · <a href="${data.references[0]}" target="_blank" rel="noopener">F⁻ + ethyl chloride study ↗</a> · <a href="${data.references[1]}" target="_blank" rel="noopener">Competition between substitution and elimination ↗</a></p>
      <p class="fr-digest">Replay ZIP · SHA-256 <code>${data.archive.sha256}</code></p>`;
  }

  function refresh() {
    root.querySelectorAll('[data-level]').forEach(el=>el.setAttribute('aria-pressed',String(el.dataset.level===level)));
    root.querySelectorAll('[data-fr-step]').forEach(el=>el.setAttribute('aria-pressed',String(+el.dataset.frStep===step)));
    root.querySelectorAll('[data-field-view]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.fieldView===field)));
    const key=root.querySelector('.fr-scale');
    key.className='fr-scale fr-scale-'+field;
    key.textContent=field==='atoms'?'Projected positions · four H atoms hidden · dashed lines mark reactive contacts.':
      field==='rho'?'White to teal · 0 to 0.26 e/bohr³. Tap a pixel or use arrow keys.':
      'Orange to blue · −0.024 to +0.024 e/bohr³ vs center. Includes nuclear motion. Tap to sample.';
    root.querySelector('.fr-field-note').hidden=field==='atoms';
    tracks.forEach(fillCard);
    root.querySelector('#fr-methods').innerHTML=methods();
    root.querySelector('#fr-status').textContent=`${label[level]} / 6-31+G(d,p) · ${step===2?'Saddle centers':offsets[step]+' Å from each center'} · Gas phase`;
  }

  function mount() {
    const buttons=data.levels.map(v=>`<button type="button" data-level="${v}">${label[v]}</button>`).join('');
    const steps=offsets.map((v,i)=>`<button type="button" data-fr-step="${i}" aria-label="${v} angstrom displacement">${v}${i===2?' Å':''}</button>`).join('');
    root.innerHTML=`<p class="fr-intro">Same reactants, two sites of attack. Step along the unstable mode of each structure. Positive displacement brings fluoride closer to the target.</p>
      <div class="fr-controls">
        <div class="fr-buttons" role="group" aria-label="Electronic structure method">${buttons}</div>
        <div class="fr-buttons" role="group" aria-label="Density display">
          <button type="button" data-field-view="atoms">Atoms</button><button type="button" data-field-view="rho">Density ρ</button><button type="button" data-field-view="diff">Change Δρ</button>
        </div>
        <div class="fr-offsets"><span>Displacement (Å)</span><div class="fr-buttons" role="group" aria-label="Signed displacement in angstroms">${steps}</div></div>
      </div>
      <div class="fr-reading"><strong id="fr-status" role="status"></strong><span>Separate model · local samples only · no IRC or barrier</span></div>
      <p class="fr-scale"></p>
      <div class="fr-cases">${tracks.map(article).join('')}</div>
      <p class="fr-field-note" hidden>Square-root color scale, clipped at the displayed limits. Pixel readings use the underlying values. A density difference is a spatial comparison and cannot show electron trajectories.</p>
      <p class="fr-legend">Select a pair to highlight it. ΔWBI is the change in Wiberg bond index from −0.08 Å. ΔE compares with each saddle center. The displaced structures are unrelaxed samples. These data do not determine a rate or product ratio.</p>
      <details class="fr-detail"><summary>Methods, convergence and rejected trials</summary><div id="fr-methods"></div></details>
      <div class="fr-download"><a href="fluoride/replay.zip" download>Inputs, arrays &amp; checks · ${(data.archive.bytes/1048576).toFixed(1)} MiB ↓</a><a href="fluoride/frames.csv" download>All samples · CSV ↓</a><a href="fluoride/summary.json" download>Numerical record · JSON ↓</a></div>`;
    refresh();
  }
  root.addEventListener('click',event=>{
    const button=event.target.closest('button');
    if(!button) return;
    if(button.dataset.level) level=button.dataset.level;
    else if(button.dataset.fieldView) field=button.dataset.fieldView;
    else if(button.dataset.frStep!==undefined) step=+button.dataset.frStep;
    else if(button.dataset.atomPair) {
      const el=button.closest('[data-fr-path]'), path=el.dataset.frPath;
      focus[path]=button.dataset.atomPair;
      el.querySelectorAll('[data-atom-pair]').forEach(b=>{
        b.setAttribute('aria-pressed',String(b===button));
        b.closest('tr').classList.toggle('fr-picked',b===button);
      });
      draw(el,current(path));
      return;
    } else return;
    refresh();
  });
  function reveal() {
    if(location.hash!=='#model-response') return;
    panel.open=true;
    panel.scrollIntoView({block:'start',behavior:'instant'});
    panel.querySelector('summary').focus({preventScroll:true});
  }
  function link(anchor,id,close) {
    if(!anchor||!['e2','sn2'].includes(id))return;
    const b=document.createElement('button');
    b.type='button';
    b.className='fr-entry quiet-link';
    b.textContent='Compare calculated E2 and SN2 · F⁻ + CH₃CH₂Cl ↗';
    b.addEventListener('click',()=>{
      const dialog=b.closest('dialog');
      dialog?.addEventListener('close',reveal,{once:true});
      close();
      location.hash='model-response';
    });
    anchor.after(b);
  }
  mount();
  window.SorgFluorideLab={link};
  window.addEventListener('hashchange',reveal);
  // History restoration can run after load, especially when reloading a long page.
  window.addEventListener('pageshow',()=>{
    if(location.hash==='#model-response')requestAnimationFrame(reveal);
  });
  reveal();
})();
