'use strict';
(()=>{
 // Keep exact curated node IDs and previous links. Consolidate only uniquely matched
 // policy IDs (or identical titled source URLs); never infer by topic similarity.
 function build(pool){
  const nodes=new Map(), aliases=new Map(), raw=Object.entries(pool).flatMap(([province,seq])=>seq.map(n=>({...n,province})));
  for(const n of raw){const key=n.match?'policy:'+n.match.id:n.url&&n.relation!=='unverified'?'source:'+n.step+':'+n.url+':'+n.title:'node:'+n.id; aliases.set(n.id,key);if(!nodes.has(key))nodes.set(key,{...n,key,provinces:[],records:[]});const node=nodes.get(key);if(!node.provinces.includes(n.province))node.provinces.push(n.province);node.records.push(n)}
  const edges=new Map();for(const n of raw){const from=aliases.get(n.previous),to=aliases.get(n.id);if(!from||from===to||!to||!['explicit_or_approval','related_noncausal'].includes(n.relation))continue;const key=JSON.stringify([from,to,n.relation]);if(!edges.has(key))edges.set(key,{from,to,relation:n.relation,records:[]});edges.get(key).records.push(n)}
  return {nodes:[...nodes.values()],edges:[...edges.values()],raw};
 }
 window.PL_BUILD_NETWORK=build;
 let mode='all',chosen='';
 window.networkPanel=pool=>{
  const g=build(pool), nodes=g.nodes.filter(n=>n.relation!=='unverified'), pending=g.raw.filter(n=>n.relation==='unverified');
  const edges=g.edges.filter(e=>mode==='all'||e.relation==='explicit_or_approval');
  const cols=[1,2,3,4].map(i=>nodes.filter(n=>Number(n.step)===i));
  const positions=new Map(), h=Math.max(170,...cols.map(c=>c.length*84+55));
  cols.forEach((c,i)=>c.forEach((n,j)=>positions.set(n.key,{x:20+i*240,y:45+j*84+(h-55-c.length*84)/2})));
  const lines=edges.map(e=>{const a=positions.get(e.from),b=positions.get(e.to);if(!a||!b)return '';return '<path d="M'+(a.x+206)+' '+(a.y+32)+' C'+(a.x+224)+' '+(a.y+32)+' '+(b.x-18)+' '+(b.y+32)+' '+b.x+' '+(b.y+32)+'" fill="none" stroke="'+(e.relation==='explicit_or_approval'?'#18877e':'#aa763b')+'" stroke-width="2.2" '+(e.relation==='related_noncausal'?'stroke-dasharray="6 5"':'')+' />'}).join('');
  const heads=['国家政策','省级响应','地级措施','执行证据'];
  const cards=nodes.map((n,i)=>{const p=positions.get(n.key);if(!p)return '';return '<button class="network-node '+(n.key===chosen?'selected':'')+'" style="left:'+p.x+'px;top:'+p.y+'px" data-network-node="'+i+'" title="'+E(n.title)+'"><small>'+E(n.provinces.join('、'))+'</small><b>'+E(n.title)+'</b></button>'}).join('');
  const active=nodes.find(n=>n.key===chosen)||nodes[0];if(active)chosen=active.key;
  const detail=n=>'<h3>'+E(n.title)+'</h3><p>'+E(n.text)+'</p><p class="sub">'+E(n.provinces.join('、')+' · '+n.tag)+'</p>'+L(n.url,'查看原始证据')+' '+(n.match?L(n.match.url,'政策库原文'):'')+'<ul>'+g.edges.filter(e=>e.from===n.key||e.to===n.key).map(e=>'<li>'+E((e.from===n.key?'下游：':'上游：')+(g.nodes.find(x=>x.key===(e.from===n.key?e.to:e.from))?.title||'')+' · '+(e.relation==='explicit_or_approval'?'明确承接／审批':'相关线索')+' · '+e.records.map(r=>r.edge).join('、'))+' '+e.records.map(r=>L(r.url,'关联材料')).filter(Boolean).join(' ')+'</li>').join('')+'</ul>';
  return {html:'<article class="card spaced" id="policy-network"><div class="cardtop"><h2>政策关联网络</h2><label>关系范围 <select id="networkMode">'+option('all','明确承接与相关线索',mode)+option('direct','仅明确承接／审批',mode)+'</select></label></div><p class="sub">当前主线的已整理分支合并展示；点击节点追溯来源，实线为明确承接或审批，虚线仅为相关线索。待核节点在下方列示，不绘制推断连线。</p><div class="legend"><span>节点 '+nodes.length+' 个</span><span>明确关系 '+edges.filter(e=>e.relation==='explicit_or_approval').length+' 条</span><span>相关线索 '+edges.filter(e=>e.relation==='related_noncausal').length+' 条</span><span>待核记录 '+pending.length+' 条</span></div><div class="network-scroll"><div class="network-canvas" style="height:'+h+'px">'+heads.map((x,i)=>'<span class="network-heading" style="left:'+(20+i*240)+'px">'+x+'</span>').join('')+'<svg width="970" height="'+h+'" aria-hidden="true">'+lines+'</svg>'+cards+'</div></div><div class="method" id="networkDetail" aria-live="polite">'+(active?detail(active):'暂无已关联节点')+'</div>'+(pending.length?'<details class="row"><summary>待核记录（未连线）</summary>'+pending.map(n=>'<p>'+E(n.province+' · '+n.title+' · '+n.edge)+' '+L(n.url,'来源')+'</p>').join('')+'</details>':'')+'<p class="method">仅使用已有链表中的 previous_node_id 和关系类型，按唯一政策匹配或同标题同来源合并节点。没有证据的潜在关系不会被补造；此网络不是全量政策库关联图。</p></article>',bind(){get('networkMode').onchange=e=>{mode=e.target.value;render();get('networkMode')?.focus()};get('policy-network').querySelectorAll('[data-network-node]').forEach(el=>el.onclick=()=>{const n=nodes[+el.dataset.networkNode];chosen=n.key;get('networkDetail').innerHTML=detail(n);get('policy-network').querySelectorAll('[data-network-node]').forEach(b=>b.classList.toggle('selected',b===el))})}};
 };
})();
