import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import test from 'node:test';

const html=readFileSync(new URL('../index.html',import.meta.url),'utf8');
let imports=0;

async function runPage(t){
  const elements=new Map();
  let draws=0;
  const drawing=new Proxy({setTransform(){draws++;}},{
    get:(target,key)=>target[key]??(()=>({addColorStop(){}}))
  });
  function element(attributes={}){
    return {
      ...attributes,
      textContent:'',
      dataset:{...attributes.dataset},style:{setProperty(){}},events:{},
      getContext:()=>drawing,
      getBoundingClientRect:()=>({left:0,top:0,right:1000,bottom:562.5,width:1000,height:562.5}),
      querySelectorAll(selector){return this.children?.[selector]??[];},
      addEventListener(type,listener){this.events[type]=listener;},
      setAttribute(){},
      scrollIntoView(){this.scrolls=(this.scrolls??0)+1;},
      setPointerCapture(){},
      focus(){this.focused=true;}
    };
  }
  for(const [,tag,id] of html.matchAll(/(<[^>]+\bid="([^"]+)"[^>]*>)/g)){
    elements.set('#'+id,element({hidden:/\bhidden\b/.test(tag),disabled:/\bdisabled\b/.test(tag)}));
  }
  assert.match(html,/class="survival"/);
  elements.set('.survival',element());
  const buttons=attribute=>[...html.matchAll(new RegExp(`<button[^>]+data-${attribute}="([^"]+)"[^>]*>`,'g'))]
    .map(([,value])=>element({dataset:{[attribute==='item'?'item':'buildingAction']:value}}));
  const items=buttons('item'), buildingActions=buttons('building-action');
  const get=selector=>{
    assert.ok(elements.has(selector),`missing production DOM element ${selector}`);
    return elements.get(selector);
  };
  get('#backpack-list').children={'[data-item]':items};
  get('#building-menu').children={'[data-building-action]':buildingActions};

  let nextFrame, time=0;
  const oldDocument=globalThis.document, oldRAF=globalThis.requestAnimationFrame;
  globalThis.requestAnimationFrame=listener=>{nextFrame=listener;};
  const document=globalThis.document={
    querySelector:get,hidden:false,events:{},
    createElement:()=>element(),
    addEventListener(type,listener){this.events[type]=listener;}
  };
  t.after(()=>{
    globalThis.document=oldDocument;
    globalThis.requestAnimationFrame=oldRAF;
  });
  await import(`../main.js?test=${++imports}`);
  const tick=(elapsed=0)=>{time+=elapsed;nextFrame(time);};
  const click=id=>get('#'+id).events.click();
  function item(kind){items.find(button=>button.dataset.item===kind).events.click();}
  function buildingAction(action){buildingActions.find(button=>button.dataset.buildingAction===action).events.click();}
  function pointer(x,y,kind='mouse'){
    return {pointerId:1,pointerType:kind,button:0,clientX:x,clientY:y,timeStamp:time,preventDefault(){}};
  }
  function tap(x,y,kind='mouse'){
    const sea=get('#sea');
    sea.events.pointerdown(pointer(x,y,kind));
    sea.events.pointerup(pointer(x,y,kind));
  }
  return {get,document,tick,click,item,items,buildingAction,pointer,tap,drawCount:()=>draws};
}

