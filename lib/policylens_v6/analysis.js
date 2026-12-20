'use strict';
const fmtPct=(x,n)=>n?(100*x/n).toFixed(1)+'%':'—';
const pp=x=>x===null?'—':(x>0?'+':'')+x.toFixed(1)+' 个百分点';
const yyLocal='https://www.yiyang.gov.cn/yiyang/2/134/38756/38759/content_1724831.html';
const yyEnergy='https://www.yiyang.gov.cn/yiyang/2/98/41460/41481/41505/content_1999632.html';
const hnPeak='https://www.hunan.gov.cn/xxgk/wjk/szfwj/202211/t20221107_29118520.html';
const hnEnergy='https://fgw.hunan.gov.cn/fgw/xxgk_70899/zcfg/gfxwj/202210/t20221013_29053202.html';
const jsWaste='https://www.jiangsu.gov.cn/art/2022/1/18/art_84418_10320649.html';
const xzWaste='https://www.js.gov.cn/art/2023/10/13/art_88959_11042873.html';
const xzPractice='https://www.jsrd.gov.cn/sxcz/202604/t20260410_1322251.shtml';
const qhdApprove='https://www.hbrd.gov.cn/system/2026/06/12/102193304.shtml';
const qhdLaw='https://law.nlaw.org/regulations/%E6%B2%B3%E5%8C%97/ff80818191504445019169eb1eb438bf/';
const airExec='https://www.fushun.gov.cn/ywdt/001001/20260701/c18c9733-dc42-423e-a806-9e8e17c1fc03.html';
const SNode=(title,text,url,tag='',edge='',more=[])=>({title,text,url,tag,edge,more});
const pathNames={air:'大气治理',finance:'气候投融资',carbon:'碳达峰与能源转型',waste:'无废城市与资源循环',adapt:'气候适应与城市韧性'};
const primaryMap={air:'B01',finance:'A01',carbon:'C01 / C03',waste:'C06',adapt:'C07'};
function sourceOr(r,url){return r?.url||url;}
const njAir='https://www.nanjing.gov.cn/zdgk/202408/t20240830_4754281.html';
const chainBranches=window.PL.chainBranches;
function renderChain(){
 const pool=chainBranches[st.chain]||chainBranches.air;
 if(!pool[st.branch])st.branch=Object.keys(pool)[0];
 const network=window.networkPanel(pool);
 const seq=pool[st.branch], headings=['国家提出要求','省级细化／回应','地级出台措施','执行证据'];
 const stats=seq.map((n,i)=>{
   const cls=n.relation==='unverified'?' pending':n.relation==='explicit_or_approval'?' direct':' related';
   return '<div class="chain-node'+cls+'"><span class="connector">'+(i?E(n.edge):'政策起点')+'</span><div class="step"><span class="label">'+headings[i]+'</span><h3>'+E(n.title)+'</h3><p>'+E(n.text)+'</p><small>'+E(n.tag)+'</small>'+(n.match?'<p class="sub">已关联政策库：'+L(n.match.url,n.match.title)+'</p>':'')+(n.gap?'<p class="method">文件日期间隔 '+n.gap.days+' 天（'+(n.gap.basis==='signed'?'签发':'公布')+'）</p>':'')+'<div class="sources">'+L(n.url,i===3?'查看执行来源':'查看文件出处')+(n.more.length?' · '+n.more.map(([u,t])=>L(u,t)).join(' · '):'')+'</div></div></div>';
 }).join('');
 get('chain').innerHTML=window.PL_GUIDE('如何阅读政策响应链？','沿节点从国家政策向下查看地方承接和执行证据。',['先选择政策主线，再选择省级分支。','查看每个节点的文件标题、摘要和来源链接。','留意节点之间的关系标签：明示承接、同类执行或待核实。','打开原文核对具体条款，不要仅凭主题相似判断政策传导。'],'响应链是已有证据支持的示例路径，不是全部政策目录；执行节点只能说明有相关行动披露，不能单独证明政策造成了环境改善。')+'<article class="card"><div class="cardtop"><h2>国家要求如何变成地方行动？</h2><span class="label">'+E(primaryMap[st.chain])+' · 主题索引</span></div><p class="sub">这里展示已整理的响应路径，不是政策总目录。地方可以独立出台政策；未找到上位承接或可对应的执行材料时，不强行串联。</p>'+
 '<div class="toolbar"><label>政策主线 <select id="chainType">'+Object.entries(pathNames).map(([k,v])=>option(k,v,st.chain)).join('')+'</select></label><label>省级分支 <select id="branch">'+Object.keys(pool).map(n=>option(n,n,st.branch)).join('')+'</select></label></div>'+
 '<div class="chain-flow">'+stats+'</div><p class="method">实线标明文件承接或正式审批；虚线表示同主题、同类执行或尚待核实。执行证明“推进到哪一步”，不用于归因。没有对应证据的节点保留空白说明。</p></article>'+network.html+chainOverview(pool)+unlinkedPanel(st.chain);
 network.bind();
}

