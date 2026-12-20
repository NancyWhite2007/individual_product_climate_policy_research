'use strict';
const {data,geo}=window.PL;
const rows=data.map(([id,level,region,title,issuer,no,cat,name,sub,signed,pub,eff,scope,url,pdf,evidence])=>({id,level,region,title,issuer,no,cat,name,sub:(sub.match(/[ABC]\d\d/g)||[]),signed,pub,eff,scope,url,pdf,evidence,year:(signed||pub).match(/^\d{4}/)?.[0]||'未标日期'}));
const nat=rows.filter(r=>r.level==='国家级'), pro=rows.filter(r=>r.level==='省级');
const short=n=>n.replace(/维吾尔自治区|壮族自治区|回族自治区|特别行政区|自治区|省$|市$/g,'');
const colors={A:'#00756d',B:'#2565ac',C:'#9d5d1c'};
const groups={A:'气候投融资与相关金融政策',B:'直接大气污染防治政策',C:'独立的低碳与城市治理政策'};
const cats={
 A01:'制度框架与试点安排',A02:'项目分类、准入与项目库',A03:'财政支持与资金管理',A04:'融资工具与风险分担',A05:'融资核验、信息披露与绩效',
 B01:'综合治气与区域协同',B02:'工业源与污染物专项治理',B03:'燃煤和供热污染治理',B04:'移动源治理',B05:'扬尘与其他面源治理',
 C01:'低碳城市、碳达峰与零碳示范',C02:'碳市场、碳价与碳核算制度',C03:'能源结构、能效与供热转型',C04:'产业结构调整与绿色制造',C05:'城市交通与运输结构转型',C06:'建筑、市政与资源利用',C07:'气候适应与城市韧性',C08:'碳汇与自然生态增汇'
};
const compactGroups={A:'气候投融资',B:'大气污染防治',C:'低碳与城市治理'};
const regions=geo.filter(g=>g[0]).map(g=>g[0]);
const E=v=>String(v??'').replace(/[&<>"']/g,s=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[s]));
const L=(url,label='查阅原文')=>/^https?:\/\//i.test(url||'')?'<a href="'+E(url)+'" target="_blank" rel="noopener noreferrer">'+E(label)+'</a>':'';
const get=n=>document.getElementById(n);
window.PL_GUIDE=(title,lead,steps,reading='')=>'<details class="guide"><summary><span><b>'+E(title)+'</b><small>'+E(lead)+'</small></span><span class="guide-toggle">展开说明</span></summary><div class="guide-body"><ol>'+steps.map(x=>'<li>'+E(x)+'</li>').join('')+'</ol>'+(reading?'<p class="guide-reading"><b>如何解读：</b>'+E(reading)+'</p>':'')+'</div></details>';
function analysisPanel(all){
 const selected=rows.filter(r=>!st.theme||r.cat.startsWith(st.theme));
 const yearsMap=new Map();
 selected.forEach(r=>{if(r.year&&r.year!=='未标日期')yearsMap.set(r.year,(yearsMap.get(r.year)||0)+1);});
 const series=[...yearsMap.entries()].sort((a,b)=>a[0].localeCompare(b[0])).slice(-10);
 const max=Math.max(1,...series.map(x=>x[1]));
 const trend=series.map(([year,n])=>'<div class="trend-col" title="'+E(year+'：'+n+'份')+'"><b>'+n+'</b><i style="height:'+Math.max(4,100*n/max)+'%"></i><small>'+E(year)+'</small></div>').join('');
 const mix=Object.keys(groups).map(k=>({k,n:all.filter(r=>r.cat.startsWith(k)).length})).map(x=>'<div class="analysis-bar"><span>'+E(compactGroups[x.k])+'</span><span class="analysis-track"><i style="width:'+(all.length?100*x.n/all.length:0)+'%;background:'+colors[x.k]+'"></i></span><b>'+x.n+'</b></div>').join('');
 return '<section class="analysis-grid spaced"><article class="card"><div class="cardtop"><h2>政策发布的时间变化</h2><span class="label">国家级＋省级</span></div><p class="sub">按签发日期优先、公布日期补充归年；仅统计当前已接入的国家级与省级记录。</p><div class="trend-chart">'+(trend||'<p class="quiet">暂无可识别年份。</p>')+'</div><p class="chart-explain">柱形越高，表示该年当前主题筛选下收录的政策记录越多。它反映数据库中的政策发布分布，不代表全国真实发文总量或政策力度。</p></article><article class="card"><div class="cardtop"><h2>'+E(short(st.region))+'的政策主题构成</h2><span class="label">省级发文</span></div><p class="sub">当前地区、年份筛选下，按政策主分类统计。</p><div class="analysis-bars">'+mix+'</div><p class="chart-explain">各类数量按主分类统计，每份文件只计入一个主类；辅助标签不重复计数。它展示收录结构，不代表政策执行强度。</p></article></section>';
}
const csvField=value=>{
 const raw=String(value??'');
 const safe=/^\s*[=+\-@]/.test(raw)?"'"+raw:raw;
 return '"'+safe.replace(/"/g,'""')+'"';
};
function exportCatalogCsv(){
 const base=st.lib==='国家级'?nat:st.lib==='省级'?pro:[];
 let selected=subset(base);
 if(st.q){const q=st.q.toLowerCase();selected=selected.filter(r=>[r.title,r.no,r.issuer,r.region,r.cat].join(' ').toLowerCase().includes(q));}
 const columns=[['policy_id','id'],['level','level'],['region','region'],['title','title'],['issuer','issuer'],['document_no','no'],['theme_l2','cat'],['tags_l2','sub'],['signed_date','signed'],['published_date','pub'],['effective_date','eff'],['scope','scope'],['source_url','url'],['attachment_url','pdf']];
 const lines=[columns.map(([label])=>csvField(label)).join(',')];
 for(const row of selected)lines.push(columns.map(([,key])=>csvField(row[key])).join(','));
 const blob=new Blob(['\uFEFF'+lines.join('\r\n')],{type:'text/csv;charset=utf-8;'});
 const url=URL.createObjectURL(blob),link=document.createElement('a');
 link.href=url;link.download='policylens_'+st.lib+'_'+(st.year||'全部年份')+'.csv';
 document.body.append(link);link.click();link.remove();URL.revokeObjectURL(url);
}
const option=(key,label,selected)=>'<option value="'+E(key)+'"'+(key===selected?' selected':'')+'>'+E(label)+'</option>';
const regOpt=current=>regions.map(n=>option(n,n,current)).join('');
const count=(a,key)=>a.filter(r=>r.cat?.startsWith(key)).length;
const metrics=['量','占比','二级主题广度','条款强度'];
const st={tab:'map',theme:'',year:'',metric:0,region:'浙江省',left:'辽宁省',right:'江苏省',chain:'air',branch:'辽宁省',lib:'国家级',q:'',page:0};
function themeSelectors(v,prefix=''){
 const group=v&&v!=='-'?v[0]:'';
 return '<label>一级主题 <select id="'+prefix+'theme">'+option('','全部主题',group)+Object.entries(groups).map(([k,n])=>option(k,k+' '+n,group)).join('')+'</select></label>'+
 '<label>二级分类 <select id="'+prefix+'subtheme" '+(!group?'disabled':'')+'>'+option('','全部二级分类',v.length===3?v:'')+Object.entries(cats).filter(([k])=>k.startsWith(group)&&group).map(([k,n])=>option(k,k+' '+n,v)).join('')+'</select></label>';
}
const years=[...new Set(rows.map(x=>x.year))].sort();
const yr=()=>option('','全部年份',st.year)+years.map(y=>option(y,y,st.year)).join('');
const subset=(arr,filterTheme=true)=>arr.filter(r=>(!st.year||r.year===st.year)&&(!filterTheme||!st.theme||r.cat.startsWith(st.theme)));
const controls=(args='')=>'<div class="toolbar">'+themeSelectors(st.theme)+'<label>年份 <select id="yr">'+yr()+'</select></label>'+args+'</div>';
const bands=(a)=>'<div class="bars">'+Object.keys(groups).map(k=>'<div class="bar"><span>'+compactGroups[k]+'</span><span class="track"><i style="width:'+(a.length?100*count(a,k)/a.length:0)+'%;background:'+colors[k]+'"></i></span><strong class="num">'+count(a,k)+'</strong></div>').join('')+'</div>';
const airN=nat.find(r=>r.no==='国发〔2023〕24号'), climateN=nat.find(r=>r.no==='环办气候〔2021〕27号');
const fushun={title:'抚顺市空气质量持续改善行动实施方案',no:'抚政办规〔2025〕3号',signed:'2025-07-07',url:'https://www.fushun.gov.cn/zwgk/002011/002011010/002011010002/002011010002002/20250710/c9590039-4d86-4d70-bfa2-2e1eb633a076.html'};
const B={
 '辽宁省':{no:'辽政发〔2024〕11号',focus:'钢铁超低排放、废钢利用、煤焦产能约束',detail:'废钢占炼钢原料比重达到15%以上；炼焦产能与长流程炼钢产能比控制在0.4左右。',ref:'正文二（三）等；明确援引国发〔2023〕24号。',audit:[1,1,1,1]},
 '江苏省':{no:'苏政发〔2024〕53号',focus:'按设区市约束 PM₂.₅，推动沿江产业和运输结构优化',detail:'各设区市2025年PM₂.₅浓度较2020年下降10%，全省重污染天数比率不高于0.2%。',ref:'正文一及后续任务；公开本有删减；明确援引国发〔2023〕24号。',audit:[1,1,1,1]},
 '广东省':{no:'粤府〔2024〕85号',focus:'分珠三角与粤东西北设目标，强化重点行业与移动源治理',detail:'按分区组织治理，统筹工业源整治与移动源减排。全省目标和城市指标分开列。',ref:'正文一（三）及治理任务；明确援引国发〔2023〕24号。',audit:[1,1,1,1]},
 '河南省':{no:'豫政〔2024〕12号',focus:'工业炉窑、燃煤锅炉和散煤、柴油车与非道路机械协同治理',detail:'清洁取暖与散煤治理并行，另列工业、移动和扬尘等污染源任务。',ref:'省政府公报第8期，分目标与任务；明确援引国发〔2023〕24号。',audit:[1,1,1,1]},
};
const F={
 '甘肃省':{title:'甘肃省气候投融资项目入库指南（试行）',url:'https://www.lzxq.gov.cn/doc/003/018/452/00301845267_55305695.pdf#page=1',published:'2024-01-02（转载）',focus:'省级入库规则：按减缓、适应分类；市级部门先审核，再报省级生态环境部门。',ref:'指南引言明确援引国家试点工作通知和项目入库参考标准。'},
 '天津市':{no:'津环气候〔2025〕64号',focus:'项目主体在津注册、项目在天津实施，由区级生态环境部门初审再报市级。',ref:'与国家项目入库框架同题；此处仅列同主题邻接，不将时间先后当作直接引用。'},
};
const srcCash='https://ydyl.gansu.gov.cn/gsydyl/gjjl/llssl/202512/t20251226_32674.html';
const lzList='https://www.mee.gov.cn/xxgk2018/xxgk/xxgk04/202208/t20220810_991388.html';
const atlasSource='https://datav.aliyun.com/portal/school/atlas/area_selector';
const localAir='https://www.fushun.gov.cn/ywdt/001001/20260701/c18c9733-dc42-423e-a806-9e8e17c1fc03.html';
const facility='https://www.ln.gov.cn/web/ywdt/zymtkln/2025012009163748293/index.shtml';
const auditInfo='条款强度只对本页人工核读的 4 份省级治气方案评分：量化指标、具体治理要求、责任分工、监督考核，各 1 分。没有核读的地区显示灰色；四项满分是条款要素齐全，不代表执行更强，也不是政策效果。';
function val(n){
 const all=subset(pro,false).filter(r=>r.region===n), a=subset(all);
 if(st.metric===3){
  const target=B[n],r=target&&pro.find(z=>z.no===target.no);
  return {v:r&&a.includes(r)?target.audit.reduce((p,q)=>p+q,0):null,a,all};
 }
 if(!pro.some(r=>r.region===n))return {v:null,a,all};
 return {v:st.metric===0?a.length:st.metric===1?(all.length?100*a.length/all.length:null):new Set(a.flatMap(r=>[r.cat,...r.sub]).filter(Boolean)).size,a,all};
}
const mode=(v)=>v===null?'未覆盖':st.metric===1?v.toFixed(0)+'%':v+(st.metric===3?'/4':'');
const summaries=['当前筛选下去重后的省级政策文件数。','所选主题占各省同年全部已收录文件的比例。','所筛文件记录的不同二级标签数（含主类、副类）；是主题覆盖广度，不是执行强度。',auditInfo];
const light=['#edf5f5','#c4e3df','#88cac1','#3a9b96','#006b65'];
const pal=()=>{const k=st.theme[0];return k==='B'?['#eff5fc','#ccdef3','#91b7db','#4a85c6','#154d8e']:k==='C'?['#faf3e8','#f1dec0','#e5bf85','#c58748','#8b501d']:light;};
function sh(v,max){return v===null?'url(#missing)':pal()[v===0?0:Math.min(4,Math.max(1,Math.ceil(4*v/max)))];}
function svg(){
 const vals=regions.map(n=>val(n).v), max=st.metric===3?4:st.metric===1?100:Math.max(4,...vals.filter(x=>x!==null));
 const offsets={'北京市':[-8,-4],'天津市':[20,13],'上海市':[20,3],'江苏省':[-9,-8],'浙江省':[2,7],'广东省':[-2,-8],'香港特别行政区':[26,16],'澳门特别行政区':[-24,19],'河北省':[-5,8],'海南省':[0,3],'台湾省':[11,4]};
 const body=geo.map(([n,code,d,x,y,south])=>'<path fill-rule="evenodd" class="region '+(n===st.region?'sel':'')+'" data-region="'+E(n)+'" '+(n?'role="button" tabindex="0" aria-label="'+E(n+' '+mode(val(n).v))+'"':'aria-hidden="true"')+' fill="'+(n?sh(val(n).v,max):'#b1c4ca')+'" d="'+d+'"><title>'+E(n+' '+(n?mode(val(n).v):''))+'</title></path>').join('');
 const labels=geo.filter(a=>a[0]).map(([n,c,d,x,y])=>{const [dx,dy]=offsets[n]||[0,0];return '<text class="map-label" text-anchor="middle" x="'+(x+dx)+'" y="'+(y+dy)+'">'+E(short(n))+'</text>'}).join('');
 const south=geo.map(a=>a[5]).join('');
 const s='<svg class="mapSvg" viewBox="0 0 795 577" role="group" aria-label="按省级发文归属着色的中国示意地图"><defs><pattern id="missing" width="6" height="6" patternUnits="userSpaceOnUse"><rect width="6" height="6" fill="#e7edef"/><path d="M-1 1l2-2M0 6l6-6M5 7l2-2" stroke="#bdccd0" stroke-width="1"/></pattern></defs>'+body+labels+'<g transform="translate(681 452)"><rect width="102" height="109" rx="4" fill="#f3f7f8" stroke="#adc1c6"/><svg x="13" y="5" width="75" height="80" viewBox="361 548 249 275" preserveAspectRatio="xMidYMid meet"><path d="'+south+'" fill="#9eb4bb" stroke="#91a9b2" stroke-width=".55"/></svg><text x="51" y="100" text-anchor="middle" fill="#3b575f" font-size="12">南海诸岛示意</text></g></svg>';
 const tag=(c,t)=>'<span><i style="background:'+c+'"></i>'+t+'</span>';
 const suffix=st.metric===1?'%':'';
 const rang=st.metric===3?[1,2,3,4].map(x=>x+'/4'):[1,2,3,4].map(i=>{const a=Math.floor((i-1)*max/4)+1,b=Math.floor(i*max/4);return a===b?b+suffix:a+'–'+b+suffix;});
 return s+'<div class="legend">'+tag('#dce5e8','未覆盖／未核读')+tag(pal()[0],'0'+suffix)+rang.map((x,i)=>tag(pal()[i+1],x)).join('')+'</div>';
}
function list(a,max=6){
 return a.slice(0,max).map(r=>'<div class="row"><span class="label">'+E(r.cat+' '+(cats[r.cat]||r.name))+'</span> '+(L(r.url,r.title)||E(r.title))+'<small>'+E([r.no,r.signed||r.pub||'日期待补'].filter(Boolean).join(' · '))+'</small></div>').join('');
}
function renderMap(){
 const {v,a,all}=val(st.region);const sorted=[...a].sort((a,b)=>(b.signed||b.pub).localeCompare(a.signed||a.pub));
 get('map').innerHTML=controls('<div class="modes" aria-label="地图指标">'+metrics.map((m,i)=>'<button class="'+(i===st.metric?'on':'')+'" data-meter="'+i+'">'+m+'</button>').join('')+'</div>')+
 window.PL_GUIDE('第一次使用区域图谱？','先选主题和年份，再选择地图指标或点击省份。',['选择一级主题和二级分类，限定你要观察的政策范围。','选择年份，地图和右侧政策清单会同步更新。','切换量、占比、主题广度或条款要素核读，观察不同维度。','点击省份或右侧按钮，可继续比较地区或下钻到地级。'],'地图颜色表示当前筛选下的收录情况，不表示治理绩效；灰色可能代表未覆盖或尚未核读，不能理解为零政策。')+
 '<div class="grid"><article class="card"><div class="cardtop"><h2>政策地区分布</h2><span class="label">按发文归属，不按覆盖范围</span></div><div class="sub">'+E(summaries[st.metric])+'</div><div id="hover" class="tip">点击地图或下拉选省，查看该地构成。</div>'+svg()+'<div class="mapnote">底图：'+L(atlasSource,'阿里云 DataV 行政区示意数据')+'。课程分析用的地区示意，非行政边界依据。灰色地区不等于没有政策。</div></article>'+
 '<aside class="card details"><div class="cardtop"><h2>省级画像</h2><select id="region" aria-label="选择地区">'+regOpt(st.region)+'</select></div><div class="sub">'+E(st.region)+' · 当前筛选 <strong class="count">'+a.length+'</strong> 份'+(st.metric>0?' · 地图值 '+E(mode(v)):'')+'</div>'+(!all.length?'<div class="quiet">这个地区在当前范围无可比记录。港澳台本表未覆盖，可去地级下钻查看收录情况。</div>':bands(a))+
 (st.metric===3?'<div class="method">'+(v===null?'该省或当前筛选下没有人工核读条款，不给分。':E(B[st.region].focus)+' · '+E(B[st.region].ref))+'</div>':'')+
 '<h3 class="spaced">相关政策</h3>'+(list(sorted,6)||'<p class="sub">当前筛选没有匹配记录。</p>')+'<button class="action spaced" data-jump="compare">比较 '+E(short(st.region))+' 与其他地区</button> <button class="action spaced" data-jump="municipal">下钻到市级</button></aside></div>'+analysisPanel(all)+catalog();
}
function catalog(){
 let base=st.lib==='国家级'?nat:st.lib==='省级'?pro:[], filtered=subset(base);
 if(st.q){const q=st.q.toLowerCase();filtered=filtered.filter(r=>[r.title,r.no,r.issuer,r.region,r.cat].join(' ').toLowerCase().includes(q));}
 const max=Math.max(1,Math.ceil(filtered.length/10));st.page=Math.min(st.page,max-1);
 const items=filtered.slice(10*st.page,10*st.page+10);
 return '<article id="catalog" class="card catalog spaced"><h2>政策检索</h2><p class="sub">国家级文件不复制计入各省。直辖市按发文层级保留在省级。地级暂用阶段底稿，选择后可打开地级检索。</p>'+window.PL_GUIDE('如何检索政策？','用层级、关键词和年份缩小范围，再展开记录查看出处。',['先选择国家级或省级；地级记录请进入地级下钻。','输入政策标题、文号、地区或发布机关关键词，按回车筛选。','展开任意记录，核对发文机关、日期、分类和原文链接。','点击导出按钮，可下载当前国家级或省级筛选结果。'],'检索结果只代表当前数据底稿中的匹配记录；未检索到不等于当地没有相关政策。')+'<div class="toolbar"><label>层级 <select id="dbLevel">'+['国家级','省级','地级'].map(x=>option(x,x,st.lib)).join('')+'</select></label><label>检索 <input id="query" placeholder="标题、文号、地区" value="'+E(st.q)+'"></label><strong class="count">'+filtered.length+' 份</strong></div>'+
 (st.lib==='地级'?'<div class="quiet">地级阶段总表已接入。<button class="action" data-jump="municipal">打开地级下钻</button></div>':items.map(r=>'<details class="row"><summary>'+E(r.title)+'<small>'+E([r.level,r.region,r.no,r.cat,r.signed||r.pub].filter(Boolean).join(' · '))+'</small></summary><p class="sub">'+E(r.issuer)+'｜签发 '+E(r.signed||'未录')+'｜公布 '+E(r.pub||'未录')+'｜施行 '+E(r.eff||'未录')+'</p><p>'+E(r.evidence||'公开表未附条款定位时，以政策原文为准。')+'</p>'+L(r.url)+' '+L(r.pdf,'附件')+'</details>').join(''))+
 (max>1?'<div class="pagination"><button data-page="-1" '+(!st.page?'disabled':'')+'>上一页</button><span>第 '+(st.page+1)+' / '+max+' 页</span><button data-page="1" '+(st.page===max-1?'disabled':'')+'>下一页</button></div>':'')+'</article>';
}
function rlink(r){return r?(L(r.url,'政策原文')||'')+(r.no?' <small>'+E(r.no)+'</small>':''):'';}
function step(k,title,body,link='',empty=false){return '<div class="step'+(empty?' empty':'')+'"><span class="label">'+E(k)+'</span><h3>'+E(title)+'</h3><p>'+E(body)+'</p>'+link+'</div>';}
function renderResults(){
 get('results').innerHTML=window.PL_GUIDE('如何区分资金执行与环境效果？','先看资金处于哪个阶段，再看环境指标的变化口径。',['项目投资、授信额度和已到位融资是不同概念，不能混为一谈。','环境指标要核对比较年份、指标定义和发布主体。','描述性改善不能自动归因于某项政策；因果结论需要反事实设计。'],'本页是公开案例的执行证据和环境观察，不是全国统计，也不是政策因果效果估计。')+'<div class="split"><article class="card"><span class="label">执行证据 · 兰州气候投融资</span><h2 class="spaced">政策有没有转成资金？</h2><p class="sub">两批 12 个项目的披露口径。额度与到位应分读。</p><div class="series"><div class="quiet">项目总投资<b>479.2 亿</b></div><div class="quiet">授信<b>290.3 亿</b></div><div class="quiet">已到位融资<b>89.5 亿</b></div></div>'+L(srcCash,'查看原披露')+'<p class="method">这证明有资金到位，不说明全部由政策新增，也不说明项目产生了净减排。</p></article><article class="card"><span class="label">环境观察 · 抚顺</span><h2 class="spaced">环境指标发生了什么变化？</h2><div class="series"><div class="quiet">PM₂.₅ 年均浓度<b>下降 19.1%</b></div><div class="quiet">重污染天数<b>下降 36.8%</b></div></div><p class="sub">2025 年与“十三五”末期相比，按市政府发布会口径。仅作描述性环境观察，不是单一政策造成的降幅。</p>'+L(localAir,'查看市政府发布会')+'</article></div>'+
 '<article class="card spaced"><h2>下一步如何开展因果效果评估</h2><div class="flow spaced">'+step('识别对象','气候投融资试点','试点名单与生效口径单列，区级或园区试点不当作整市。')+step('结果变量','城市月度 PM₂.₅ / PM₁₀','接入 2017–2024 年城市月度面板，关联气象和同期治理。')+step('反事实','整市试点与同省对照','当前未接入因果估计结果。正式版应展示试点前趋势、试点后差值及不确定性。')+step('解读门槛','环境改善不等于碳减排','颗粒物是空气质量指标；净碳减排需要对应项目核算和可信基线。','',true)+'</div></article>';
}
function wire(){
 const p=get(st.tab);for(const [id,k] of [['theme','theme'],['subtheme','theme'],['yr','year'],['region','region'],['left','left'],['right','right'],['dbLevel','lib'],['chainType','chain'],['branch','branch']]){
  const el=p.querySelector('#'+id);if(el)el.addEventListener('change',()=>{st[k]=id==='subtheme'&&!el.value?st.theme[0]:el.value;st.page=0;if(id==='chainType')st.branch='';render();p.querySelector('#'+id)?.focus();});
 }
 const exportBtn=p.querySelector('[data-export-catalog]');if(exportBtn)exportBtn.addEventListener('click',exportCatalogCsv);
 const q=p.querySelector('#query'); if(q)q.addEventListener('change',()=>{st.q=q.value;st.page=0;render();get('query')?.focus();});if(q)q.addEventListener('keydown',e=>{if(e.key==='Enter'){e.preventDefault();st.q=q.value;st.page=0;render();get('query')?.focus();}});
 p.querySelectorAll('[data-region]').forEach(el=>{if(!el.dataset.region)return;const n=el.dataset.region;const choose=()=>{st.region=n;render();get('region')?.focus()};el.addEventListener('click',choose);el.addEventListener('keydown',e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();choose()}});el.addEventListener('pointerenter',()=>{get('hover').textContent=n+' · '+metrics[st.metric]+' '+mode(val(n).v);});});
 p.querySelectorAll('[data-meter]').forEach(el=>el.onclick=()=>{st.metric=Number(el.dataset.meter);render();p.querySelector('[data-meter="'+st.metric+'"]')?.focus()});
 p.querySelectorAll('[data-page]').forEach(el=>el.onclick=()=>{st.page+=Number(el.dataset.page);render();get('catalog')?.scrollIntoView()});
 p.querySelectorAll('[data-branch]').forEach(el=>el.onclick=()=>{st.branch=el.dataset.branch;render();get('branch')?.focus()});
 p.querySelectorAll('[data-jump]').forEach(el=>el.onclick=()=>{if(el.dataset.jump==='municipal'){st.drillRegion=st.region;st.tab='municipal';render();return;}st.left=st.region;if(st.right===st.left)st.right=st.left==='江苏省'?'辽宁省':'江苏省';st.tab=el.dataset.jump;render()});
}
function render(){document.querySelectorAll('.pane').forEach(el=>el.hidden=el.id!==st.tab);document.querySelectorAll('.nav button').forEach(el=>{el.classList.toggle('on',el.dataset.tab===st.tab);el.setAttribute('aria-pressed',el.dataset.tab===st.tab);});if(st.tab==='municipal'){window.municipalShow?.(st.drillRegion);st.drillRegion=null;return;}({map:renderMap,compare:renderCompare,chain:renderChain,results:renderResults})[st.tab]();wire();}
function bootPolicyLens(){
 get('stats').innerHTML=[[nat.length,'国家级政策'],[pro.length,'省级政策'],[window.PL.prefectureCount.toLocaleString('zh-CN'),'地级政策底稿']].map(([i,n])=>'<div class="stat"><b>'+i+'</b><span>'+n+'</span></div>').join('');
 const status=get('data-status'),checks=window.PL.dataChecks||[],date=window.PL.snapshotDate||'未提供';
 if(status){
  status.className='data-status '+(checks.length?'has-warnings':'is-ok');
  const ds=window.PL.dataStats||{};
  const dataRows=[['国家级',ds.national??nat.length],['省级',ds.provincial??pro.length],['地级主表',ds.prefectureMain??'—'],['局部适用',ds.prefecturePartial??'—'],['执行证据',ds.execution??window.PL.executionCount],['现行地级单位',ds.regionsCurrent??'—'],['历史辖区',ds.regionsHistorical??'—'],['分类条目',ds.taxonomy??'—'],['响应链分支',ds.chainBranches??'—'],['响应链节点',ds.chainNodes??'—']];
  status.innerHTML='<div class="data-status-head"><strong>数据快照：'+E(date)+'</strong><span class="status-chip '+(checks.length?'warn':'ok')+'">'+(checks.length?'发现 '+checks.length+' 项结构校验提示':'结构校验通过')+'</span></div><p class="data-status-note">校验内容包括记录数量、分类体系、政策与执行编号分离及地区验收状态。通过只表示程序检查符合预设，不代表原文逐条核验或全国收录完整。</p><details class="data-audit"><summary>查看数据规模与质量边界</summary><div class="data-audit-grid">'+dataRows.map(([k,v])=>'<div><b>'+E(v)+'</b><span>'+E(k)+'</span></div>').join('')+'</div><p>已收录：进入当前数据底稿；待核验：尚未完成原文或关键字段核对；未覆盖：当前底稿无对应记录。三者不能互相替代。</p>'+(checks.length?'<ul>'+checks.map(x=>'<li>'+E(x)+'</li>').join('')+'</ul>':'<p>当前结构检查未发现与预设快照不一致的项目。仍需抽查原文链接、发文层级、有效日期、适用范围及条款证据。</p>')+'</details>';
 }
 document.querySelectorAll('.nav button').forEach(el=>el.onclick=()=>{st.tab=el.dataset.tab;render()});render();
}