test('the production page starts its clock on request and resets after failure',async t=>{
  const {get,document,tick,click}=await runPage(t);
  tick();
  tick(180_000);
  assert.equal(get('#welcome').hidden,false);
  assert.equal(get('#status').textContent,'等待开始');
  assert.equal(get('#water-bar').value,80);
  assert.equal(get('#food-bar').value,80);
  assert.equal(get('#day').textContent,'第 1 天');
  assert.equal(get('#cast').disabled,true);
  assert.doesNotMatch(html,/id="craft-workbench"/);
  assert.equal(get('#building-menu').hidden,true);

  click('start');
  tick(1000);
  assert.equal(get('#water-bar').value,80,'waiting time is not charged to the new run');
  assert.equal(get('#welcome').hidden,true);
  tick(15_000);
  assert.ok(Math.abs(get('#water-bar').value-77)<1e-8);
  assert.ok(Math.abs(get('#food-bar').value-77.3)<1e-8);

  document.hidden=true;
  document.events.visibilitychange();
  tick(300_000);
  document.hidden=false;
  document.events.visibilitychange();
  tick(1000);
  assert.ok(Math.abs(get('#water-bar').value-77)<1e-8);
  assert.equal(get('#day').textContent,'第 1 天');
  assert.equal(get('#daylight').textContent,'白昼');
  click('sleep');
  assert.equal(get('#daylight').textContent,'夜晚');
  assert.equal(get('#day').textContent,'第 1 天');
  assert.ok(get('#water-bar').value<77&&get('#water-bar').value>71);

  tick(600_000);
  assert.equal(get('#restart').hidden,false);
  click('restart');
  tick(200_000);
  assert.equal(get('#welcome').hidden,false);
  assert.equal(get('#start').focused,true);
  assert.equal(get('#restart').hidden,true);
  assert.equal(get('#water-bar').value,80);
  assert.equal(get('#day').textContent,'第 1 天');
  assert.equal(get('#daylight').textContent,'白昼');
  assert.equal(get('#wood').textContent,'0');
  assert.equal(get('#rod').textContent,'1');
});

test('salvage menu enters and cancels touch aiming, then casts into the water',async t=>{
  const {get,tick,click,item,buildingAction,pointer,tap}=await runPage(t);
  click('start');tick();item('rod');click('item-primary');
  const sea=get('#sea');
  function catchAt(side,charge=0){
    const x=500+side*150*Math.cos(Math.PI/6),y=165;
    tap(x,y);tick(16);sea.events.pointerdown(pointer(x,y));
    if(charge)tick(charge);
    sea.events.pointerup(pointer(x,y));tick(4300);
  }
  catchAt(1);catchAt(-1);catchAt(1,880);
  click('end-fishing');tap(500,220);
  buildingAction('craftSalvage');click('building-close');item('salvage');click('item-primary');
  tap(470,240);tick(850);tap(470,220);
  assert.equal(get('#building-title').textContent,'打捞钩');
  buildingAction('aimSalvage');
  assert.equal(get('#building-menu').hidden,true);
  assert.equal(get('#cancel-salvage').hidden,false);
  assert.equal(get('#bench-shortcut').hidden,true);
  click('cancel-salvage');
  assert.equal(get('#cancel-salvage').hidden,true);
  tap(470,220);buildingAction('aimSalvage');
  sea.events.pointerdown(pointer(470,300,'touch'));
  sea.events.pointercancel(pointer(470,300,'touch'));
  sea.events.pointerup(pointer(470,300,'touch'));
  assert.equal(get('#cancel-salvage').hidden,false);
  tap(470,300,'touch');
  assert.equal(get('#cancel-salvage').hidden,true);
  tick(100);
  assert.match(get('#cast-tip').textContent,/打捞钩正在运行/);
});

