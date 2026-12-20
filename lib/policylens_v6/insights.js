'use strict';
(() => {
 const data=window.PL.insights;
 const all=data.records, levelNames=['国家级','省级','地级'];
 const names=Object.keys(cats);
 const provs=[...new Set(all.filter(r=>r.level!=='国家级').map(r=>r.province).filter(Boolean))].sort((a,b)=>a.localeCompare(b,'zh'));
 const state={level:'全部',group:'省域',regions:[],start:'2013',end:'2026',theme:'',partial:false,history:false,share:false};
 const knownYears=all.map(r=>r.year).filter(y=>/^\d{4}$/.test(y)).map(Number);
 const years=Array.from({length:Math.max(...knownYears,2026)-Math.min(...knownYears,2013)+1},(_,i)=>String(Math.min(...knownYears,2013)+i));
 const cities=[...new Set(all.filter(r=>r.city).map(r=>r.province+' / '+r.city))].sort((a,b)=>a.localeCompare(b,'zh'));
 const groupKey=r=>r.level==='国家级'?'全国':state.group==='地级'?r.province+' / '+r.city:r.province;
 const eligible=r=>(state.partial||!r.partial)&&(state.history||!r.historical)&&(state.level==='全部'||r.level===state.level)&&(state.group!=='地级'||r.level==='地级')&&(!state.regions.length||state.regions.includes(groupKey(r)))&&(!state.theme||r.cat.startsWith(state.theme));
 const pct=(n,d)=>d?(n*100/d).toFixed(1)+'%':'—';
 const empty='<p class="quiet">当前筛选没有可计算记录。请调整筛选条件；无记录不代表无政策。</p>';
 const safeLink=r=>L(r.url,r.title)||E(r.title);
 const listRecords=a=>'<details class="row"><summary>查看示例文件（最多 10 份）</summary>'+a.slice(0,10).map(r=>'<div class="row">'+safeLink(r)+'<small>'+E([r.level,r.province,r.city,r.year,r.no].filter(Boolean).join(' · '))+'</small></div>').join('')+'</details>';
 const panel=(title,sub,body,note)=>'<article class="card spaced"><h2>'+title+'</h2><p class="sub">'+sub+'</p>'+body+'<p class="method">'+note+'</p></article>';
 const bar=(name,n,d,share=false,color='#00756d')=>'<div class="insight-bar"><span>'+E(name)+'</span><span class="analysis-track"><i style="width:'+(d?100*n/d:0)+'%;background:'+color+'"></i></span><b>'+E(share?pct(n,d):n)+'</b></div>';
 function table(head,rows){return '<div class="tablewrap"><table><thead><tr>'+head.map(x=>'<th>'+E(x)+'</th>').join('')+'</tr></thead><tbody>'+rows.map(r=>'<tr>'+r.map(x=>'<td>'+E(x)+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>'}
 function trend(a,unknown){
  const yy=Array.from({length:+state.end-+state.start+1},(_,i)=>String(+state.start+i));
  const counts=yy.map(y=>({y,n: a.filter(r=>r.year===y).length,levels:levelNames.map(l=>a.filter(r=>r.year===y&&r.level===l).length)}));
  const max=Math.max(1,...counts.map(x=>x.n)); const palette=['#006d66','#2565ac','#9d5d1c'];
  const plot='<div class="legend">'+levelNames.map((l,i)=>'<span><i style="background:'+palette[i]+'"></i>'+l+'</span>').join('')+'</div><div class="insight-trend">'+counts.map(x=>'<div class="insight-year" title="'+E(x.y+'：'+x.n+' 份；'+levelNames.map((l,i)=>l+' '+x.levels[i]).join('，'))+'"><b>'+x.n+'</b><div class="insight-stack" style="height:'+100*x.n/max+'%">'+x.levels.map((n,i)=>'<i style="height:'+(x.n?100*n/x.n:0)+'%;background:'+palette[i]+'"></i>').join('')+'</div><small>'+x.y+'</small></div>').join('')+'</div>';
  const peak=counts.reduce((p,c)=>c.n>p.n?c:p,counts[0]);
  return panel('政策年度演变趋势','按数据表归属年份统计文件数，国家、省、市以不同颜色区分。',a.length?plot+table(['年份',...levelNames,'合计'],counts.map(x=>[x.y,...x.levels,x.n])):empty,'当前范围中 '+unknown+' 份没有有效年份，不进入时间分析。'+(a.length?'收录峰值为 '+peak.y+' 年（'+peak.n+' 份）。':'')+' 年度收录差异也受采集覆盖影响，2026 年为阶段性增量。');
 }
 function profiles(a,base){
  const colors=['#00756d','#2565ac','#9d5d1c','#4a9e96','#7d91ad','#b78751','#48666a','#acb9c2'];
  const keys=state.theme.length===1?names.filter(k=>k.startsWith(state.theme)):state.theme?[state.theme]:['A','B','C'];
  const groupNames=state.regions.length?state.regions:[...new Set(base.map(groupKey))].filter(Boolean).sort((x,y)=>x.localeCompare(y,'zh'));
  const stats=groupNames.map(g=>{const rows=a.filter(r=>groupKey(r)===g);const total=rows.length;return {g,rows,total,counts:keys.map(k=>rows.filter(r=>r.cat.startsWith(k)).length)}});
  const max=Math.max(1,...stats.map(r=>r.total));
  const legend='<div class="legend">'+keys.map((k,i)=>'<span><i style="background:'+colors[i]+'"></i>'+E(k+' '+(cats[k]||compactGroups[k]))+'</span>').join('')+'<span><i style="background:#bfcbd0"></i>未分类</span></div>';
  const bars=stats.map(r=>'<div class="insight-profile"><span>'+E(r.g)+'</span><div class="insight-composition" aria-label="'+E(r.g+' '+r.total+' 份')+'">'+r.counts.map((n,i)=>'<i title="'+E(keys[i]+' '+n+' 份 '+pct(n,r.total))+'" style="width:'+(state.share?(r.total?100*n/r.total:0):100*n/max)+'%;background:'+colors[i]+'"></i>').join('')+'<i title="未分类" style="width:'+(100*(r.total-r.counts.reduce((a,b)=>a+b,0))/(state.share?(r.total||1):max))+'%;background:#bfcbd0"></i></div><b>'+r.total+' 份</b></div>').join('');
  return panel('多地区政策结构比较','省域包含本省省级与所属地级文件；国家级只计全国，地级模式仅计各市自身发文。可切换数量与占比。',stats.length?legend+bars+table(['地区',...keys.map(k=>k+' '+(cats[k]||compactGroups[k])),'样本量'],stats.map(r=>[r.g,...r.counts.map(n=>state.share?pct(n,r.total):n),r.total])):empty,'占比分母为每个地区当前筛选下全部入选文件；主分类仅计一次，未分类仍在分母内。少量样本不自动判断地区侧重。');
 }
 function levels(a){
  return panel('国家、省、市政策层级比较','不同发文层级独立统计，不将国家文件重复分配给地方。',a.length?levelNames.map((l,i)=>bar(l,a.filter(r=>r.level===l).length,a.length,true,['#006d66','#2565ac','#9d5d1c'][i])).join('')+table(['层级','收录量','占比',...Object.keys(groups).map(k=>compactGroups[k])],levelNames.map(l=>{const r=a.filter(x=>x.level===l);return [l,r.length,pct(r.length,a.length),...Object.keys(groups).map(k=>r.filter(x=>x.cat.startsWith(k)).length)]})):empty,'各层级的数量与占比仅为当前样本结构，不衡量行政层级的重要性。');
 }
 function tools(a){
  const hits=data.toolRules.map(([name,words])=>({name,rows:a.filter(r=>words.some(w=>(r.title+' '+r.scope).includes(w)))}));
  return panel('政策工具类型分析','在标题和适用范围内匹配已有工具词表，一份文件可匹配多项。',a.length?hits.map(h=>bar(h.name,h.rows.length,a.length,true)+listRecords(h.rows)).join(''):empty,'每项分母为 '+a.length+' 份；多标签占比不相加。关键词只是核读线索，不代表真实工具发生或实际执行。');
 }
 function combo(a){
  const annotated=a.filter(r=>r.tags.length&&names.includes(r.cat)); const pairs=new Map();
  annotated.forEach(r=>{const tags=[...new Set([r.cat,...r.tags])].filter(k=>names.includes(k)).sort();tags.forEach((x,i)=>tags.slice(i+1).forEach(y=>{const key=x+' / '+y;if(!pairs.has(key))pairs.set(key,[]);pairs.get(key).push(r)}))});
  const top=[...pairs.entries()].sort((a,b)=>b[1].length-a[1].length||a[0].localeCompare(b[0])).slice(0,10);
  return panel('政策组合：主题共同标注','仅在有辅助标签的文件中观察两个二级主题共同出现的频次。',table(['层级','有辅助标签','筛选内文件'],levelNames.map(l=>[l,annotated.filter(r=>r.level===l).length,a.filter(r=>r.level===l).length]))+(top.length?top.map(([k,r])=>bar(k.split(' / ').map(x=>x+' '+cats[x]).join(' ＋ '),r.length,annotated.length,true)+listRecords(r)).join(''):empty),'有效辅助标签样本 '+annotated.length+'/'+a.length+'。无标签不能理解为无协同；共同标注只是主题共现，不证明政策协同或联合执行。当前地级数据没有辅助标签。');
 }
 window.renderInsights=()=>{
  const root=get('insights');
  const base=all.filter(eligible);const a=base.filter(r=>/^\d{4}$/.test(r.year)&&r.year>=state.start&&r.year<=state.end);
  const options=(state.group==='地级'?cities:['全国',...provs]).filter(Boolean);
  root.innerHTML=window.PL_GUIDE('如何使用多维政策分析？','设置共同的样本口径，查看年度趋势、地区结构、层级、工具和主题共同标注。',['选择发文层级、统计地区、年份区间及主题。','地区可多选；不选地区时统计全部适用地区。','默认排除局部适用记录和历史辖区，可自主纳入。','切换地区数量或占比，展开工具及共同标注结果核对政策原文。'],'所有图表来自已收录政策文件，排除执行证据，不是政策效果估计。')+
  '<article class="card"><h2>分析范围</h2><div class="toolbar insight-filters"><label>发文层级 <select id="inLevel">'+['全部',...levelNames].map(x=>option(x,x,state.level)).join('')+'</select></label><label>地区口径 <select id="inGroup">'+['省域','地级'].map(x=>option(x,x,state.group)).join('')+'</select></label><label>起始年份 <select id="inStart">'+years.map(x=>option(x,x,state.start)).join('')+'</select></label><label>结束年份 <select id="inEnd">'+years.map(x=>option(x,x,state.end)).join('')+'</select></label><label>政策主题 <select id="inTheme">'+option('','全部主题',state.theme)+Object.entries(groups).map(([k,n])=>option(k,k+' '+n,state.theme)).join('')+names.map(k=>option(k,k+' '+cats[k],state.theme)).join('')+'</select></label><label class="cmp-check"><input type="checkbox" id="inPartial" '+(state.partial?'checked':'')+'> 纳入局部适用</label><label class="cmp-check"><input type="checkbox" id="inHistory" '+(state.history?'checked':'')+'> 纳入历史辖区</label></div><details class="row" '+(state.regions.length?'open':'')+'><summary>选择比较地区（'+(state.regions.length?state.regions.length+' 个':'全部')+'）</summary><div class="insight-region-list">'+options.map(x=>'<label><input type="checkbox" data-in-region="'+E(x)+'" '+(state.regions.includes(x)?'checked':'')+'> '+E(x)+'</label>').join('')+'</div><button class="action" id="inClear">清空地区选择</button></details><div class="toolbar"><strong class="count">有效年份样本 '+a.length+' 份</strong><span class="sub">缺年份 '+base.filter(r=>!/^\d{4}$/.test(r.year)).length+' 份另列</span><label>地区指标 <select id="inShare">'+option('count','数量',state.share?'share':'count')+option('share','占比',state.share?'share':'count')+'</select></label></div></article>'+
  trend(a,base.filter(r=>!/^\d{4}$/.test(r.year)).length)+profiles(a,base)+levels(a)+tools(a)+combo(a);
  [['inLevel','level'],['inGroup','group'],['inStart','start'],['inEnd','end'],['inTheme','theme'],['inPartial','partial'],['inHistory','history'],['inShare','share']].forEach(([id,k])=>get(id).onchange=e=>{state[k]=e.target.type==='checkbox'?e.target.checked:k==='share'?e.target.value==='share':e.target.value;if(k==='group'){state.regions=[];state.level=state.group==='地级'?'地级':'全部'}if(k==='level'&&state.group==='地级'&&state.level!=='地级'){state.group='省域';state.regions=[]}if(state.start>state.end){if(k==='start')state.end=state.start;else state.start=state.end}window.renderInsights();get(id)?.focus()});
  root.querySelectorAll('[data-in-region]').forEach(el=>el.onchange=()=>{state.regions=el.checked?[...state.regions,el.dataset.inRegion]:state.regions.filter(x=>x!==el.dataset.inRegion);window.renderInsights();root.querySelectorAll('[data-in-region]').forEach(x=>{if(x.dataset.inRegion===el.dataset.inRegion)x.focus()})});
  get('inClear').onclick=()=>{state.regions=[];window.renderInsights()};
 };
 window.renderQuality=()=>'<details class="data-audit"><summary>查看字段质量与地区覆盖</summary><p>下表按去重政策记录统计字段是否存在；链接格式有效不代表网页可达或原文已核验。政策主库与局部适用均计入。</p>'+table(['层级','政策数','有年份','有来源链接','有主分类','有辅助标签'],data.quality.map(r=>[r.level,r.count,pct(r.dated,r.count),pct(r.linked,r.count),pct(r.classified,r.count),pct(r.tagged,r.count)]))+'<p>现行地级单位覆盖：有底稿记录的单位 / 名录单位。直辖市不虚设地级，历史辖区另列。</p>'+table(['省域','已收录单位','名录单位','覆盖率'],data.coverage.map(r=>[r.province,r.covered,r.units,pct(r.covered,r.units)]))+'</details>';
})();
