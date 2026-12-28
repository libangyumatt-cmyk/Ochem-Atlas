'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs');
const {JSDOM}=require('jsdom');
const html=fs.readFileSync('dist/index.html','utf8');
const dom=new JSDOM(html,{url:'https://example.test/Ochem-Atlas/',runScripts:'outside-only',pretendToBeVisual:true});
const w=dom.window,d=w.document,$=s=>d.querySelector(s),$$=s=>[...d.querySelectorAll(s)];
w.HTMLElement.prototype.scrollIntoView=function(){};
w.scrollTo=function(){};
w.HTMLDialogElement.prototype.showModal=function(){this.open=true;};
w.HTMLDialogElement.prototype.close=function(){this.open=false;this.dispatchEvent(new w.Event('close'));};
for(const f of ['data.js','core.js','diagrams.js','learning.js','research-data.js','foundations.js','scf-demo.js','research.js','electron-flow.js','flow.js','fluoride/series.js','fluoride-fields.js','fluoride.js','app.js','navigation.js'])w.eval(fs.readFileSync('dist/'+f,'utf8'));
const visible=()=>$$('main > section').filter(e=>!e.hidden).map(e=>e.id);
const go=id=>{w.location.hash=id;w.dispatchEvent(new w.HashChangeEvent('hashchange'));};
const click=s=>{$(s).click()};
assert.deepEqual(visible(),['home','home-guide']);
assert.equal($$('.primary-nav a').length,5);
assert.equal($$('.workspace-card').length,4);
const sections=['atlas','principles','foundations','reason','electron-flow','map','compare','lab','reaction-lab','research','method'];
for(const id of sections){go(id);assert.deepEqual(visible(),[id]);assert.equal($$('.primary-nav [aria-current="page"]').length,1);}
for(const id of ['model-response','rhf-endpoints','rhf-paths']){
  go(id);assert.deepEqual(visible(),['computed-evidence']);assert.equal($('#model-response').open,true);
  assert.equal($('#fr-content').hidden,id!=='model-response');
  for(const detail of ['rhf-endpoints','rhf-paths'])assert.equal(d.getElementById(detail).hidden,id!==detail);
}
go('foundation-density');assert.deepEqual(visible(),['foundations']);
go('axis-O');assert.deepEqual(visible(),['principles']);
go('atlas');const search=$('#search');search.value='SN2';search.dispatchEvent(new w.Event('input',{bubbles:true}));
const count=$$('.reaction-card').length;assert.ok(count>0&&count<120);
go('reason');go('atlas');assert.equal(search.value,'SN2');assert.equal($$('.reaction-card').length,count);
go('electron-flow');click('#flow-browse');assert.deepEqual(visible(),['atlas']);assert.equal($('#flow-filter').checked,true);
go('home');click('#hero-open');assert.equal($('#reaction-dialog').open,true);click('#close-dialog');assert.deepEqual(visible(),['home','home-guide']);
go('reaction/sn2?step=1');assert.equal($('#reaction-dialog').open,true);click('#close-dialog');assert.deepEqual(visible(),['atlas']);
go('rhf-paths');click('#show-saved');assert.deepEqual(visible(),['atlas']);assert.equal($('#saved-filter').checked,true);
click('.mobile-filter-toggle');assert.equal($('.mobile-filter-toggle').getAttribute('aria-expanded'),'true');assert.ok($('#atlas-filters').classList.contains('mobile-open'));
click('.mobile-filter-toggle');assert.equal($('.mobile-filter-toggle').getAttribute('aria-expanded'),'false');
go('home');d.dispatchEvent(new w.KeyboardEvent('keydown',{key:'/',bubbles:true}));assert.deepEqual(visible(),['atlas']);assert.equal(d.activeElement.id,'search');
console.log('PASS workspace navigation · 11 standalone sections · 3 research subviews · deep links · dialog · saved/flow/search state and filter toggle');
w.close();
