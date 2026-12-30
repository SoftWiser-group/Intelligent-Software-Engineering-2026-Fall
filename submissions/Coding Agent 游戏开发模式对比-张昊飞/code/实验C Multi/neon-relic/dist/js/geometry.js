/* Geometry: explicit runtime dependencies; classic script for file:// support. */
(() => {
  'use strict';
  const M = window.NeonRelicModules = window.NeonRelicModules || {};
  M.installGeometry = function installGeometry(R) {
    const clamp = (v,a,b) => Math.max(a,Math.min(b,v));
    const dist = (a,b) => Math.hypot(a.x-b.x,a.y-b.y);
    const angleDiff = (a,b) => Math.atan2(Math.sin(a-b),Math.cos(a-b));
    const blocked = (x,y,r) => x-r<24 || y-r<24 || x+r>R.W-24 || y+r>R.H-24 || R.obstacles.some(o=>circleRect(x,y,r,o));
    function circleRect(x,y,r,o) {
        const dx=x-clamp(x,o.x,o.x+o.w), dy=y-clamp(y,o.y,o.y+o.h);
        return dx*dx+dy*dy < r*r || (r===0 && x>=o.x && x<=o.x+o.w && y>=o.y && y<=o.y+o.h);
      }

    function segmentIntersectsRect(x1,y1,x2,y2,o) {
        let lo=0,hi=1;
        for(const [p,d,min,max] of [[x1,x2-x1,o.x,o.x+o.w],[y1,y2-y1,o.y,o.y+o.h]]) {
          if(Math.abs(d)<1e-8) {if(p<min||p>max)return false;}
          else {let a=(min-p)/d,b=(max-p)/d;if(a>b)[a,b]=[b,a];lo=Math.max(lo,a);hi=Math.min(hi,b);if(lo>hi)return false;}
        }
        return hi>=0&&lo<=1;
      }

    function pointSegmentDistanceSquared(px,py,x1,y1,x2,y2) {
        const dx=x2-x1,dy=y2-y1,length=dx*dx+dy*dy;
        const t=length?clamp(((px-x1)*dx+(py-y1)*dy)/length,0,1):0;
        return (px-x1-t*dx)**2+(py-y1-t*dy)**2;
      }

    function lineClear(x1,y1,x2,y2,r=0) {
        // Exact swept circle vs rectangle: square-expanded AABBs trap valid corner positions.
        return !R.obstacles.some(o=>{
          if(segmentIntersectsRect(x1,y1,x2,y2,o))return true;
          if(!r)return false;
          const pointRect=(x,y)=>(x-clamp(x,o.x,o.x+o.w))**2+(y-clamp(y,o.y,o.y+o.h))**2;
          let nearest=Math.min(pointRect(x1,y1),pointRect(x2,y2));
          for(const [x,y] of [[o.x,o.y],[o.x+o.w,o.y],[o.x,o.y+o.h],[o.x+o.w,o.y+o.h]])nearest=Math.min(nearest,pointSegmentDistanceSquared(x,y,x1,y1,x2,y2));
          return nearest<r*r-1e-7;
        });
      }

    function moveEntity(e,dx,dy) {
        const parts=Math.max(1,Math.ceil(Math.max(Math.abs(dx),Math.abs(dy))/6));
        for(let i=0;i<parts;i++) {
          const nx=clamp(e.x+dx/parts,24+e.r,R.W-24-e.r);
          if(!blocked(nx,e.y,e.r))e.x=nx;
          const ny=clamp(e.y+dy/parts,24+e.r,R.H-24-e.r);
          if(!blocked(e.x,ny,e.r))e.y=ny;
        }
      }

    function safePoint(x,y,r=20) {
        if(!blocked(x,y,r))return {x,y};
        for(let d=30;d<800;d+=30) for(let a=0;a<R.TAU;a+=Math.PI/8) {
          const p={x:clamp(x+Math.cos(a)*d,26+r,R.W-26-r),y:clamp(y+Math.sin(a)*d,26+r,R.H-26-r)};
          if(!blocked(p.x,p.y,r))return p;
        }
        return {x:120,y:350};
      }

    function route(e,target) {
        if(lineClear(e.x,e.y,target.x,target.y,e.r))return target;
        if(R.state.time>=e.repathAt||!e.path.length) {
          e.repathAt=R.state.time+.32;
          const margin=e.r+8,nodes=[{x:e.x,y:e.y},{x:target.x,y:target.y}];
          R.obstacles.forEach(o=>[{x:o.x-margin,y:o.y-margin},{x:o.x+o.w+margin,y:o.y-margin},{x:o.x+o.w+margin,y:o.y+o.h+margin},{x:o.x-margin,y:o.y+o.h+margin}].forEach(p=>{if(!blocked(p.x,p.y,e.r+1))nodes.push(p);}));
          const costs=nodes.map(()=>Infinity),prev=nodes.map(()=>-1),done=new Set();costs[0]=0;
          for(let k=0;k<nodes.length;k++) {
            let u=-1;for(let i=0;i<nodes.length;i++)if(!done.has(i)&&(u<0||costs[i]<costs[u]))u=i;
            if(u<0||!Number.isFinite(costs[u])||u===1)break;done.add(u);
            for(let v=1;v<nodes.length;v++)if(!done.has(v)&&lineClear(nodes[u].x,nodes[u].y,nodes[v].x,nodes[v].y,e.r)){
              const c=costs[u]+dist(nodes[u],nodes[v]);if(c<costs[v]){costs[v]=c;prev[v]=u;}
            }
          }
          e.path=[];if(Number.isFinite(costs[1])){let i=1;while(i>0){e.path.unshift(nodes[i]);i=prev[i];}}
        }
        // Reach the corner before following the next edge; skipping early cuts into walls.
        while(e.path.length&&dist(e,e.path[0])<1.5)e.path.shift();return e.path[0]||target;
      }

    function approach(e,target,speed,dt) {
        const goal=route(e,target),dx=goal.x-e.x,dy=goal.y-e.y,d=Math.hypot(dx,dy);
        if(d>1)moveEntity(e,dx/d*Math.min(d,speed*dt),dy/d*Math.min(d,speed*dt));
      }
    Object.assign(R, { circleRect, segmentIntersectsRect, pointSegmentDistanceSquared, lineClear, moveEntity, safePoint, route, approach, clamp, dist, angleDiff, blocked });
  };
})();
