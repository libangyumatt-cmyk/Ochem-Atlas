// Three stationary structures per channel. The camera moves, the nuclei do not.
(() => {
  'use strict';
  const data = window.SorgRHFEndpoints;
  const panel = document.getElementById('rhf-endpoints');
  if (!panel || !data || data.schema !== 1) return;
  const root = panel.querySelector('#ep-view');
  const parent = document.getElementById('model-response');
  const find = query => root.querySelector(query);
  const sides = ['minus', 'center', 'plus'];
  const captions = {minus:'− start · minimum', center:'Saddle', plus:'+ start · minimum'};
  const short = {minus:'− min', center:'Saddle', plus:'+ min'};
  const channels = {anti:'Anti-E2', back:'Backside SN2'};
  const pairs = Object.keys(data.pairs);
  const observations = {
    anti: {
      'H–F': 'The tracked H is bonded to F in the restarted minimum. Compare Cβ–H to see where it came from.',
      'Cβ–H': 'The Cβ–H bond is absent after the restart. The same H appears in HF.',
      'Cβ–Cα': 'The shorter C–C distance and an index above two in the restarted minimum support an alkene.',
      'Cα–Cl': 'Chloride stays in the cluster after the C–Cl bond is lost. Compare F–Cα to check for substitution.',
      'F–Cα': 'F and Cα remain far apart. The restarted minimum contains an H–F bond.'
    },
    back: {
      'H–F': 'H and F share little electron density in all three structures. The tracked H stays on Cβ.',
      'Cβ–H': 'The Cβ–H distance barely changes. Switch to anti-E2 to compare this same pair.',
      'Cβ–Cα': 'Both complexes retain a C–C single bond. Compare the shorter C–C bond after elimination.',
      'Cα–Cl': 'Chloride stays in the cluster but loses its bond to Cα. Compare F–Cα for the new bond.',
      'F–Cα': 'F replaces Cl. The arrangement around Cα inverts when the two H labels are held fixed.'
    }
  };
  const formulas = {
    minus:'F⁻  ·  CH₃CH₂Cl',
    center:'[C₂H₅ClF]⁻',
    anti:'C₂H₄  ·  HF  ·  Cl⁻',
    back:'CH₃CH₂F  ·  Cl⁻'
  };
  const labels = ['Cβ','Cα','H','H','H','H','H','Cl','F'];
  const fixed = [[0,1],[0,3],[0,4],[1,5],[1,6]];
  const dot = (a,b) => a.reduce((s,t,i) => s + t*b[i],0);
  const cross = ([x,y,z],[a,b,c]) => [y*c-z*b,z*a-x*c,x*b-y*a];
  const unit = v => v.map(t => t/Math.hypot(...v));
  const diff = (a,b) => a.map((x,i) => x-b[i]);
  const fmt = (x,n=3) => x.toFixed(n).replace('-', '−');
  const sci = x => x.toExponential(2).replace('-', '−');
  const freq = x => (x < 0 ? fmt(-x,1)+'i' : fmt(x,1))+' cm⁻¹';
  const radians = n => n*Math.PI/180;
  let key = 'anti', pair = 'H–F', side = 'center';
  let fitKind = 'proper';
  let mounted = false;

  function project(x,channel=key) {
    // One basis per channel, anchored at its original saddle. Rotate around Cβ–Cα.
    const ref = data.cases[channel].center.x;
    const e = unit(diff(ref[1], ref[0]));
    const n = unit(cross(e,diff(ref[8],ref[0])));
    const v = cross(n,e);
    const [initial,azimuth,angle] = channel === 'anti' ? [24,24,45] : [36,8,81];
    const tilt = radians(initial+Number(find('#ep-tilt').value));
    const roll = radians(angle), yaw = radians(azimuth);
    const p = x.map(r => {
      const a = dot(r,e), b = dot(r,v), c = dot(r,n);
      const t = b*Math.cos(tilt) - c*Math.sin(tilt);
      const depth = b*Math.sin(tilt) + c*Math.cos(tilt);
      const u = a*Math.cos(yaw) + depth*Math.sin(yaw);
      return [u*Math.cos(roll) - t*Math.sin(roll), -u*Math.sin(roll) - t*Math.cos(roll),
        depth*Math.cos(yaw) - a*Math.sin(yaw)];
    });
    const range = i => {
      const coords = p.map(r => r[i]);
      const min = Math.min(...coords), max = Math.max(...coords);
      return [(min+max)/2, max-min];
    };
    const [mx,w] = range(0), [my,h] = range(1);
    const scale = Math.min(280/w,154/h);
    return p.map(([a,b,c]) => [165+(a-mx)*scale,100+(b-my)*scale,c]);
  }

  function picture(state) {
    const point = data.cases[key][state], p = project(point.x);
    const [lo,hi] = data.pairs[pair];
    const line = (i,j,css,off=0) => {
      const [x1,y1] = p[i], [x2,y2] = p[j];
      const delta = off/Math.max(.01,Math.hypot(x2-x1,y2-y1));
      const a = (y2-y1)*delta, b = (x1-x2)*delta;
      return `<line x1="${x1+a}" y1="${y1+b}" x2="${x2+a}" y2="${y2+b}" class="${css}"/>`;
    };
    const graph = point.graph || (key === 'back' ? [...fixed,[0,2]] : fixed);
    const bonds = graph.map(([i,j,m]) => m === 2 ?
      line(i,j,'ep-link',3.5)+line(i,j,'ep-link',-3.5) : line(i,j,'ep-link')).join('');
    const probes = point.graph ? '' : (key === 'anti' ? [[0,2],[2,8],[1,7]] : [[1,8],[1,7]])
      .map(([i,j]) => line(i,j,'ep-partial')).join('');
    const measure = line(lo,hi,'ep-measure');
    const nodes = p.map(([x,y,z],i) => ({x,y,z,i})).sort((a,b) => a.z-b.z).map(({x,y,i}) => {
      const spectator = i>=3 && i<=6;
      const kind = i<2 ? 'carbon' : i>=7 ? 'halogen' : 'hydrogen';
      const emphasis = i===lo || i===hi;
      const radius = spectator ? 7 : i===2 ? 12 : 16;
      const name = spectator ? '' : `<text y="0.34em" text-anchor="middle">${labels[i]}</text>`;
      return `<g transform="translate(${x} ${y})" data-ep-atom="${i}" class="ep-${kind}${emphasis?' ep-mark':''}">
        <title>${labels[i]} · atom ${i}</title><circle r="${radius}"/>${name}</g>`;
    }).join('');
    const d = point.pairs[pair];
    return `<svg viewBox="0 0 330 200" role="img" aria-label="${channels[key]} · ${point.secondary?'+ after restart · minimum':captions[state]} · ${pair} distance ${fmt(d[0])} angstroms. Wiberg index ${fmt(d[1])}.">
      ${bonds}${probes}${measure}${nodes}</svg>`;
  }

  function geometry() {
    for (const state of sides) find(`[data-ep-state="${state}"] .ep-picture`).innerHTML = picture(state);
    find('#ep-angle').textContent = find('#ep-tilt').value+'°';
    if (find('.ep-audit').open) compareFits();
  }

  function compareFits() {
    const entrance = fitKind==='entrance';
    const first = data.cases.anti[entrance?'minus':'plus'];
    const pose = entrance ? data.entrance.fit : first.secondary.fits[fitKind];
    const combined = project([...first.x, ...pose.x],'anti');
    const base = combined.slice(0,9), moving = combined.slice(9);
    const drawn = (coords,style,radius) => {
      const sticks = first.graph.map(([a,b]) =>
        `<line x1="${coords[a][0]}" y1="${coords[a][1]}" x2="${coords[b][0]}" y2="${coords[b][1]}"/>`).join('');
      const nodes = coords.map(([cx,cy],i) =>
        `<circle cx="${cx}" cy="${cy}" r="${radius}"><title>${data.symbols[i]} · atom ${style==='first'?i:pose.order[i]}</title></circle>`).join('');
      return `<g class="ep-fit-${style}">${sticks}${nodes}</g>`;
    };
    const metric = pose.rmsAngstrom<.001 ? sci(pose.rmsAngstrom) : fmt(pose.rmsAngstrom,4);
    const firstName = entrance ? 'E2 reactant complex' : 'positive E2 restart';
    const secondName = entrance ? 'SN2 reactant complex' : 'negative E2 restart';
    const explanation = entrance ?
      'The two reactant complexes align by translation, rotation and equivalent H exchanges.' :
      (pose.reflected ? 'Reflecting one cluster before alignment gives a close match. This fit reverses handedness.' :
        'Rotation and translation leave a mismatch, even allowing the two CH₂ groups to exchange.');
    pressed('data-ep-fit',fitKind);
    find('.ep-overlay').innerHTML = `<svg viewBox="0 0 330 200" role="img"
      aria-label="Fit of ${firstName} to ${secondName}. ${explanation} 3D RMSD ${metric} angstroms.">
      ${drawn(base,'first',6)}${drawn(moving,'second',10)}</svg>`;
    find('.ep-residual').textContent = '3D RMSD '+metric+' Å';
    find('.ep-alignment').textContent = `Dots show the ${firstName}. Rings show the ${secondName}. ${explanation}`;
  }

  function pressed(attribute,value) {
    root.querySelectorAll(`[${attribute}]`).forEach(b => {
      b.setAttribute('aria-pressed', String(b.getAttribute(attribute)===value));
    });
  }

  function selectState() {
    pressed('data-ep-show',side);
    root.querySelectorAll('[data-ep-state]').forEach(card => {
      card.classList.toggle('ep-selected',card.dataset.epState===side);
    });
  }

  function choosePair() {
    pressed('data-ep-pair',pair);
    const r = data.cases[key];
    for (const state of sides) {
      const [length,wbi] = r[state].pairs[pair];
      const card = find(`[data-ep-state="${state}"]`);
      card.querySelector('.ep-distance').textContent = fmt(length)+' Å';
      card.querySelector('.ep-index').textContent = fmt(wbi);
      find(`[data-ep-show="${state}"] span`).textContent = fmt(length)+' Å';
    }
    geometry();
    const changes = sides.map(s => fmt(r[s].pairs[pair][1])).join(' / ');
    const detail = observations[key][pair];
    find('#ep-status').textContent = `${pair} · Wiberg indices (−, saddle, +) ${changes}. ${detail}`;
  }

  function audit(state,point) {
    const center = state==='center';
    const roots = ['internal','complex','unrestricted'].map(t => fmt(point.roots[t],4)).join(' / ');
    const extra = center ?
      `<p>One imaginary mode. The next frequency is ${freq(point.second)}. The original analytic Hessian sets both directions.</p>` :
      `<p>${point.accepted} downhill steps · ${point.rejected} rejected · ${point.turns} gradient turns over 90°. Travel from the seed was ${fmt(point.arc)} Å √u.</p>
       <p>${point.optTrials} optimizer evaluations. All 21 vibrations are real. The lowest curvature changed by ${fmt(100*Math.abs(point.soft.gradient/point.soft.analytic-1),2)}% in a gradient check at ±${point.soft.step} Å.</p>`;
    const history = point.secondary;
    const warnings = point.direct.residualWarnings.map(w =>
      `<p class="ep-restart">Iterative response residual ${sci(w.value)} exceeded ${sci(w.target)}. The minimum frequency shown uses the direct solve.</p>`).join('');
    const restart = history ?
      `<p>The first ${history.firstOptTrials} evaluations reached a saddle (${freq(history.firstLowest)}). Both new starts gave the same connectivity. The other start (${fmt(history.otherSeed)} Å) took ${history.otherOptTrials} evaluations and has lowest frequency ${freq(history.otherLowest)}.</p>` : '';
    return `<article><h4>${history?'+ after restart · minimum':captions[state]}</h4>
      <p>${fmt(point.energy,9)} Eh<br>ΔE ${fmt(center ? 0 : point.deltaEV,4)} eV · |g| ${sci(point.grad)} Eh/bohr</p>
      <p>Löwdin charges · F ${fmt(point.lowdin[8])} e · Cl ${fmt(point.lowdin[7])} e</p>
      <p>Lowest orbital roots (Eh)<br>${roots}</p>${restart}${extra}
      <p>Direct response check · largest frequency difference ${sci(point.direct.maxFrequencyDifference)} cm⁻¹.</p>
      ${warnings}</article>`;
  }

  function chooseChannel() {
    pressed('data-ep-channel',key);
    fitKind = key==='anti' ? 'proper' : 'entrance';
    const r = data.cases[key];
    for (const state of sides) {
      const card = find(`[data-ep-state="${state}"]`);
      card.querySelector('.ep-formula').textContent = formulas[state==='plus'?key:state];
      card.querySelector('.ep-frequency').textContent = freq(r[state].lowest);
      card.querySelector('header b').textContent = r[state].secondary ? '+ after restart' : captions[state];
    }
    const follow = r.plus.secondary;
    find('[data-ep-show="plus"]').firstChild.textContent = follow ? '+ restart' : short.plus;
    const notice = find('.ep-restart');
    notice.hidden = !follow;
    notice.textContent = follow ?
      `The + start first reached another saddle (${freq(follow.firstLowest)}). Both signs of its unstable mode were relaxed separately. The + card shows the minimum from the new +${fmt(follow.seed)} Å start.` : '';
    find('.ep-checks').innerHTML = sides.map(state => audit(state,r[state])).join('');
    find('.ep-inversion').textContent = key==='back' ?
      `The signed volume at Cα changes from ${fmt(r.minus.pyramidal)} to ${fmt(r.plus.pyramidal)} using unit vectors toward Cβ and the two H atoms in fixed order. The H atoms are equivalent.` : '';
    choosePair();
  }

  function mount() {
    if (mounted) return;
    mounted = true;
    const match = data.entrance;
    const matchText = match.sameWithinTolerance ?
      'Both − starts reached matching reactant complexes.' : 'The − starts gave distinct structures under the matching criteria.';
    const archive = data.downloads['endpoints.zip'];
    const links = [
      ['endpoints.zip', `Replay ZIP · ${fmt(archive.bytes/1048576,1)} MiB`],
      ['stationary.csv','Structures CSV'],['stationary.xyz','Coordinates XYZ'],
      ['evaluations.csv','All trials CSV'],['summary.json','Summary JSON']
    ];
    root.innerHTML = `
      <div class="ep-top">
        <div class="ep-group" role="group" aria-label="RHF reaction">
          ${Object.entries(channels).map(([k,name]) => `<button type="button" data-ep-channel="${k}">${name}</button>`).join('')}
        </div>
        <strong>${data.model} · gas phase · charge −1 · 44 electrons</strong>
      </div>
      <p class="ep-boundary">Starting at ±0.040 Å along each original saddle’s unstable mode, we followed a short mass-weighted descent and then optimized all nine atoms freely. No IRC, barrier or rate was determined.</p>
      <p class="ep-restart" hidden></p>
      <div class="ep-tools">
        <div class="ep-pairs" role="group" aria-label="Measure one atom pair in all three structures">
          ${pairs.map(p => `<button type="button" data-ep-pair="${p}">${p}</button>`).join('')}
        </div>
        <label>Rotate view <input id="ep-tilt" type="range" min="-60" max="60" value="0" step="2">
          <output for="ep-tilt" id="ep-angle"></output></label>
      </div>
      <div class="ep-switch" role="group" aria-label="Display a stationary structure">
        ${sides.map(s => `<button type="button" data-ep-show="${s}">${short[s]}<span></span></button>`).join('')}
      </div>
      <div class="ep-cards">
        ${sides.map(s => `<article data-ep-state="${s}">
          <header><b>${captions[s]}</b><span class="ep-frequency"></span></header>
          <div class="ep-picture"></div><div class="ep-formula"></div>
          <div class="ep-meter"><strong class="ep-distance"></strong><span>Wiberg index <b class="ep-index"></b></span></div>
        </article>`).join('')}
      </div>
      <p id="ep-status" role="status"></p>
      <p class="ep-key">Orange marks the selected pair. Small circles are other H atoms. Gray dashes mark changing contacts at the saddle. Each view is scaled separately. Distances use 3D coordinates. The dimensionless Wiberg index measures electron sharing in this basis.</p>
      <details class="ep-audit">
        <summary>Check the stationary points and compare the reactant complexes</summary>
        <p><strong>${matchText}</strong> All-atom RMSD ${sci(match.rmsAngstrom)} Å after rotation and equivalent H exchanges. |ΔE| ${sci(match.energyGapEh)} Eh. Largest frequency difference ${fmt(match.maxFrequencyDifference,4)} cm⁻¹.</p>
        <p class="ep-inversion"></p>
        <div class="ep-fit">
          <div class="ep-overlay"></div>
          <div>
            <h4>Do the structures overlap?</h4>
            <div class="ep-group" role="group" aria-label="Compare two calculated geometries">
              <button type="button" data-ep-fit="entrance">Reactants</button>
              <button type="button" data-ep-fit="proper">E2 restarts</button>
              <button type="button" data-ep-fit="mirrored">E2 reflected</button>
            </div>
            <p><strong class="ep-residual" role="status"></strong></p>
            <p class="ep-alignment"></p>
          </div>
        </div>
        <div class="ep-checks"></div>
        <p>ΔE is the electronic energy relative to this channel’s RHF saddle. Counts include every optimizer trial. A turn measures the angle between consecutive projected gradients. Some optimizer trials went uphill.</p>
        <p>Each card reports the lowest mode. Minima use the direct orbital response. Saddles retain the original Hessians. Orbital roots use the PySCF internal, real-to-complex and unrestricted conventions in that order. All three tests concern local electronic stability. See the replay ZIP for solver messages and limits.</p>
        <p class="ep-sha">SHA-256 <code>${archive.sha256}</code></p>
      </details>
      <div class="ep-download">${links.map(([file,label]) => `<a href="fluoride-endpoints/${file}" download>${label} ↓</a>`).join('')}</div>`;
    selectState();
    chooseChannel();
    find('#ep-tilt').addEventListener('input',geometry);
    find('.ep-audit').addEventListener('toggle',compareFits);
    root.addEventListener('click',event => {
      const button = event.target.closest('button');
      if (!button) return;
      const {epChannel,epPair,epShow,epFit} = button.dataset;
      if (epChannel && key!==epChannel) {
        key = epChannel;
        pair = key==='anti' ? 'H–F' : 'F–Cα';
        chooseChannel();
      } else if (epPair) {
        pair = epPair;
        choosePair();
      } else if (epShow) {
        side = epShow;
        selectState();
      } else if (epFit) {
        fitKind = epFit;
        compareFits();
      }
    });
  }

  function reveal() {
    if (location.hash!=='#rhf-endpoints') return;
    if (parent) parent.open = true;
    panel.open = true;
    mount();
    panel.scrollIntoView({block:'start',behavior:'instant'});
    panel.querySelector('summary').focus({preventScroll:true});
  }
  const intro = parent?.querySelector('.fr-intro');
  if (intro) {
    const shortcut = document.createElement('a');
    shortcut.href = '#rhf-endpoints';
    shortcut.textContent = 'Explore relaxed RHF structures ↓';
    shortcut.className = 'ep-shortcut';
    shortcut.addEventListener('click',reveal);
    intro.append(' ',shortcut);
  }
  panel.addEventListener('toggle',() => { if (panel.open) mount(); });
  if (panel.open) mount();
  window.addEventListener('hashchange',reveal);
  window.addEventListener('pageshow',() => { if (location.hash==='#rhf-endpoints') requestAnimationFrame(reveal); });
  reveal();
})();
