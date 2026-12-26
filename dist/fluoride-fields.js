/* Load the calculated plane only after the reader requests a field. */
(() => {
  'use strict';
  const cache=new Map();
  function load(c) {
    const meta=c.plane;
    if(cache.has(c.id))return cache.get(c.id);
    const promise=new Promise((resolve,reject)=>{
      if(!/^(rhf|dense)-(anti|back)$/.test(c.id)||meta.script!==`fluoride/${c.id}-field.js`) {
        reject(new Error('Unknown density record'));
        return;
      }
      const script=document.createElement('script');
      script.src=meta.script+'?v=0.5.0';
      script.onload=()=>{
        try{
          const encoded=window.SorgFluorideFields[c.id];
          const raw=atob(encoded);
          const size=meta.width*meta.height*5;
          if(raw.length!==4*size)throw new Error('Unexpected plane length');
          const buffer=Uint8Array.from(raw,x=>x.charCodeAt(0)).buffer;
          const view=new DataView(buffer);
          const values=Float32Array.from({length:size},(_,i)=>view.getFloat32(4*i,true));
          if(!values.every(v=>Number.isFinite(v)&&v>=0))throw new Error('Bad density');
          delete window.SorgFluorideFields[c.id];
          resolve(values);
        }catch(e){reject(e);}
      };
      script.onerror=()=>reject(new Error('Density file unavailable'));
      document.head.append(script);
    });
    cache.set(c.id,promise);
    return promise;
  }

  function paint(canvas,values,step,kind) {
    const ctx=canvas.getContext('2d');
    const w=canvas.width,h=canvas.height,n=w*h;
    const pixels=ctx.createImageData(w,h);
    const rho=kind==='rho';
    const base=[254,254,249];
    const teal=[31,101,97], indigo=[56,91,155], orange=[192,77,22];
    for(let i=0;i<n;i++) {
      const value=values[step*n+i]-(rho?0:values[2*n+i]);
      const tint=rho?teal:value<0?orange:indigo;
      const t=Math.sqrt(Math.min(1,Math.abs(value)/(rho ? .26 : .024)));
      for(let j=0;j<3;j++) pixels.data[i*4+j]=base[j]+t*(tint[j]-base[j]);
      pixels.data[i*4+3]=255;
    }
    ctx.putImageData(pixels,0,0);
  }
  async function show(host,c,step,kind,pair) {
    const output=host.querySelector('.fr-sample');
    const container=host.querySelector('.fr-picture');
    output.hidden=kind==='atoms';
    if(output.hidden)return;
    const canvas=document.createElement('canvas');
    const {width:w,height:h,projected,visible}=c.plane;
    canvas.width=w;
    canvas.height=h;
    canvas.tabIndex=0;
    canvas.setAttribute('role','img');
    canvas.setAttribute('aria-label',`${kind==='rho'?'Electron density':'Density difference'} on a fixed plane. Tap or use arrow keys to inspect pixels.`);
    output.textContent='Loading density samples…';
    container.prepend(canvas);
    try{
      const values=await load(c);
      if(!canvas.isConnected)return;
      paint(canvas,values,step,kind);
      const target=document.createElement('span');
      target.className='fr-sampler';
      target.setAttribute('aria-hidden','true');
      container.append(target);
      const n=w*h;
      const [p1,p2]=pair.map(i=>projected[step][visible.indexOf(i)]);
      let x=Math.floor((p1[0]+p2[0])*.5*w/360);
      let y=Math.floor((p1[1]+p2[1])*.5*h/152);
      function read() {
        x=Math.min(w-1,Math.max(0,x));
        y=Math.min(h-1,Math.max(0,y));
        const i=y*w+x;
        const density=values[step*n+i], delta=density-values[2*n+i];
        const fmt=v=>Math.abs(v)>=100?v.toFixed(1):v.toPrecision(4);
        target.style.left=`${100*(x+.5)/w}%`;
        target.style.top=`${100*(y+.5)/h}%`;
        output.textContent=`ρ ${fmt(density)} · Δρ ${delta>0?'+':''}${fmt(delta)} e/bohr³`;
        output.dataset.pixel=x+','+y;
      }
      canvas.addEventListener('click',event=>{
        const b=canvas.getBoundingClientRect();
        x=Math.floor(w*(event.clientX-b.left)/b.width);
        y=Math.floor(h*(event.clientY-b.top)/b.height);
        read();
      });
      canvas.addEventListener('keydown',event=>{
        const d={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowDown:[0,1],ArrowUp:[0,-1]}[event.key];
        if(!d)return;
        event.preventDefault();
        x+=d[0]; y+=d[1]; read();
      });
      read();
    }catch(e){
      if(!canvas.isConnected)return;
      canvas.remove();
      output.textContent='Density plane unavailable. Geometry and the original array download remain available.';
      cache.delete(c.id);
    }
  }
  window.SorgFluorideMap={show};
})();