test('mouse and touch catches fund construction, moving a running filter and claiming water',async t=>{
  const {get,tick,click,item,items,buildingAction,pointer,tap}=await runPage(t);
  click('start');
  tick();
  const sea=get('#sea'),cast=get('#cast');
  assert.equal(items[0].dataset.item,'rod');
  assert.equal(items.find(button=>button.dataset.item==='rod').hidden,false);
  assert.equal(items.find(button=>button.dataset.item==='wood').hidden,true);
  assert.equal(items.find(button=>button.dataset.item==='workbench').hidden,true);
  assert.equal(get('#cast-tip').textContent,'点击虚线框中的建筑进行操作。');
  const aimX=side=>500+side*150*Math.cos(Math.PI/6);
  function catchAt(side,kind,charge=0,expected=null){
    const x=aimX(side),y=165;
    tap(x,y,kind);
    tick(16);
    assert.equal(cast.disabled,false);
    const control=kind==='touch'?cast:sea;
    control.events.pointerdown(pointer(x,y,kind));
    if(charge)tick(charge);
    if(expected)assert.match(get('#cast-tip').textContent,new RegExp(`落点对准${expected}`));
    control.events.pointerup(pointer(x,y,kind));
    tick(4300);
  }
  assert.equal(get('#cast').disabled,true);
  tap(aimX(1),165);
  assert.equal(get('#cast').disabled,true);
  item('rod');
  assert.equal(get('#item-title').textContent,'钓竿');
  assert.equal(get('#item-primary').textContent,'开始钓鱼');
  click('item-primary');
  assert.equal(get('#item-menu').hidden,true);
  assert.equal(get('#end-fishing').hidden,false);

  catchAt(1,'mouse',0,'木板');
  assert.equal(get('#wood').textContent,'1');
  assert.equal(get('#cast-tip').textContent,'收到木板 +1');
  catchAt(-1,'touch',0,'木板');
  catchAt(1,'mouse',520,'木板');
  catchAt(-1,'touch',520,'木板');
  catchAt(1,'mouse',880,'塑料片');
  assert.equal(get('#wood').textContent,'4');
  assert.equal(get('#plastic').textContent,'1');
  click('end-fishing');
  assert.equal(get('#cast').disabled,true);
  assert.equal(get('#end-fishing').hidden,true);

  tap(500,220);
  assert.equal(get('#building-menu').hidden,false);
  assert.equal(get('#building-title').textContent,'工作台');
  assert.equal(get('#building-menu').scrolls,undefined);
  assert.equal(get('.survival').scrollTop,0);
  get('.survival').scrollTop=42;
  tick(20);
  assert.equal(get('.survival').scrollTop,42);
  buildingAction('craftFilter');
  assert.equal(get('#filter').textContent,'1');

  click('building-close');
  assert.equal(get('#building-menu').hidden,true);
  item('filter');
  click('item-primary');
  sea.events.pointerdown(pointer(470,240,'touch'));
  sea.events.pointercancel(pointer(470,240,'touch'));
  sea.events.pointerup(pointer(470,240,'touch'));
  assert.equal(get('#status').textContent,'等待放置');
  tap(500,220);
  assert.match(get('#feedback').textContent,/已有建筑/);
  tap(470,240);
  tick(850);
  tap(470,221);
  assert.equal(get('#building-title').textContent,'海水过滤器');
  assert.match(get('#building-state').textContent,/装入海水/);
  buildingAction('fill');
  tick(2000);
  assert.match(get('#building-state').textContent,/正在过滤 · \d+%/);
  const progress=get('#building-progress').value;
  assert.ok(progress>0&&progress<1);
  click('building-move');
  click('cancel-placement');
  assert.equal(get('#filter').textContent,'1');
  tick(10_000);
  item('filter');
  click('item-primary');
  tap(530,240);
  tick(1200);
  tap(530,221);
  assert.ok(get('#building-progress').value>=progress&&get('#building-progress').value<1);
  tick(9000);
  assert.equal(get('#building-progress').value,1);
  assert.match(get('#building-state').textContent,/过滤完成/);
  buildingAction('claim');
  assert.equal(get('#freshwater').textContent,'1');
  click('building-close');
  item('freshwater');
  click('item-primary');
  assert.equal(get('#freshwater').textContent,'0');

  item('wood');
  click('item-primary');
  assert.equal(get('#wood').textContent,'2');
  assert.equal(get('#item-primary').textContent,'确认丢弃');
  click('item-primary');
  assert.equal(get('#wood').textContent,'1');
  item('wood');click('item-primary');click('item-primary');
  assert.equal(get('#wood').textContent,'0');
  assert.equal(items.find(button=>button.dataset.item==='wood').hidden,true);
  assert.equal(get('#item-menu').hidden,true);
});

test('mobile start tolerates rejected fullscreen and suppresses the cast context menu',async t=>{
  const oldMatchMedia=globalThis.matchMedia, oldScreen=globalThis.screen;
  t.after(()=>{globalThis.matchMedia=oldMatchMedia;globalThis.screen=oldScreen;});
  globalThis.matchMedia=()=>({matches:true});
  let locks=0, requests=0;
  globalThis.screen={orientation:{lock(){locks++;return Promise.resolve();}}};
  const {get,document,click}=await runPage(t);
  document.documentElement={requestFullscreen(){requests++;return Promise.reject(new Error('denied'));}};
  click('start');
  await new Promise(resolve=>setImmediate(resolve));
  assert.equal(requests,1);
  assert.equal(locks,0);
  assert.equal(get('#welcome').hidden,true);
  let prevented=false;
  document.events.contextmenu({target:{closest:()=>true},preventDefault(){prevented=true;}});
  assert.equal(prevented,true);
});

