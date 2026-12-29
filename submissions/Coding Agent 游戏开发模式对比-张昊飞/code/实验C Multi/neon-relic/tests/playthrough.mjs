import { loadGame } from './vm-harness.mjs';
const { api } = loadGame(); api.start(42);
const corners = [[160,100],[960,100],[960,600],[160,600]]; let corner = 0;
for (let i=0;i<60*180 && ['playing','bossDying'].includes(api.state.mode);i++) {
  const s=api.state,p=s.player,goal=corners[corner];
  if(Math.hypot(p.x-goal[0],p.y-goal[1])<30)corner=(corner+1)%corners.length;
  api.actions.move(goal[0]-p.x,goal[1]-p.y);
  const e=s.enemies.filter(e=>e.hp>0).sort((a,b)=>Math.hypot(a.x-p.x,a.y-p.y)-Math.hypot(b.x-p.x,b.y-p.y))[0];
  if(e){api.actions.aim(e.x,e.y);api.actions.ranged();api.actions.pierce();api.actions.melee();api.actions.whirlwind();}
  api.step(1/60);
}
const victory={mode:api.state.mode,time:api.state.time,wave:api.state.wave,hp:api.state.player.hp,kills:api.state.kills};
api.start(42);api.step(120);
const idleDefeat={mode:api.state.mode,time:api.state.time,wave:api.state.wave,hp:api.state.player.hp,kills:api.state.kills};
console.log(JSON.stringify({environment:'Node VM, no debug damage/invulnerability',seed:42,victory,idleDefeat},null,2));
if(victory.mode!=='victory'||idleDefeat.mode!=='defeat')process.exitCode=1;