function chainOverview(pool){
 const items=Object.entries(pool), seq=items.flatMap(([province,nodes])=>nodes.map(n=>({...n,province})));
 const label=n=>n.relation==='explicit_or_approval'?'明确承接／审批':n.relation==='related_noncausal'?'主题相关／同类执行':n.relation==='start'?'起点':'待核／不适用';
 const counts=['explicit_or_approval','related_noncausal','unverified'].map(k=>[k,seq.filter(n=>n.relation===k).length]);
 const gapRows=seq.filter(n=>n.gap);
 const matrix=items.map(([p,n])=>'<tr><td><button class="rankbtn" data-branch="'+E(p)+'">'+E(p)+'</button></td>'+n.map(x=>'<td><span class="chain-status '+(x.relation==='explicit_or_approval'?'direct':x.relation==='unverified'?'pending':'related')+'">'+E(label(x))+'</span><small>'+E(x.edge||x.tag)+'</small></td>').join('')+'</tr>').join('');
 return '<article class="card spaced"><h2>同一政策主线：不同地方的响应路径</h2><p class="sub">点击地区切换上方路径。这里仅比较已经整理的分支，不补造缺失关系。</p><div class="legend">'+counts.map(([k,n])=>'<span>'+E(label({relation:k}))+'：'+n+' 条</span>').join('')+'</div><div class="tablewrap"><table><thead><tr><th>省域分支</th><th>国家</th><th>省级</th><th>地级</th><th>执行</th></tr></thead><tbody>'+matrix+'</tbody></table></div><p class="method">实线为已有材料记录的承接或审批；相关与待核不能算作已证实的传导。</p></article>'+
 '<article class="card spaced"><h2>有证据的政策文件日期间隔</h2><p class="sub">仅计算明确承接／审批关系、上下游政策库唯一匹配且两端均有同口径完整日期的连线。</p><strong class="count">'+gapRows.length+' / '+counts[0][1]+' 条明确关系可计算</strong>'+
 (gapRows.length?'<div class="tablewrap"><table><thead><tr><th>地区</th><th>上游文件</th><th>下游文件</th><th>日期口径</th><th>间隔</th></tr></thead><tbody>'+gapRows.map(n=>'<tr><td>'+E(n.province)+'</td><td>'+(L(n.gap.fromUrl,n.gap.fromTitle)||E(n.gap.fromTitle))+'<small>'+E(n.gap.start)+'</small></td><td>'+(L(n.gap.toUrl,n.gap.toTitle)||E(n.gap.toTitle))+'<small>'+E(n.gap.end)+'</small></td><td>'+(n.gap.basis==='signed'?'签发':'公布')+'</td><td><b>'+n.gap.days+' 天</b></td></tr>').join('')+'</tbody></table></div>':'<p class="quiet">该主线暂没有满足日期与关联条件的记录，不估算。</p>')+
 '<p class="method">间隔是两个文件日期之差，不是执行所需时间，也不是响应效率排名。优先双方签发日期，其次双方公布日期，不混用；缺失、歧义或逆序记录不计算。</p></article>';
 }