test('canceling a touch charge permits another charge',async t=>{
  const {get,click,item,tap,pointer}=await runPage(t);
  click('start');item('rod');click('item-primary');
  tap(700,180,'touch');
  const cast=get('#cast');
  cast.events.pointerdown(pointer(0,0,'touch'));
  assert.equal(cast.dataset.mode,'charging');
  cast.events.pointercancel(pointer(0,0,'touch'));
  assert.equal(cast.dataset.mode,'aiming');
  cast.events.pointerdown(pointer(0,0,'touch'));
  assert.equal(cast.dataset.mode,'charging');
});

test('mobile start requests landscape after fullscreen succeeds',async t=>{
  const oldMatchMedia=globalThis.matchMedia, oldScreen=globalThis.screen;
  t.after(()=>{globalThis.matchMedia=oldMatchMedia;globalThis.screen=oldScreen;});
  globalThis.matchMedia=()=>({matches:true});
  const calls=[];
  globalThis.screen={orientation:{lock(value){calls.push(value);return Promise.resolve();}}};
  const {document,click}=await runPage(t);
  document.documentElement={requestFullscreen(){calls.push('fullscreen');return Promise.resolve();}};
  click('start');
  await new Promise(resolve=>setImmediate(resolve));
  assert.deepEqual(calls,['fullscreen','landscape']);
});

test('touch hold and release launches the cast',async t=>{
  const {get,click,item,tap,pointer,tick}=await runPage(t);
  click('start');tick();item('rod');click('item-primary');
  tap(650,165,'touch');
  const cast=get('#cast');
  cast.events.pointerdown(pointer(0,0,'touch'));
  tick(600);
  assert.equal(cast.dataset.mode,'charging');
  cast.events.pointerup(pointer(0,0,'touch'));
  assert.notEqual(get('#status').dataset.phase,'ready');
});

test('workbench shortcut uses building interaction and hides during conflicting states',async t=>{
  const {get,click,item}=await runPage(t);
  const shortcut=get('#bench-shortcut');
  assert.equal(shortcut.hidden,true);
  click('start');
  assert.equal(shortcut.hidden,false);
  item('rod');
  assert.equal(shortcut.hidden,true);
  click('item-primary');
  assert.equal(shortcut.hidden,true);
  click('end-fishing');
  assert.equal(shortcut.hidden,false);
  click('bench-shortcut');
  assert.equal(get('#building-title').textContent,'工作台');
  assert.equal(get('#building-menu').hidden,false);
  assert.equal(shortcut.hidden,true);
  click('building-move');
  assert.equal(shortcut.hidden,true);
  click('cancel-placement');
  assert.equal(shortcut.hidden,true);
  item('workbench');click('item-primary');
  assert.equal(shortcut.hidden,true);
});

test('building menu puts return and move before workbench recipes',()=>{
  assert.ok(html.indexOf('id="building-close"')<html.indexOf('id="bench-actions"'));
  assert.ok(html.indexOf('id="building-move"')<html.indexOf('id="bench-actions"'));
});

test('canvas resize redraws immediately without advancing the simulation',async t=>{
  const oldObserver=globalThis.ResizeObserver;
  let resize;
  globalThis.ResizeObserver=class {constructor(callback){resize=callback;} observe(){}};
  t.after(()=>{globalThis.ResizeObserver=oldObserver;});
  const {get,click,tick,drawCount}=await runPage(t);
  click('start');tick();tick(1000);
  const water=get('#water').textContent, before=drawCount();
  resize([{contentRect:{width:480}}]);
  assert.equal(drawCount(),before+1);
  assert.equal(get('#water').textContent,water);
  resize([{contentRect:{width:480}}]);
  assert.equal(drawCount(),before+1);
});
