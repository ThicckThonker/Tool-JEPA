'use strict';
const $ = id => document.getElementById(id);
const read = id => JSON.parse($(id).textContent);
const data=read('evidence'), controls=read('controls'), db=read('metrics');
const green='#006b60', blue='#41599d', copper='#a44c22';
const nameOf=id=>({jepa:'JEPA',ridge:'Ridge',neural_mlp:'MLP',pca_mlp:'PCA–MLP',extra_trees:'Extra Trees',mixed:'Mixed'}[id.slice(id.indexOf('_')+1)])+(id.startsWith('boost')?' (4)':'');
const num=n=>n.toLocaleString('en-US'), pct=x=>x.toFixed(2)+'%', diff=x=>(x>0?'+':'')+x.toFixed(2)+' pp';
const bar=(label,x,color=green,max=100,txt=pct(x))=>'<div class="bar"><div class="flex"><span>'+label+'</span><b>'+txt+'</b></div><div class="rail"><i style="--tone:'+color+';width:'+Math.min(100,100*Math.abs(x)/max)+'%"></i></div></div>';
const table=(title,labels,rows)=>'<div class="scroll" tabindex="0" role="region" aria-label="'+title+'"><table><caption>'+title+'</caption><thead><tr>'+labels.split('|').map(x=>'<th scope="col">'+x+'</th>').join('')+'</tr></thead><tbody>'+rows.map(([k,...r])=>'<tr><th scope="row">'+k+'</th>'+r.map(x=>'<td>'+x+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>';
function listen(ids,fn,event='change'){ids.split(' ').forEach(id=>$(id).addEventListener(event,fn));fn()}
function nav(open){$('menu').setAttribute('aria-expanded',String(open));$('chapters').classList.toggle('open',open)}
$('menu').onclick=()=>nav(!$('chapters').classList.contains('open'));
document.addEventListener('click',e=>{if(!e.target.closest('#menu'))nav(false)});
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&$('chapters').classList.contains('open')){nav(false);$('menu').focus()}});
document.addEventListener('focusin',e=>{if(!e.target.closest('nav'))nav(false)});
const navLinks=[...$('chapters').querySelectorAll('a')];
function track(){let active=navLinks.filter(l=>$(l.hash.slice(1)).getBoundingClientRect().top<=135).pop();
if(window.innerHeight+scrollY>=document.documentElement.scrollHeight-4)active=navLinks.at(-1);
for(const l of navLinks)if(l===active)l.setAttribute('aria-current','location');else l.removeAttribute('aria-current')}
window.addEventListener('scroll',track,{passive:true});track();
$('play').onclick=()=>{const paused=$('weight').classList.toggle('paused');$('play').textContent=paused?'▷ Play':'Ⅱ Pause';$('play').setAttribute('aria-label',paused?'Play animation':'Pause animation')};
function demo(focus=false){
 $('case').innerHTML='<fieldset><legend>Choose one tool before seeing the question.</legend><p>The load is visible for 0.2 seconds. A readout measures motion. A boundary check detects crossing.</p><div class="actions"><button id="state" aria-pressed="false">State readout</button><button id="boundary" aria-pressed="false">Boundary check</button></div><label><input type="checkbox" id="installed" checked> Fallback predictor already available</label><button class="primary" disabled id="commit">Reveal the question →</button></fieldset>';
 if(focus)$('state').focus({preventScroll:true});
 for(const id of ['state','boundary'])$(id).onclick=()=>{
  for(const k of ['state','boundary'])$(k).setAttribute('aria-pressed',String(k===id));
  $('commit').disabled=false;
  $('commit').onclick=()=>{
   const message=id==='state'?'The state readout supplies the correct angular velocity of 0.430197 rad/s.':$('installed').checked?'The boundary check cannot measure angular velocity. The agent must use the available fallback predictor. Figure 1 gives the reference value of 0.430197 rad/s and reports no prediction for this case.':'The boundary check cannot measure angular velocity. With no predictor available, the agent abstains.';
   $('case').innerHTML='<span class="eyebrow">'+$(id).textContent+' selected</span><strong tabindex="-1" id="reveal">What is the angular velocity at one second?</strong><p>'+message+'</p><button id="reset">Try again ↺</button> <a href="'+document.querySelector('a[href$="overview.svg"]').href+'">Figure 1 ↗</a>';
   $('reset').onclick=()=>demo(true);$('reveal').focus({preventScroll:true});
  }
 }
}
demo();
const replay=db.selection_replay, labels=['Frequency','Direct LLM','Predicted questions'], palette=[green,blue,copper];
function replayBars(values){return values.map((x,i)=>bar(labels[i],x,palette[i],100,pct(x)+(i?' · '+diff(x-values[0]):''))).join('')}
listen('scope',()=>{
 const i=$('scope').selectedIndex, weights=[496,194,200,100];
 const values=i===1?[4,5,6].map(j=>weights.slice(0,3).reduce((s,n,k)=>s+n*replay[k][j],0)/890):replay[i?i-2:4].slice(4);
 $('domains').innerHTML=replayBars(values)+'<p class="note">System accuracy over '+num(i===0?990:i===1?890:weights[i-2])+' questions × 36 settings. Gaps are relative to frequency.</p>';
});
listen('mix',()=>{
 const t=+$('mix').value, vals=replay[5].slice(4).map((v,j)=>v+(replay[9][j+4]-v)*t/100);
 $('mixLabel').value=t+'%';$('mixBars').innerHTML=replayBars(vals);
 const y=v=>37-61*v, x=43+3.25*t;
 let chart='<svg viewBox="0 0 405 221" role="img" aria-label="Both policies narrow the accuracy gap with frequency as the uncommon share increases." font-size="14" fill="#314d59">';
 for(let v of [0,-.5,-1,-1.5,-2])chart+='<path d="M43 '+y(v)+'h325" stroke="'+(v?'#d2deda':'#526b74')+'" stroke-dasharray="'+(v?'none':'4 3')+'"/><text x="34" y="'+(y(v)+5)+'" text-anchor="end">'+v+'</text>';
 for(let v of [0,25,50,75,100])chart+='<text x="'+(43+3.25*v)+'" y="201" text-anchor="middle">'+v+'%</text>';
 chart+='<path d="M'+x+' 20V180" stroke="#7c949b"/>';
 for(const j of [1,2]){
  let p=y(vals[j]-vals[0]);
  chart+='<path d="M43 '+y(replay[5][j+4]-replay[5][4])+'L368 '+y(replay[9][j+4]-replay[9][4])+'" stroke="'+palette[j]+'" stroke-width="3" '+(j===1?'stroke-dasharray="7 3"':'')+'/><circle cx="'+x+'" cy="'+p+'" r="5" stroke="white" fill="'+palette[j]+'"/>';
 }
 $('shift').innerHTML=chart+'</svg><div class="legend"><span style="--tone:'+blue+'">Direct LLM · dashed</span><span style="--tone:'+copper+'">Predicted questions · solid</span></div>';
},'input');
listen('gate',()=>{
 const on=$('gate').value==='on',rows=db.reliability.filter(r=>r[1]===(on?'fallback_allowed':'abstain_on_fallback'));
 const colors=[green,'#bc5c32','#8c9fac','#594778'],out=['Correct','Wrong','Abstained','Format failure'];
 $('outcomes').innerHTML=rows.map((r,i)=>'<b>'+labels[1-i]+'</b><div class="stack">'+r.slice(4,8).map((x,j)=>'<i style="--tone:'+colors[j]+';width:'+100*x/r[3]+'%"></i>').join('')+'</div><div class="legend">'+r.slice(4,8).map((x,j)=>'<span style="--tone:'+colors[j]+'">'+out[j]+' '+num(x)+'</span>').join('')+'</div>').join('')+table('83,160 incoming requests per policy','Policy|Coverage|Precision|Recall|Micro F1',rows.map((r,i)=>[labels[1-i],...r.slice(11).map(pct)]));
 $('gateNote').textContent=on?'Four-stage JEPA can answer a request if the agent has acquired it or already has it.':'The archived off condition treats predictor outputs and nearest-transition retrieval in ScienceWorld as abstentions. Neither condition uses a confidence threshold.';
});
const combos=db.policy_outcomes.map(r=>[...r,db.cpu_matched.find(m=>m[0]===r[0])[r[1]==='direct'?7:8]]);
const policy=r=>r[1]==='direct'?'Direct LLM':'Frequency';
const getCombo=(id,method)=>combos.find(r=>r[0]===id&&r[1]===method);
function utility(){
 const w=+$('penalty').value, a=getCombo('boost_jepa','direct'),b=getCombo($('trade').selectedIndex?'single_jepa':'boost_jepa','frequency');
 const gain=b[3]-a[3],loss=b[4]-a[4],v=gain-w*loss;
 $('penLabel').value=w.toFixed(2);$('value').innerHTML='<b>'+policy(b)+' + '+nameOf(b[0])+' versus direct LLM + JEPA (4)</b><span class="big">'+(v>0?'Frequency':'Direct LLM')+' leads by '+num(Math.round(Math.abs(v)*100)/100)+' units</span>Frequency returns '+num(gain)+' more correct and '+num(loss)+' more wrong answers. The policies tie at a penalty of '+(gain/loss).toFixed(3)+'.';
}
listen('penalty',utility,'input');$('trade').onchange=utility;
function choices(){
 const lim=+$('budget').value,k=+$('sortCost').value,all=$('allCosts').getAttribute('aria-pressed')==='true';
 const viable=combos.filter(r=>r[14]<=lim), sorted=(all?[...combos]:viable).sort((a,b)=>k===14?a[k]-b[k]:b[k]-a[k]);
 $('choices').innerHTML='<span class="big">'+viable.length+' of 22 combinations fit</span>'+table('Pooled across seven slot limits · forecast CPU per incoming request','Selection|Predictor|CPU (µs)|Precision|Recall|Micro F1|Budget',sorted.map(r=>[policy(r),nameOf(r[0]),r[14].toFixed(2),...r.slice(11,14).map(pct),r[14]<=lim?'<span class="in">Fits</span>':'Above']));
 $('allCosts').textContent=all?'Show only those that fit':'Show all 22';
}
listen('budget sortCost',choices);$('allCosts').onclick=()=>{$('allCosts').setAttribute('aria-pressed',String($('allCosts').getAttribute('aria-pressed')!=='true'));choices()};
listen('slot',()=>{
 const k=+$('slot').value,r=db.slot_cost.find(x=>x[0]===k),q=db.slot_outcomes.find(x=>x[0]===k&&x[1]==='direct');
 $('slotCosts').innerHTML='<span class="big">'+r[2].toFixed(2)+' µs per request</span>'+bar('100 µs reference',100,blue,140,'100 µs')+bar('At '+k+' slots',r[2],r[2]>100?copper:green,140,r[2].toFixed(2)+' µs')+'<p>'+num(q[7])+' calls on 11,880 requests. Direct selection returns '+num(q[3])+' correct answers, '+num(q[4])+' wrong answers, '+num(q[5])+' abstentions and '+num(q[6])+' format failures.</p>';
});
function profile(){
 const id=$('profile').value, r=db.cpu_matched.find(x=>x[0]===id);
 $('prof').innerHTML='<div class="flow"><div><b>'+r[1].toFixed(3)+' s</b>fit CPU time</div><div><b>'+r[2].toFixed(1)+' MiB</b>peak working set</div><div><b>'+pct(r[6])+'</b>fallback accuracy</div></div><p class="note">CPU time per forecast, in µs, for '+nameOf(id)+' · '+db.cpu_workloads.filter(w=>w[0]===id).map(w=>w[1].replaceAll('_',' ')+' '+w[4].toFixed(1)).join(' · ')+'</p>';
 for(const b of $('costGraph').querySelectorAll('button'))b.setAttribute('aria-pressed',String(id===b.value));
}
let best=-1;
$('costGraph').innerHTML=db.cpu_matched.map(x=>{
 const improved=x[6]>best;best=Math.max(best,x[6]);
 return '<button value="'+x[0]+'"><span>'+nameOf(x[0])+'</span><span class="log"><i class="'+(improved?'best':'')+'" style="left:'+100*(Math.log10(x[3])-1.6)/3.45+'%"></i></span><span>'+x[3].toFixed(2)+' µs</span><span>'+pct(x[6])+'</span></button>';
}).join('');
$('costGraph').onclick=e=>{const b=e.target.closest('button');if(b){$('profile').value=b.value;profile()}};
listen('profile',profile);
function matrix(){
 const pre=$('features').value==='pretrained', family=$('family');
 family.options[3].disabled=pre;family.options[2].textContent=pre?'All 11 matched variants':'All 17 answerers';
 if(pre&&family.value==='Original')family.value='';
 const m=+$('metric').value,gap=m>6, rows=(pre?controls.modern:data.models).filter(x=>x[0].startsWith(family.value)||(x[0]==='Mixed ensemble'&&family.value==='Boosted')).sort((a,b)=>b[m]-a[m]);
 const scale=gap?Math.max(...rows.map(x=>Math.abs(x[m]))):100;
 $('matrix').innerHTML=rows.map(x=>bar(x[0],x[m],gap?(x[m]<0?copper:blue):(/PCA|JEPA/.test(x[0])?blue:green),scale,gap?diff(x[m]):pct(x[m]))).join('');
 $('basis').textContent=gap?'Direct LLM minus frequency. Bar length shows the magnitude. Negative gaps favor frequency.':(m<=4?num(data.calls[m-1])+' calls':m===5?'100,296 calls, each weighted equally':'Equal weight for each benchmark')+' · Blue denotes latent predictors. The mixed and original pipelines are separate comparisons.';
}
listen('features family metric',matrix);
const modelLabel=s=>{
 const [k,z,w]=s.split('_');return (k==='pca'?'PCA–MLP':k==='linear'?'Linear control':'JEPA')+' · '+z.slice(1)+' coordinates'+(k==='pca'?'':' · weight '+w.slice(3))
};
function representations(){
 const options=[...new Set(controls.study.filter(r=>r[0]===$('task').value).map(r=>r[1]))].map(s=>'<option value="'+s+'">'+modelLabel(s)+'</option>').join('');
 $('repA').innerHTML=options;$('repB').innerHTML=options;$('repB').value='jepa_z8_rec1';study()
}
function study(){
 const task=$('task').value,src=$('source').value,dec=$('decoder').value;
 const pair=[$('repA').value,$('repB').value], match=(r,m)=>r[0]===task&&r[1]===m&&r[2]===src&&r[3]===dec;
 const a=pair.map(m=>controls.study.find(r=>match(r,m)));
 const score=(x,k)=>100*x[k]/x[k+1], props=pair.map(m=>db.properties.filter(r=>match(r,m)));
 const propertyLabel=s=>s.replace('load/','').replace('arm/','').replaceAll('_',' ').replace('/',' · ').replace(/^./,a=>a.toUpperCase());
 $('scores').innerHTML='<div class="pair">'+[4,6].map(k=>'<div class="stat"><b>'+(k===4?'Individual answers':'Complete states')+'</b>'+a.map((x,i)=>bar((i?'B':'A')+' · '+num(x[k])+' / '+num(x[k+1]),score(x,k),i?blue:green,100,(Math.round(score(x,k)*1000)%10===5?score(x,k).toFixed(3)+'%':pct(score(x,k))))).join('')+'</div>').join('')+'</div>'+table('Correct answers by property · '+a[0][7]+' states','Property|A · First|B · Second|B − A',props[0].map(x=>{
 const y=props[1].find(r=>r[4]===x[4]);return [propertyLabel(x[4]),x[5],y[5],(y[5]>x[5]?'+':'')+(y[5]-x[5])]}));
}
listen('task',representations);listen('source decoder repA repB',study);
function weights(){
 const w=+$('share').value/100;
 const [p,j]=read('propertyData')[$('propertyDecoder').selectedIndex].map(x=>(w*x[2]+(1-w)*(x[0]+x[1]+x[3])/3)/2);
 $('shareLabel').value=$('share').value+'%';
 $('weighted').innerHTML=bar('PCA–MLP',p,green,100,p.toFixed(3)+'%')+bar('JEPA',j,blue,100,j.toFixed(3)+'%')+'<b>JEPA minus PCA–MLP &nbsp; '+(j>=p?'+':'')+(j-p).toFixed(3)+' pp</b>';
}
listen('share',weights,'input');$('propertyDecoder').onchange=weights;$('equal').onclick=()=>{$('share').value=25;weights()};
const headers={"boosting":"dataset,extra_trees_pp,ridge_pp,mlp_pp,pca_mlp_pp,jepa_pp,jepa_fixed,jepa_lost,jepa_ci_low_pp,jepa_ci_high_pp,jepa_system_pp","mixed_stages":"dataset,stage_sequence,mixed_pct,jepa_four_stage_pct,mixed_minus_jepa_pp,ci_low_pp,ci_high_pp","acquisition_prompts":"policy,model,guidance,requests,returned,abstentions,format_errors,returned_k6,returned_k10,change_k10_minus_k6","policy_outcomes":"predictor,policy,n,correct,wrong,unanswered,invalid,calls,fallback_correct,returned,coverage_pct,precision_pct,recall_pct,micro_F1_pct","cpu_matched":"predictor,fit_cpu_s,peak_fit_MiB,forecast_cpu_us,calls,correct,accuracy_pct,direct_cpu_us_per_request,frequency_cpu_us_per_request","cpu_workloads":"predictor,dataset,fit_cpu_s,peak_fit_MiB,forecast_cpu_us,calls,correct,direct_calls,frequency_calls","selection_replay":"dataset,budget,uncommon_share_pct,validation,frequency_pct,direct_llm_pct,predicted_questions_pct","slot_cost":"slots,requests_per_policy,direct_four_stage_jepa_cpu_us,combined_calls,combined_jepa_system_pct,combined_original_system_pct","slot_outcomes":"budget,policy,n,correct,wrong,unanswered,invalid,calls,fallback_correct,returned","reliability":"policy,gate,predictor,n,correct,wrong,unanswered,invalid,calls,fallback_correct,returned,coverage_pct,precision_pct,recall_pct,micro_F1_pct","properties":"domain,model,source,decoder,query,correct,n,accuracy_pct"};
function download(name,header,rows){
 const a=document.createElement('a');
 a.href=URL.createObjectURL(new Blob([[header,...rows.map(x=>x.map(v=>'"'+String(v).replaceAll('"','""')+'"').join(','))].join('\r\n')+'\r\n'],{type:'text/csv;charset=utf-8'}));
 a.download=name+'.csv';document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(a.href),2500);
}
$('csv').onclick=()=>{const pre=$('features').value==='pretrained';download(pre?'pretrained_accuracy':'accuracy','answerer,Plancraft,ScienceWorld,CLEVRER,SimPhysQA,pooled_pct,macro_pct,policy_pooled_pp,policy_macro_pp',pre?controls.modern:data.models)};
for(const b of document.querySelectorAll('button[data-file]'))b.onclick=()=>download(b.dataset.file,headers[b.dataset.file],db[b.dataset.file]);

function markTables(){
 for(const box of document.querySelectorAll('.scroll')){
  const t=box.querySelector('table');
  if(!t)continue;
  const wide=t.offsetWidth>box.clientWidth+1;
  box.classList.toggle('wide',wide);
  box.tabIndex=wide?0:-1;
 }
}
const observer=new MutationObserver(()=>requestAnimationFrame(markTables));
observer.observe(document.querySelector('main'),{childList:true,subtree:true});
for(const d of document.querySelectorAll('details'))d.addEventListener('toggle',markTables);
window.addEventListener('resize',markTables);markTables();
