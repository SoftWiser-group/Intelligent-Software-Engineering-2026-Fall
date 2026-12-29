(function () {
  'use strict';
  const B=window.BattleGame,C=B.Config;
  const state={held:new Set(),pressed:new Set(),aimPos:null};
  const actions={KeyQ:'meleeBasic',KeyE:'rangedBasic',KeyR:'meleeSkill',KeyF:'rangedSkill'};
  const gameKeys=new Set(['KeyW','KeyA','KeyS','KeyD','ArrowUp','ArrowLeft','ArrowDown','ArrowRight','KeyP','KeyN',...Object.keys(actions)]);
  let attached=false;
  function clear() {state.held.clear();state.pressed.clear();state.aimPos=null;}
  function attach(onCommand) {
    if(attached) return; attached=true;
    window.addEventListener('keydown',e=>{
      if(e.ctrlKey||e.altKey||e.metaKey||!gameKeys.has(e.code)) return;
      if(e.code.startsWith('Arrow')) e.preventDefault();
      if(e.repeat) return;
      if(e.code==='KeyP') {onCommand('TOGGLE_PAUSE');return;}
      if(e.code==='KeyN') {onCommand('RESTART');return;}
      if(B.Game.session.state!=='PLAYING'||state.held.has(e.code)) return;
      state.held.add(e.code);if(actions[e.code]) state.pressed.add(actions[e.code]);
    });
    window.addEventListener('keyup',e=>state.held.delete(e.code));
    document.getElementById('arena').addEventListener('mousemove',e=>{
      if(B.Game.session.state!=='PLAYING') return;
      const rect=e.currentTarget.getBoundingClientRect();
      const x=(e.clientX-rect.left)*C.map.width/rect.width,y=(e.clientY-rect.top)*C.map.height/rect.height;
      if(x>=0&&x<=C.map.width&&y>=0&&y<=C.map.height) state.aimPos={x,y};
    });
    window.addEventListener('blur',()=>{clear();onCommand('PAUSE');});
    document.addEventListener('visibilitychange',()=>{if(document.hidden){clear();onCommand('PAUSE');}});
  }
  function consumeStep() {
    const has=(a,b)=>state.held.has(a)||state.held.has(b);
    const move={x:Number(has('KeyD','ArrowRight'))-Number(has('KeyA','ArrowLeft')),y:Number(has('KeyS','ArrowDown'))-Number(has('KeyW','ArrowUp'))};
    const result={move,pressed:new Set(state.pressed),aimPos:state.aimPos?{...state.aimPos}:null};
    state.pressed.clear();return result;
  }
  B.Input={state,attach,consumeStep,clear};
})();
