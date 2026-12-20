'use strict';
(()=>{
 const M=window.PL_METRICS, data=window.PL.insights;
 const name=k=>k+' '+(cats[k]||compactGroups[k]||k);
 const f=n=>n===null?'—':n.toFixed(3), pct=n=>(100*n).toFixed(1)+'%';
 const esc=E;
 const table=(heads,rows)=>'<div class="tablewrap"><table><thead><tr>'+heads.map(x=>'<th>'+esc(x)+'</th>').join('')+'</tr></thead><tbody>'+rows.map(x=>'<tr>'+x.map(v=>'<td>'+esc(v)+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>';
 const insight=t=>'<div class="insight-note"><b>数据洞察</b><p>'+esc(t)+'</p></div>';
 const block=(id,title,desc,content,reading)=>'<article id="ins-'+id+'" class="card spaced"><h2>'+title+'</h2><p class="sub">'+desc+'</p>'+content+'<details class="row"><summary>方法与解读边界</summary><p>'+esc(reading)+'</p></details></article>';
 const metrBars=(items,field)=>'<div class="metric-bars">'+items.slice(0,40).map(x=>'<div class="insight-bar"><span>'+esc(x.g)+'</span><span class="analysis-track"><i style="width:'+100*x[field]+'%;background:#00756d"></i></span><b>'+f(x[field])+'</b></div>').join('')+'</div>'+(items.length>40?'<p class="sub">图形展示前40个地区，完整结果见下表；可选择具体地区。</p>':'');
 const no='<p class="quiet">当前筛选不满足分析条件。请选择更长时间区间、更多类别或有足够记录的地区。</p>';
 function coverage(region,s){if(s.group!=='省域'||s.level==='省级'||s.level==='国家级'||region==='全国')return null;const c=data.coverage.find(x=>x.province===region);return c&&c.units?c.covered/c.units:null}
 window.advancedPanels=(a,state,groupKey,groupNames,drill)=>{
  const keys=state.theme.length===1?Object.keys(cats).filter(k=>k.startsWith(state.theme)):state.theme?[state.theme]:state.detail==='l2'?Object.keys(cats):Object.keys(groups);
  const regions=groupNames.filter(g=>g!=='全国');
  const models=regions.map(g=>({g,...M.profile(a.filter(r=>groupKey(r)===g),keys,coverage(g,state)),coverage:coverage(g,state)}));
  const valid=models.filter(x=>x.eligible), invalid=models.filter(x=>!x.eligible);
  const reasons=invalid.length?'<details class="row"><summary>未进入计算的地区（'+invalid.length+'）</summary>'+table(['地区','有效分类数','筛选文件数','原因'],invalid.map(x=>[x.g,x.n,x.total,x.reason]))+'</details>':'';
  const threshold='采用主分类且类别集合固定。每地区至少10份有效分类、分类完整率≥90%；涉及地级发文的省域，若有现行地级名录则覆盖率须≥80%。覆盖率是快照名录收录率，不是时间段完整率。未分类不参与指标分母。阈值为操作性规则，不是统计显著性检验。';
  const gran='<label>结构分类粒度 <select id="inDetail">'+option('l1','一级主题',state.detail)+option('l2','二级主题',state.detail)+'</select></label>';
  const validNote='<p class="sub">共同类别 '+keys.length+' 个 · 合格地区 '+valid.length+' / '+models.length+'（全国记录不与地方混合比较）</p>';
  let out=block('diversity','政策集中度与多样性','衡量各地已收录政策主题的集中或均衡程度。',gran+validNote+(valid.length?'<div class="metric-grid"><div><h3>主题集中度 HHI</h3>'+metrBars(valid,'hhi')+'</div><div><h3>标准化多样性</h3>'+metrBars(valid,'normalized')+'</div></div>'+table(['地区','有效样本','HHI','Shannon H','标准化多样性'],valid.map(x=>[x.g,x.n,f(x.hhi),f(x.entropy),f(x.normalized)]))+insight((()=>{const high=[...valid].sort((a,b)=>b.hhi-a.hhi)[0],low=[...valid].sort((a,b)=>b.normalized-a.normalized)[0];return '当前合格样本中，'+high.g+'的主题集中度最高（HHI '+f(high.hhi)+'）；'+low.g+'的标准化多样性最高（'+f(low.normalized)+'）。这仅描述文件构成。'})()):no)+reasons,'HHI = Σp²，类别数为K时理论范围1/K至1；Shannon H = −Σp ln p，标准化H/Hmax=H/ln K，0至1。0项按0处理。'+threshold);
  let pairs=[];for(let i=0;i<valid.length;i++)for(let j=i+1;j<valid.length;j++)pairs.push({a:valid[i],b:valid[j],v:M.cosine(valid[i].shares,valid[j].shares)});
  pairs.sort((a,b)=>b.v-a.v||a.a.g.localeCompare(b.a.g));
  const cap=40, canMatrix=valid.length<=cap&&valid.length>=2;
  const heat=v=>v>=.9?'#0a625c':v>=.75?'#3c968b':v>=.5?'#b0d7ce':'#e8f3f0';
  let matrix=canMatrix?'<div class="tablewrap heatmap"><table><thead><tr><th>地区</th>'+valid.map(x=>'<th scope="col">'+esc(x.g)+'</th>').join('')+'</tr></thead><tbody>'+valid.map((x,i)=>'<tr><th scope="row">'+esc(x.g)+'</th>'+valid.map((y,j)=>{const v=M.cosine(x.shares,y.shares);return '<td><button class="heatcell" data-pair-i="'+i+'" data-pair-j="'+j+'" style="background:'+heat(v)+';color:'+(v>=.75?'white':'#173d39')+'" aria-label="'+esc(x.g+' 与 '+y.g+' 相似度 '+f(v))+'">'+f(v)+'</button></td>'}).join('')+'</tr>').join('')+'</tbody></table></div><div id="inPairDetail" aria-live="polite"></div>':valid.length>cap?'<p class="quiet">超过40个合格地区，请多选需要比较的地区以绘制完整矩阵。</p>':no;
  out+=block('similarity','地区政策结构相似度','比较固定主题类别占比向量的余弦相似度。点击矩阵单元格查看类别差异与样本。',validNote+matrix+(pairs.length?insight((pairs.length===1?''+pairs[0].a.g+' 与 '+pairs[0].b.g+' 的主题结构相似度为 '+f(pairs[0].v)+'。':Math.abs(pairs[0].v-pairs.at(-1).v)<1e-10?'所有合格地区组合的主题结构相似度相同（'+f(pairs[0].v)+'）。':'相似度最高的地区组合为 '+pairs[0].a.g+' 与 '+pairs[0].b.g+'（'+f(pairs[0].v)+'）；最低为 '+pairs.at(-1).a.g+' 与 '+pairs.at(-1).b.g+'（'+f(pairs.at(-1).v)+'）。')+' 相似度不表示政策文本相同或有传导关系。'):'')+reasons,'余弦相似度 = (p·q)/(|p||q|)，0至1，越接近1代表主题份额向量方向越接近。'+threshold);
  const start=Number(state.start),end=Number(state.end),mid=Math.floor((start+end)/2);
  const cut=state.cut>=start&&state.cut<end?state.cut:mid;
  const changes=end>start?regions.map(g=>{const rows=a.filter(r=>groupKey(r)===g),cov=coverage(g,state),early=M.profile(rows.filter(r=>Number(r.year)<=cut),keys,cov),late=M.profile(rows.filter(r=>Number(r.year)>cut),keys,cov);return {g,early,late,v:early.eligible&&late.eligible?M.change(early.shares,late.shares):null}}):[];
  const changed=changes.filter(x=>x.v!==null).sort((a,b)=>b.v-a.v);
  let evo=end>start?'<label>前期截止年份 <select id="inCut">'+Array.from({length:end-start},(_,i)=>String(start+i)).map(y=>option(y,y,String(cut))).join('')+'</select></label><p class="sub">前期 '+start+'–'+cut+'；后期 '+(cut+1)+'–'+end+'。</p>':'<p class="quiet">请选择至少两个年份。</p>';
  evo+=changed.length?metrBars(changed,'v')+table(['地区','前期有效样本','后期有效样本','总变差距离','占比上升最大类别'],changed.map(x=>{const ds=x.late.shares.map((p,i)=>p-x.early.shares[i]),i=ds.indexOf(Math.max(...ds));return [x.g,x.early.n,x.late.n,f(x.v),name(keys[i])+' '+(100*ds[i]).toFixed(1)+' 个百分点']}))+insight('两期都合格的 '+changed.length+' 个地区中，'+changed[0].g+'的收录主题结构差异最大（'+f(changed[0].v)+'）。不能据此推断政策本身造成了变化。'):no;
  if(changes.length>changed.length)evo+='<details class="row"><summary>未满足两期样本条件（'+(changes.length-changed.length)+'）</summary>'+table(['地区','前期有效分类','后期有效分类','排除原因'],changes.filter(x=>x.v===null).map(x=>[x.g,x.early.n,x.late.n,[x.early.reason,x.late.reason].filter(Boolean).join('；')]))+'</details>';
  out+=block('evolution','政策结构跨期演变','同一地区前后两段的主分类份额变化。',evo,'总变差距离 TV = ½Σ|p后−p前|，0至1，越大表示收录结构变化越大。两期独立应用样本规则，年度档案覆盖变化可能影响比较。'+threshold);
  const k=Math.max(2,Math.min(5,Number(state.k)||3)), canCluster=valid.length>=2*k&&valid.length<=cap;
  let clusterBody='<label>探索性分组数 <select id="inK">'+[2,3,4,5].map(x=>option(String(x),String(x),String(k))).join('')+'</select></label>'+validNote;
  if(canCluster){const clusters=M.cluster(valid,k);clusterBody+=clusters.map((c,i)=>{const mean=keys.map((_,j)=>c.reduce((s,x)=>s+x.shares[j],0)/c.length),idx=mean.indexOf(Math.max(...mean));return '<div class="insight-cluster"><b>组 '+(i+1)+' · '+c.length+' 个地区</b><p>'+esc(c.map(x=>x.g).join('、'))+'</p><small>组内地区等权平均占比最高：'+esc(name(keys[idx]))+'（'+pct(mean[idx])+'）</small></div>'}).join('')+insight('按所选的 '+k+' 组得到描述性分类，组号不是等级，单地区组不代表独特政策模式。')}else clusterBody+='<p class="quiet">探索性聚类需至少2×分组数个合格地区，且最多40个。请调整地区范围或分组数。</p>';
  out+=block('cluster','地区政策类型探索','按主题份额的相似性形成探索性分组。',clusterBody,'平均连接层次聚类：以1−余弦相似度为距离，每次合并平均距离最小的两组。人为指定2–5组；未做显著性或最优组数检验，不能作为政策类型的正式定论。'+threshold);
  return {html:out,bind(root,rerender){
   for(const [id,k] of [['inDetail','detail'],['inCut','cut'],['inK','k']]){const el=root.querySelector('#'+id);if(el)el.onchange=e=>{state[k]=k==='detail'?e.target.value:Number(e.target.value);rerender();root.querySelector('#'+id)?.focus()}}
   root.querySelectorAll('[data-pair-i]').forEach(el=>el.onclick=()=>{const x=valid[+el.dataset.pairI],y=valid[+el.dataset.pairJ];const dest=root.querySelector('#inPairDetail');dest.innerHTML='<div class="method"><b>'+esc(x.g)+' / '+esc(y.g)+'</b> · 相似度 '+f(M.cosine(x.shares,y.shares))+table(['类别',x.g,y.g,'差值（百分点）'],keys.map((k,i)=>[name(k),pct(x.shares[i]),pct(y.shares[i]),(100*(x.shares[i]-y.shares[i])).toFixed(1)]))+'<button type="button" class="action" id="inPairFiles">查看两地分类政策明细</button></div>';dest.querySelector('button').onclick=()=>drill((x.g===y.g?x.g:x.g+' / '+y.g),a.filter(r=>[x.g,y.g].includes(groupKey(r))))})
  }};
 };
})();
