'use strict';
(()=>{
 const P=window.PL, map=P.geo, byName=Object.fromEntries(map.filter(g=>g[0]).map(g=>[g[0],String(g[1]).slice(0,2)]));

 const en=['主表政策','局部适用','执行证据'];
 const stage={D01:'申请／征集',D02:'拟入选',D03:'审批／入库',D04:'对接／授信',D05:'签约',D06:'实放／拨付类',D07:'实施',D08:'统计／绩效'};
 const hist=new Set(P.historical);
 const labels={A:'气候投融资',B:'城市大气治理',C:'双碳与绿色转型'};
 const C=['#eef4f5','#cbe8e3','#8bcac1','#459b93','#075c58'];
 const h=v=>String(v??'').replace(/[&<>"']/g,m=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[m]));
 const safe=(u,label)=>/^https?:\/\//i.test(u||'')?'<a target="_blank" rel="noopener noreferrer" href="'+h(u)+'">'+h(label)+'</a>':'';
 const el=id=>document.getElementById(id);
 const S={region:'广东省',city:'',kind:0,cat:'',stage:'',q:'',page:0};
 const db=new Map();let index={}, serial=0;
 const root=()=>el('municipal');
 function option(k,t,v){return '<option value="'+h(k)+'"'+(String(k)===String(v)?' selected':'')+'>'+h(t)+'</option>'}
 const num=x=>x.toLocaleString('zh-CN');
 const txt=(n)=>n.replace(/市$|地区$|(?:自治州)$/g,'');

 async function choose(region){
   S.region=region;S.city='';S.page=0;
   const n=++serial,code=byName[region];
   if(!index[code]){render();return;}
   if(!db.has(code)){
    root().innerHTML='<div class="card" role="status">正在加载 '+h(region)+' 的地级政策…</div>';
    try{db.set(code,await window.plFetch('cities/'+code+'.json'));}
    catch(err){if(n===serial)root().innerHTML='<article class="card"><h2>暂时未加载成功</h2><p>该省数据未成功加载，不代表没有收录。</p><button class="action" id="cityRetry">重试</button></article>';el('cityRetry')?.addEventListener('click',()=>choose(region));return;}
   }
   if(n===serial)render();
 }
 function render(){
  const d=db.get(byName[S.region]);
  const names=Object.keys(index).sort().map(p=>map.find(g=>String(g[1]).slice(0,2)===p)?.[0]).filter(Boolean);
  let cities=Object.entries(d?.cities||{});
  let filtered=(d?.rows||[]).filter(r=>r[1]===S.kind&&(S.kind!==2||!S.stage||r[10]===S.stage)&&(!S.cat||S.cat==='-'?!S.cat||!r[4]:r[4].startsWith(S.cat)));
  const counts={};for(const a of filtered)counts[a[0]]=(counts[a[0]]||0)+1;
  const listed=filtered.filter(r=>(!S.city||r[0]===S.city)&&(!S.q||[r[2],r[3],r[4],r[13],d.cities[r[0]][0],r[10],stage[r[10]]].join(' ').toLowerCase().includes(S.q.toLowerCase())));
  const max=Math.max(1,Math.ceil(listed.length/12));S.page=Math.max(0,Math.min(max-1,S.page));
  const audit=(d?.rows||[]).reduce((a,r)=>{if(!S.city||S.city===r[0])a[r[1]]++;return a},[0,0,0]);
  const opts=option('','全省地级辖区',S.city)+cities.sort((a,b)=>a[0].localeCompare(b[0])).map(([c,[name]])=>option(c,name+(hist.has(c)?'（历史沿革）':''),S.city)).join('');
  const choice='<label>省份 <select id="cityProv">'+(!names.includes(S.region)?option(S.region,S.region+'（未入库）',S.region):'')+names.map(n=>option(n,n,S.region)).join('')+'</select></label><label>市／州／盟／地区 <select id="citySelect">'+opts+'</select></label>'+(S.kind===2?'<label>执行阶段 <select id="cityStage">'+option('','全部执行阶段',S.stage)+Object.entries(stage).map(([k,v])=>option(k,k+' '+v,S.stage)).join('')+'</select></label>':themeSelectors(S.cat,'city')+'<button type="button" id="uncoded" class="action" aria-pressed="'+(S.cat==='-')+'">原表未分类</button>');
  let svg='';
  if(d&&Object.keys(d.shape).length){
   const highest=Math.max(1,...Object.keys(d.shape).map(c=>counts[c]||0));
   const fill=c=>!d.cities[c]?.[1].some(Boolean)?'#d6e0e3':!counts[c]?C[0]:C[Math.min(4,Math.ceil(4*counts[c]/highest))];
   svg='<svg viewBox="0 0 640 415" class="mapSvg citySvg" role="group" aria-label="'+h(S.region)+'地级分区示意">'+Object.entries(d.shape).map(([c,[n,path,x,y]])=>'<path data-code="'+c+'" role="button" tabindex="0" aria-label="'+h(n+' '+(counts[c]||0)+'条')+'" fill-rule="evenodd" class="region '+(c===S.city?'sel':'')+'" fill="'+fill(c)+'" d="'+path+'"><title>'+h(n+' · '+(counts[c]||0)+' 条')+'</title></path>').join('')+
   Object.entries(d.shape).map(([c,[n,p,x,y]])=>'<text text-anchor="middle" class="map-label" x="'+x+'" y="'+y+'">'+h(txt(n.length>9?n.slice(0,4):n))+'</text>').join('')+'</svg>';
  }
  const cityName=S.city?d?.cities?.[S.city]?.[0]||S.region:S.region;
  const details=listed.slice(S.page*12,S.page*12+12).map(r=>{
   let [code,k,title,no,cat,signed,pub,eff,scope,urls,st,date,status,issuer]=r;
   return '<details class="row"><summary>'+h(title||(stage[st]||'执行证据')+'（原表无独立标题）')+'<small>'+h([d.cities[code][0],en[k],no,cat,(st?(stage[st]||st):''),signed||pub||date].filter(Boolean).join(' · '))+'</small></summary><p class="sub">'+h([issuer,signed?'签发 '+signed:'',pub?'公布 '+pub:'',eff?'施行 '+eff:'',date?'发生 '+date:''].filter(Boolean).join('｜'))+'</p>'+(scope?'<p>适用范围：'+h(scope)+'</p>':'')+(k===2?'<div class="quiet">执行阶段按原表展示。个案可能仍待核，不能据此合计实际资金或估算政策效果。</div>':'')+(status?'<p class="sub">原表证据状态：'+h(status)+'</p>':'')+urls.map((u,i)=>safe(u,'来源 '+(i+1))).join(' · ')+'</details>';
  }).join('');
  root().innerHTML=window.PL_GUIDE('如何使用地级下钻？','选择省份和地级地区，再按政策文件或执行证据筛选。',['先选择省份，再选择市、州、盟或地区。','切换主表政策、局部适用和执行证据，三类记录分开查看。','选择主题或执行阶段，并使用关键词查找具体文件。','展开记录核对适用范围、日期、状态和来源链接。'],'局部适用政策不能直接当作整市适用；执行证据不是政策文件；没有匹配记录也不代表当地没有相关行动。')+'<article class="card"><div class="cardtop"><h2>地级政策下钻</h2><span class="label">阶段性底稿 · 未全量验收</span></div><p class="sub">接入 '+num(P.prefectureCount)+' 条地级政策底稿，另列 '+num(P.executionCount)+' 条执行证据。执行不计入政策数；局部文件不代表整市适用。</p><div class="toolbar">'+choice+'</div><div class="citytabs modes">'+en.map((x,i)=>'<button data-kind="'+i+'" class="'+(i===S.kind?'on':'')+'">'+x+' '+num(audit[i])+'</button>').join('')+'</div></article>'+
   '<div class="grid spaced"><article class="card"><div class="cardtop"><h2>'+h(S.region)+'</h2><span class="label">'+h(en[S.kind])+'</span></div><p class="sub">颜色越深，当前类型的入库记录越多。不用于判断政策强度、完整度或效果。</p>'+ (svg||'<div class="quiet">这一地区没有可显示的地级地图数据。能定位的记录仍可通过右侧列表选择。</div>')+'<div class="legend"><span><i style="background:#d6e0e3"></i>底稿无记录</span><span><i style="background:#eef4f5"></i>当前筛选无匹配</span><span><i style="background:#459b93"></i>匹配较多</span></div><div class="mapnote">底图为课程分析用的地区示意。历史沿革另列，不按现行辖区重复计数；无记录不等于没有政策。</div></article>'+
   '<aside class="card details"><div class="cardtop"><h2>选择辖区</h2><button class="action" id="allCities">查看全省</button></div><div class="citygrid">'+cities.sort((a,b)=>(counts[b[0]]||0)-(counts[a[0]]||0)||a[0].localeCompare(b[0])).map(([c,[n,v]])=>'<button data-code="'+c+'" class="'+(S.city===c?'on':'')+'"><span>'+h(n)+(hist.has(c)?' <small>历史</small>':'')+'</span><b>'+num(counts[c]||0)+'</b></button>').join('')+'</div></aside></div>'+
   '<article class="card spaced" id="municipalRecords"><div class="cardtop"><h2>'+h(cityName)+' · '+h(en[S.kind])+'</h2><span class="label">'+num(listed.length)+' 条匹配</span></div><form class="toolbar" id="cityQueryForm"><label>检索 <input id="cityQuery" placeholder="标题、文号或执行阶段" value="'+h(S.q)+'"></label><button class="action" type="submit">搜索</button>'+(S.q?'<button class="action" type="button" id="cityClear">清除</button>':'')+'</form>'+
   (details||'<div class="quiet">当前筛选没有匹配记录。试试切换记录类型或清除关键词。</div>')+(max>1?'<div class="pagination"><button data-delta="-1" '+(S.page===0?'disabled':'')+'>上一页</button><span>第 '+(S.page+1)+'／'+max+' 页</span><button data-delta="1" '+(S.page+1===max?'disabled':'')+'>下一页</button></div>':'')+'</article>';
  el('cityProv').onchange=e=>choose(e.target.value);
  const select=(code)=>{S.city=code;S.page=0;render();el('citySelect')?.focus({preventScroll:true})};
  el('citySelect').onchange=e=>select(e.target.value);el('allCities').onclick=()=>select('');
  for(const [id,k] of [['citytheme','cat'],['citysubtheme','cat'],['cityStage','stage']]){const c=el(id);if(c)c.onchange=e=>{S[k]=id==='citysubtheme'&&!e.target.value?S.cat[0]:e.target.value;S.page=0;render();el(id)?.focus({preventScroll:true});}} el('uncoded')?.addEventListener('click',()=>{S.cat=S.cat==='-'?'':'-';S.page=0;render();el('uncoded')?.focus()});
  root().querySelectorAll('[data-code]').forEach(x=>{x.addEventListener('click',()=>select(x.dataset.code));if(x.tagName.toLowerCase()==='path')x.addEventListener('keydown',e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();select(x.dataset.code)}})});
  root().querySelectorAll('[data-kind]').forEach(x=>x.onclick=()=>{S.kind=+x.dataset.kind;S.cat='';S.stage='';S.page=0;render();root().querySelector('[data-kind="'+S.kind+'"]')?.focus({preventScroll:true})});
  root().querySelectorAll('[data-delta]').forEach(x=>x.onclick=()=>{S.page+=+x.dataset.delta;render();el('municipalRecords').scrollIntoView({block:'start'})});
  el('cityQueryForm').onsubmit=e=>{e.preventDefault();S.q=el('cityQuery').value.trim();S.page=0;render();el('cityQuery')?.focus({preventScroll:true})};
  const cc=el('cityClear');if(cc)cc.onclick=()=>{S.q='';S.page=0;render()};
 }
 window.municipalShow=async function(n){
if(!Object.keys(index).length){
   try{index=await window.plFetch('cities/index.json');}
   catch(e){root().innerHTML='<article class="card">地级索引暂未加载成功。<button id="cityTry" class="action">重试</button></article>';el('cityTry').onclick=()=>window.municipalShow(n);return;}
  }
  if(n&&n!==S.region)await choose(n);
  else if(!db.has(byName[S.region]))await choose(S.region);
  else render();
 };
 bootPolicyLens();
})();
