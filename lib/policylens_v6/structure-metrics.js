'use strict';
// Pure, dependency-free statistics; exported for node unit tests as well.
(function(root){
 const MIN=10, MIN_CLASSIFIED=.9, MIN_COVERAGE=.8;
 function profile(rows,keys,coverage=null){
  const counts=keys.map(k=>rows.filter(r=>r.cat.startsWith(k)).length);
  const n=counts.reduce((a,b)=>a+b,0), total=rows.length;
  const shares=counts.map(v=>n?v/n:0);
  const reason=keys.length<2?'至少需要两个可比较类别':n<MIN?'有效分类文件少于 '+MIN+' 份':n/total<MIN_CLASSIFIED?'分类完整率低于 90%':coverage!==null&&coverage<MIN_COVERAGE?'现行地级名录覆盖率低于 80%':'';
  const hhi=shares.reduce((a,p)=>a+p*p,0);
  const entropy=-shares.reduce((a,p)=>a+(p?p*Math.log(p):0),0);
  return {counts,n,total,shares,hhi:n?hhi:null,entropy:n?entropy:null,normalized:n&&keys.length>1?entropy/Math.log(keys.length):null,reason,eligible:!reason};
 }
 function cosine(a,b){const norm=v=>Math.sqrt(v.reduce((s,x)=>s+x*x,0));const d=norm(a)*norm(b);return d?Math.min(1,Math.max(0,a.reduce((s,x,i)=>s+x*b[i],0)/d)):null}
 function change(a,b){return .5*a.reduce((s,x,i)=>s+Math.abs(x-b[i]),0)}
 // Deterministic average-linkage agglomerative clustering (cosine distance).
 function cluster(items,k){
  if(!Number.isInteger(k)||k<2||k>items.length) return [];
  const d=items.map(a=>items.map(b=>1-cosine(a.shares,b.shares)));
  let c=items.map((_,i)=>[i]);
  const avg=(a,b)=>a.reduce((s,i)=>s+b.reduce((t,j)=>t+d[i][j],0),0)/(a.length*b.length);
  while(c.length>k){let best=[0,1],v=Infinity;for(let i=0;i<c.length;i++)for(let j=i+1;j<c.length;j++){const dist=avg(c[i],c[j]);if(dist<v-1e-12){v=dist;best=[i,j]}}const [i,j]=best;c[i]=c[i].concat(c[j]);c.splice(j,1)}
  return c.map(g=>g.map(i=>items[i]));
 }
 root.PL_METRICS={profile,cosine,change,cluster,MIN,MIN_CLASSIFIED,MIN_COVERAGE};
 if(typeof module!=='undefined'&&module.exports)module.exports=root.PL_METRICS;
})(typeof window!=='undefined'?window:{});