const unlinkedCases={
 air:['佛山市施工工地非道路移动机械环保监督管理方案','佛环〔2026〕18号','佛山 · 地级','http://sthj.foshan.gov.cn/zcfg/fssgfxwj/bmgfxwj/content/post_7317188.html'],
 finance:['南昌市应对气候变化试点示范创建以奖代补办法（试行）','洪环规文〔2024〕1号','南昌 · 地级','https://sthjj.nc.gov.cn/ncgbj/gkjdcl/202402/d3ad052a14d942a38d95c118ce184f71.shtml','查看官方解读'],
 carbon:['常州市碳达峰实施方案','常政发〔2024〕53号','常州 · 地级','https://www.changzhou.gov.cn/gi_news/512172403454543'],
 waste:['马鞍山市建筑垃圾管理办法','市人民政府令第53号','马鞍山 · 地级','https://www.moj.gov.cn/pub/sfbgw/flfggz/flfggzdfzwgz/202311/t20231113_489464.html'],
 adapt:['马鞍山市海绵城市建设管理条例','市人大常委会公告〔17届〕第12号','马鞍山 · 地级','https://policy.mofcom.gov.cn/claw/clawContent.shtml?id=99396']
};
function unlinkedPanel(k){
 const [title,no,loc,url,label]=unlinkedCases[k]||unlinkedCases.air;
 return '<article class="card spaced"><div class="cardtop"><h2>没有串成主线的政策</h2><span class="label">保留单条记录</span></div><p class="sub">这些文件仍可用于检索和地区比较。未纳入上面的示例链，不等于没有上位依据，也不等于没有落实。</p><div class="row">'+E(title)+'<small>'+E([loc,no].filter(Boolean).join(' · '))+'</small>'+L(url,label||'查看文件出处')+'</div></article>';
}
const policyTag=(r,k)=>k.length===1?r.cat?.startsWith(k):r.cat===k;
function profiles(a,b,keys){
 return keys.map(k=>{const x=a.filter(r=>policyTag(r,k)).length,y=b.filter(r=>policyTag(r,k)).length;
 return {k,x,y,pa:a.length?100*x/a.length:null,pb:b.length?100*y/b.length:null,d:a.length&&b.length?100*(x/a.length-y/b.length):null};
 }).sort((r,s)=>Math.abs(s.d??0)-Math.abs(r.d??0)||s.x+s.y-r.x-r.y||r.k.localeCompare(s.k));
}
const fmtPolicy=r=>'<div class="row">'+(L(r.url,r.title)||E(r.title))+'<small>'+E([r.no,r.signed||r.pub].filter(Boolean).join(' · '))+'</small></div>';
function compareDetails(a,b){
 const r=st.left,s=st.right;
 if(!B[r]||!B[s]||r===s||st.theme&&!['B','B01'].includes(st.theme)||st.year&&![r,s].every(n=>pro.some(p=>p.no===B[n].no&&p.year===st.year)))return '';
 const cards=[r,s].map(n=>{const p=pro.find(z=>z.no===B[n].no);
  return '<div class="contrast-card"><span class="rank-tag">'+E(n)+'</span><h3>'+E(B[n].focus)+'</h3><p>'+E(B[n].detail)+'</p>'+L(p?.url,'核对方案原文')+'</div>';
 }).join('');
 return '<article class="card spaced"><div class="cardtop"><h2>同一国家要求，不同地方做法</h2><span class="label">对读两省行动方案</span></div><div class="split spaced">'+cards+'</div><p class="sub spaced">两份省级文件均承接国发〔2023〕24号。这里比较条款侧重点，不用文件数断言哪地治理更强。'+L(airN?.url,'国家行动计划')+'</p></article>';
}
const compareState={mode:'province',cityProvA:'辽宁省',cityProvB:'江苏省',cityA:'210400',cityB:'320100',partial:false};
const provCode=Object.fromEntries(geo.filter(g=>g[0]).map(g=>[g[0],String(g[1]).slice(0,2)]));
const cityHistory=new Set(window.PL.historical);
const shardCache=new Map();
let compareGeneration=0;
async function compareJSON(path){
 if(!shardCache.has(path))shardCache.set(path,window.plFetch(path).catch(e=>{shardCache.delete(path);throw e}));
 return shardCache.get(path);
}
const cityOptions=d=>Object.entries(d?.cities||{}).filter(([k])=>!cityHistory.has(k)).sort((a,b)=>a[0].localeCompare(b[0]));
const normalizeCity=(d,region,city='',partial=false)=>(d?.rows||[]).filter(r=>(r[1]===0||partial&&r[1]===1)&&!cityHistory.has(r[0])&&(!city||r[0]===city)).map(r=>({
 city:r[0],level:'地级',region,cityName:d.cities[r[0]]?.[0]||r[0],title:r[2],no:r[3],cat:r[4],signed:r[5],pub:r[6],scope:r[8],url:r[9]?.find(u=>/^https?:\/\//i.test(u)),partial:r[1]===1,issuer:r[13],year:(r[5]||r[6]||'').match(/^\d{4}/)?.[0]||'未标日期'
}));
function dedupCompare(list){
 const seen=new Set();
 return list.filter(r=>{
  const norm=s=>String(s||'').normalize('NFKC').replace(/[\s\[\]〔〕【】]/g,'');
  const k=[r.level,r.city||r.region,norm(r.no)||norm(r.title),r.signed||r.pub||''].join('|');
  if(seen.has(k))return false;seen.add(k);return true;
 });
}
const toolRules=[
 ['财政奖补与税费','财政引导',/奖补|贴息|补贴|财政支持|税收优惠|以奖代补|生态补偿/],
 ['贷款、债券与风险分担','金融工具',/绿色信贷|气候贷款|气候贷|碳汇贷|绿色贷款|绿色债券|转型债券|风险补偿|担保|转型金融|抵质押/],
 ['项目入库与准入','项目管理',/项目入库|项目库|准入清单|准入条件/],
 ['排放与能效标准','强制约束',/超低排放|排放标准|能效标准|能耗限额|排放限值/],
 ['禁限行与源头管控','强制约束',/禁燃区|禁限行|限制通行|禁止通行|低排放区|禁烧|限制使用|高排放.*限行/],
 ['碳交易与碳普惠','市场机制',/碳排放权|碳交易|碳普惠|碳票|碳配额/],
 ['核算、监测与披露','信息工具',/碳足迹|碳核算|碳账户|碳排放核算|温室气体清单|信息披露|监测评估/],
 ['技术改造与设备更新','工程措施',/技术改造|提标改造|设备更新|节能改造|清洁取暖|燃煤锅炉整治/],
 ['分类回收与资源化','工程措施',/垃圾分类|垃圾资源化|废旧.*回收|固体废物.*综合利用|循环利用/],
 ['排涝、海绵城市与风险预警','适应措施',/海绵城市|防洪排涝|内涝治理|气候风险|气候适应|暴雨强度/]
];
const cityClauseCases={
 '210400':{name:'抚顺市',year:'2025',no:fushun.no,url:fushun.url,focus:'锅炉退出与清洁供暖',detail:'未完成省下达的 PM₂.₅ 考核指标时，对全市域与城市建成区设不同的燃煤锅炉淘汰门槛；对城区和指定县城推动清洁取暖改造。',items:['燃煤锅炉分区整治','散煤替代与清洁取暖']},
 '320100':{name:'南京市',year:'2024',no:'宁政发〔2024〕80号',url:njAir,focus:'港口岸电与清洁运输',detail:'明确港口铁矿石、焦炭等清洁运输比例力争达 80%，并设靠港船舶岸电使用量目标。',items:['港口清洁运输比例','靠港船舶岸电用量目标']}
};
function comparePolicy(r){
 return '<div class="row">'+(L(r.url,r.title)||E(r.title))+'<small>'+E([r.level,r.cityName,r.no,r.signed||r.pub,r.partial?'局部适用':''].filter(Boolean).join(' · '))+'</small></div>';
}
function makeCompareTools(a,b,na,nb){
 const field=(x,label)=>'<div><b>'+E(label)+'</b>'+(x.slice(0,3).map(comparePolicy).join('')||'<p class="sub">当前材料未识别到相关标题。</p>')+'</div>';
 const matches=toolRules.map(([tool,type,rx])=>({tool,type,x:a.filter(r=>rx.test(r.title)),y:b.filter(r=>rx.test(r.title))})).filter(o=>o.x.length+o.y.length);
 const meter=(count,n,side)=>'<span class="tool-meter '+side+'"><i style="width:'+(n?100*count/n:0)+'%"></i></span>';
 const canContrast=a.length>=5&&b.length>=5;
 if(canContrast) matches.sort((r,s)=>Math.abs(s.x.length/a.length-s.y.length/b.length)-Math.abs(r.x.length/a.length-r.y.length/b.length));
 return '<article class="card spaced"><h2>两地用了哪些政策工具？</h2><p class="sub">按标题可辨识的工具做初筛。一份文件可以涉及多个工具，比例不可相加；标题没有写明的条款会漏识别。'+(!canContrast?' 当前至少一地少于 5 份，不排序或判断侧重。':' 点击每行核对文件与发文层级。')+'</p>'+
 matches.map(({tool,type,x,y})=>'<details class="diff-row"><summary><span>'+E(tool)+'<small>'+E(type)+'</small></span><span>'+E(na)+' '+x.length+' / '+a.length+'<small>'+E(fmtPct(x.length,a.length))+'</small>'+meter(x.length,a.length,'a')+'</span><span>'+E(nb)+' '+y.length+' / '+b.length+'<small>'+E(fmtPct(y.length,b.length))+'</small>'+meter(y.length,b.length,'b')+'</span></summary><div class="split diff-details">'+field(x,na)+field(y,nb)+'</div></details>').join('')+
 (!matches.length?'<p class="quiet">当前筛选没有明显的工具标题，请查原文或扩大范围。</p>':'')+'</article>';
}
function cityClauseCompare(ca,cb){
 if(st.theme&&!['B','B01'].includes(st.theme))return '';
 const xs=[cityClauseCases[ca],cityClauseCases[cb]].filter(x=>x&&(!st.year||x.year===st.year));
 if(!xs.length)return '';
 return '<article class="card spaced"><div class="cardtop"><h2>同一治气目标，具体工具怎么选？</h2><span class="label">人工核读条款</span></div><div class="split spaced">'+xs.map(x=>'<div class="contrast-card"><span class="rank-tag">'+E(x.name)+'</span><h3>'+E(x.focus)+'</h3><p>'+E(x.detail)+'</p>'+L(x.url,x.no+' · 查看原文')+'</div>').join('')+'</div><p class="method">'+(xs.length===2?'两市均明确承接同一国家行动计划。这里对比两份方案中各有特色的工具，不表示另一地没有同类工具，也不推断治理效果。':'当前筛选仅有一侧的人工核读案例，不能从一侧条款判断两地差异。')+'</p></article>';
}
function compareScopeControls(dA,dB){
 const S=compareState,c=S.mode==='city';
 const cityInput=(id,label,d,sel)=>'<label>'+label+' <select id="'+id+'" '+(!d?'disabled':'')+'>'+ (cityOptions(d).map(([k,[name]])=>option(k,name,sel)).join('')||option('','请选择有地级资料的省份',''))+'</select></label>';
 const level='<label>比较层级 <select id="cmpMode">'+option('province','省域对比（省级＋辖区地级）',S.mode)+option('city','地级对比（市／州／盟／地区）',S.mode)+'</select></label>';
 const choices=c?'<label>左侧所属省份 <select id="cmpProvA">'+regOpt(S.cityProvA)+'</select></label>'+cityInput('cmpCityA','左侧地级地区',dA,S.cityA)+'<label>右侧所属省份 <select id="cmpProvB">'+regOpt(S.cityProvB)+'</select></label>'+cityInput('cmpCityB','右侧地级地区',dB,S.cityB):'<label>左侧省域 <select id="left">'+regOpt(st.left)+'</select></label><label>右侧省域 <select id="right">'+regOpt(st.right)+'</select></label>';
 const yearsAll=[...new Set([...years,...[dA,dB].flatMap(d=>(d?.rows||[]).map(r=>(r[5]||r[6]||'').match(/^\d{4}/)?.[0]||'未标日期'))])].sort();
 return '<div class="toolbar">'+level+choices+'</div><div class="toolbar">'+themeSelectors(st.theme)+'<label>年份 <select id="yr">'+option('','全部年份',st.year)+yearsAll.map(y=>option(y,y,st.year)).join('')+'</select></label><label class="cmp-check"><input type="checkbox" id="cmpPartial" '+(S.partial?'checked':'')+'> 纳入局部适用政策</label></div>';
}
function bindCompare(){
 for(const [k,id] of Object.entries({mode:'cmpMode',cityProvA:'cmpProvA',cityProvB:'cmpProvB',cityA:'cmpCityA',cityB:'cmpCityB',partial:'cmpPartial'})){
  const e=get(id);if(!e)continue;
  e.onchange=()=>{compareState[k]=k==='partial'?e.checked:e.value;if(k==='cityProvA')compareState.cityA='';if(k==='cityProvB')compareState.cityB='';render();get(id)?.focus({preventScroll:true});};
 }
}
async function renderCompare(){
 const serial=++compareGeneration,S=compareState,city=S.mode==='city';
 const ra=city?S.cityProvA:st.left,rb=city?S.cityProvB:st.right;
 const root=get('compare');
 root.innerHTML=compareScopeControls()+'<div class="card" role="status">正在载入两地政策…</div>';bindCompare();
 let idx,dA,dB;
 try{
  idx=await compareJSON('cities/index.json');
  [dA,dB]=await Promise.all([ra,rb].map(n=>idx[provCode[n]]?compareJSON('cities/'+provCode[n]+'.json'):null));
 }catch{
  if(serial===compareGeneration&&st.tab==='compare'){
   root.innerHTML=compareScopeControls()+'<div class="card">地级资料暂未加载成功，不表示该地没有政策。<button class="action" id="cmpRetry">重试</button></div>';bindCompare();wire();get('cmpRetry').onclick=render;
  }return;
 }
 if(serial!==compareGeneration||st.tab!=='compare')return;
 if(city){
  if(!cityOptions(dA).some(([c])=>c===S.cityA))S.cityA=cityOptions(dA)[0]?.[0]||'';
  if(!cityOptions(dB).some(([c])=>c===S.cityB))S.cityB=cityOptions(dB)[0]?.[0]||'';
 }
 const na=city?(dA?.cities?.[S.cityA]?.[0]||ra):ra,nb=city?(dB?.cities?.[S.cityB]?.[0]||rb):rb;
 const A=dedupCompare([...(city?[]:pro.filter(r=>r.region===ra)),...normalizeCity(dA,ra,city?S.cityA:'',S.partial)]);
 const D=dedupCompare([...(city?[]:pro.filter(r=>r.region===rb)),...normalizeCity(dB,rb,city?S.cityB:'',S.partial)]);
 const ap=subset(A,false),bp=subset(D,false),a=subset(A),b=subset(D);
 const same=city?Boolean(S.cityA&&S.cityA===S.cityB):ra===rb,absent=city&&(!S.cityA||!S.cityB);
 const keys=Object.keys(cats).filter(k=>!st.theme||k.startsWith(st.theme));
 const baseA=st.theme.length===3?ap:a,baseB=st.theme.length===3?bp:b;
 const entries=profiles(baseA,baseB,keys).filter(x=>x.x+x.y);
 const enough=a.length>=5&&b.length>=5;
 const sideCard=(n,list,d,region)=>{
  const p=list.filter(r=>r.level==='省级').length, local=list.length-p;
  const present=new Set(list.filter(r=>r.city).map(r=>r.city)).size;
  const cohorts=cityOptions(d).length;
  return '<div class="contrast-card"><span class="rank-tag">'+E(n)+'</span><h3>'+list.length+' 份政策</h3><p>'+ (city?'只计本地发文，不把上级文件复制给城市。':'省级 '+p+' 份 · 地级 '+local+' 份'+(cohorts?'；本次筛选在 '+present+' / '+cohorts+' 个地级单位有记录。':(!d?'；当前未接入所属地级记录。':'')))+'</p>'+(!city&&d&&local===0?'<small>零条只表示当前筛选未匹配到。</small>':'')+'</div>';
 };
 const common=entries.filter(x=>x.x&&x.y).sort((x,y)=>Math.min(y.pa,y.pb)-Math.min(x.pa,x.pb))[0];
 const fav=(side)=>entries.find(x=>side===0?x.d>0&&x.x>=2:x.d<0&&x.y>=2);
 const pos=fav(0),neg=fav(1);
 const insight=enough?'<p class="method"><b>当前库中的侧重：</b>'+E([pos?na+'的「'+cats[pos.k]+'」占比更高（高 '+Math.abs(pos.d).toFixed(1)+' 个百分点）':'',neg?nb+'的「'+cats[neg.k]+'」占比更高（高 '+Math.abs(neg.d).toFixed(1)+' 个百分点）':'',common?'双方均较常见的是「'+cats[common.k]+'」':''].filter(Boolean).join('；')||'未发现达到展示门槛的侧重差。')+'</p>':'<p class="method">至少一地当前少于 5 份，不自动判断侧重。</p>';
 const profile='<article class="card spaced"><h2>哪些二级主题更集中？</h2><p class="sub">'+(st.theme.length===3?'锁定二级主题时，以各地区同年全部入选政策为分母。':'用相同年份和主题下各地的政策数作各自分母。')+' 左右两侧各自以主类计一次；未分类保留在总数，不猜分类。</p>'+
 entries.map(x=>'<details class="diff-row"><summary><span>'+E(x.k+' '+cats[x.k])+'</span><span>'+E(fmtPct(x.x,baseA.length))+' / '+E(fmtPct(x.y,baseB.length))+'</span><span>'+E(na)+'减'+E(nb)+'<small>'+E(pp(x.d))+'</small></span></summary><div class="split diff-details">'+[a,b].map(z=>'<div>'+z.filter(r=>policyTag(r,x.k)).slice(0,3).map(comparePolicy).join('')+'</div>').join('')+'</div></details>').join('')+
 (!entries.length?'<p class="quiet">没有匹配的已分类政策。</p>':'')+'</article>';
 root.innerHTML=window.PL_GUIDE('如何进行地区比较？','先确定比较层级，再选择地区、年份和政策主题。',['省域比较合并该省省级发文与辖区地级发文，并分别列示。','地级比较只统计城市自身发文，不把上级政策复制给城市。','比较政策主题占比时，注意分母是当前筛选下的政策总量。','展开每一类结果，查看具体政策文件和来源。'],'政策数量和主题占比反映当前数据库的收录结构，不等同于政策力度、执行质量或环境效果。')+compareScopeControls(dA,dB)+'<article class="card"><div class="cardtop"><h2>同一目标下，各地政策如何侧重？</h2><span class="label">'+(city?'地级发文对比':'省域：省级发文＋辖区地级发文')+'</span></div><div class="split spaced">'+sideCard(na,a,dA,ra)+sideCard(nb,b,dB,rb)+'</div><p class="sub spaced">依据已接入的阶段性政策库。执行证据和待复验项不计；未见不等于没有。文件占比不是执行强度或政策效果。</p>'+(same||absent?'<p class="quiet">'+(absent?'请选择两地都有地级资料的地区。':'请选择两个不同地区。')+'</p>':insight)+'</article>'+
 (same||absent?'':(city?cityClauseCompare(S.cityA,S.cityB):compareDetails())+makeCompareTools(a,b,na,nb)+profile);
 bindCompare();wire();
}
