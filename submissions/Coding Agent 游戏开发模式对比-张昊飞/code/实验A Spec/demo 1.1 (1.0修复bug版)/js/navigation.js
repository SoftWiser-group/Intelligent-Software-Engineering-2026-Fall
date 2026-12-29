(function () {
  'use strict';
  const B=window.BattleGame,C=B.Config,G=B.Geometry;
  const grid={cols:C.map.cols,rows:C.map.rows,size:C.map.cellSize,obstacles:C.map.obstacles};
  const center=(c,r)=>({x:grid.size*(c+0.5),y:grid.size*(r+0.5)});
  const cell=p=>({c:G.clamp(Math.floor(p.x/grid.size),0,grid.cols-1),r:G.clamp(Math.floor(p.y/grid.size),0,grid.rows-1)});
  const cells=[];
  for(let r=0;r<grid.rows;r++) for(let c=0;c<grid.cols;c++) if(G.legal({halfW:18,halfH:18},center(c,r))) cells.push({c,r,...center(c,r)});
  const key=p=>p.r*grid.cols+p.c;
  const walkable=new Set(cells.map(key));
  function nearest(actor,target) {
    return cells.filter(p=>G.legal(actor,p)).slice().sort((a,b)=>G.distance(a,target)-G.distance(b,target)||a.r-b.r||a.c-b.c)[0];
  }
  function findPath(actor,start,goal) {
    const s=cell(start),end=cell(goal),open=[],nodes=new Map(),closed=new Set();
    const h=p=>Math.abs(p.c-end.c)+Math.abs(p.r-end.r);
    const first={...s,g:0,h:h(s),parent:null}; first.f=first.h; open.push(first);nodes.set(key(s),first);
    while(open.length) {
      // Deterministic A*: f, h, row, column; neighbors are up, right, down, left.
      open.sort((a,b)=>a.f-b.f||a.h-b.h||a.r-b.r||a.c-b.c);
      const n=open.shift(); if(key(n)===key(end)) {
        const path=[]; for(let p=n;p;p=p.parent) path.push(center(p.c,p.r));
        path.reverse(); if(path.length===1) return [{...goal}];
        path.push({...goal}); return path;
      }
      closed.add(key(n));
      for(const [dc,dr] of [[0,-1],[1,0],[0,1],[-1,0]]) {
        const p={c:n.c+dc,r:n.r+dr},k=key(p);
        if(p.c<0||p.r<0||p.c>=grid.cols||p.r>=grid.rows||!walkable.has(k)||closed.has(k)) continue;
        const old=nodes.get(k),g=n.g+1;
        if(old && old.g<=g) continue;
        if(old) {old.g=g;old.f=g+old.h;old.parent=n;}
        else {const v={...p,g,h:h(p),f:g+h(p),parent:n};nodes.set(k,v);open.push(v);}
      }
    }
    return null;
  }
  function clearPath(e) { e.path=[];e.pathIndex=0;e.pathGoalCell=null;e.repathRemaining=0; }
  function moveToward(e,requested,w,dt) {
    const goal=G.legal(e,requested,w.obstacles)?requested:nearest(e,requested);
    if(!goal) return;
    let budget=e.moveSpeed*dt;
    if(G.safeSegment(e,e.pos,goal,w)) { e.path=[];e.pathIndex=0; return advance(e,goal,budget,w); }
    const targetCell=cell(goal);
    const changed=!e.pathGoalCell || key(e.pathGoalCell)!==key(targetCell);
    if((!e.path.length || changed) && e.repathRemaining===0) {
      e.path=findPath(e,e.pos,goal,grid)||[];e.pathIndex=0;e.pathGoalCell=targetCell;e.repathRemaining=C.timings.repath;
    }
    while(budget>1e-9 && e.pathIndex<e.path.length) {
      // All visited waypoints share one step's budget; reaching a node never grants extra movement.
      const node=e.path[e.pathIndex],dist=G.distance(e.pos,node);
      if(dist<1e-8) {e.pathIndex++;continue;}
      const used=advance(e,node,budget,w);budget-=used;
      if(G.distance(e.pos,node)<1e-8) e.pathIndex++; else break;
    }
  }
  function advance(e,goal,budget,w) {
    const dist=G.distance(e.pos,goal),amount=Math.min(dist,budget),dir=G.unit({x:goal.x-e.pos.x,y:goal.y-e.pos.y});
    const result=G.moveActor(e,{x:dir.x*amount,y:dir.y*amount},w.obstacles,C.map);
    return Math.hypot(result.actual.x,result.actual.y);
  }
  B.Navigation={grid,cells,cell,findPath,moveToward,clearPath};
})();
