'use strict';
const box=$('outbox'), storeName='claimtrace.reports.v4';
let epoch=0, pdfRows=[];
const jsonPost=(path,payload)=>api('/api/'+path,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)});
function upload(path,id,fields={}){
  const file=$(id).files[0];
  if(!file)throw Error('Choose a file first.');
  const f=new FormData();f.append('file',file);
  for(const [k,v] of Object.entries(fields))f.append(k,v);
  return api('/api/'+path,{method:'POST',body:f});
}
function tool(name){
  view(false);$('work').hidden=true;$('studio').hidden=false;
  $('toolsTab').classList.add('active');$('workspace').classList.remove('active');
  for(const section of $('controls').children)section.hidden=section.id!==name;
  for(const b of $('tools').children)b.classList.toggle('active',b.dataset.open===name);
  $('sharePhoto').checked=$('shareSearch').checked=false;
  const current=$('text').value.split('\n')[0];
  if(current){$('query').value=current;$('searchClaim').value=current;$('queryLang').value=automatic?'auto':$('language').value}
  epoch++;
  const tips={document:'Upload a PDF or paste excerpts. Choose a sentence to check, or search the text for evidence.',recording:'Review the transcript and up to three sampled frames here before using them.',photoReview:'Credentials and model scores are separate from factual verdicts.',lookup:'Search results cannot establish whether a claim is true. Inspect the publication date and original sources.'};
  box.innerHTML='<div class="eyebrow">REVIEW</div><h3>'+tips[name]+'</h3>';
  window.scrollTo(0,0);
}
$('toolsTab').onclick=()=>tool('document');
$('back').onclick=()=>view(false);
document.querySelectorAll('[data-open]').forEach(el=>el.onclick=()=>tool(el.dataset.open));
function action(id,work){
  $(id).onclick=async()=>{
    const run=++epoch;
    $(id).disabled=true;
    box.innerHTML='<p role="status">Working on this request…</p>';
    try{
      const show=await work();
      if(epoch===run){show();if(innerWidth<790)box.scrollIntoView({block:'start'});}
    }catch(e){if(epoch===run)box.textContent=e.message}
    finally{$(id).disabled=false}
  };
}
function useClaim(t,language='auto'){
  view(false);clean();$('text').value=t;
  if(language==='auto'||!language)setAuto();
  else{$('language').value=language;$('language').onchange()}
  $('text').focus();
}
function addPassage(item){
  const fields=()=>[...document.querySelectorAll('.ref textarea')];
  if(!fields().some(x=>!x.value.trim())&&fields().length>=6)return alert('Remove a source before adding another.');
  const claim=$('query').value.trim();
  if(claim&&claim!==$('text').value.trim())useClaim(claim,$('queryLang').value);
  view(false);
  $('mode').value='bundle';mode();
  if(!fields().some(x=>!x.value.trim()))addReference();
  const input=fields().find(x=>!x.value.trim());
  input.value=item.original;
  input.parentNode.querySelector('select').value=item.language;
  input.parentNode.querySelector('[type=url]').value=$('cite').value;
  reset();input.focus();
}
function listPassages(rows,heading){
  box.innerHTML='<h2>'+esc(heading)+'</h2><p>Read the source in context. Add an independent excerpt to the comparison or use it as a new claim.</p>';
  rows.forEach(item=>{
    const block=document.createElement('article');
    const page=item.page?'Page '+item.page+' · ':'';
    block.innerHTML='<small>'+page+'Excerpt '+(item.index+1)+(item.hybrid===undefined?'':' · Hybrid '+item.hybrid.toFixed(3)+' · Semantic '+item.semantic.toFixed(3))+'</small><p dir="auto">'+esc(item.original)+'</p>'+
      (item.english&&item.english!==item.original?'<p>'+esc(item.english)+'</p>':'')+
      (item.truncated?'<small>Excerpt cut at 1,000 characters. Check the PDF.</small><br>':'')+
      '<button>Add as evidence</button>'+(item.original.length<=500?'<button>Use as claim</button>':'');
    block.firstElementChild.nextElementSibling.dir='auto';
    block.querySelector('button').onclick=()=>addPassage(item);
    if(item.original.length<=500)block.lastElementChild.onclick=()=>useClaim(item.original,item.language);
    box.append(block);
  });
}
function docRows(){
  const rows=$('docText').value.split('\n').map(s=>s.trim()).filter(Boolean);
  if(!rows.length||rows.length>40||rows.some(t=>t.length>1000))throw Error('Use 1–40 excerpts of at most 1,000 characters each.');
  return rows.map((original,index)=>({index,original,language:$('docLang').value,page:pdfRows[index]?.page,truncated:pdfRows[index]?.truncated}));
}
$('docText').oninput=()=>{pdfRows=[];epoch++;box.textContent='Review the updated passages to refresh this list.'};
$('docFile').onchange=async()=>{
  const run=++epoch;
  if(!$('docFile').files.length)return;
  box.textContent='Reading the PDF locally…';
  $('cite').value='';$('docText').value='';pdfRows=[];
  try{
    const result=await upload('pdf','docFile');
    if(run!==epoch)return;
    pdfRows=result.items;
    $('docText').value=pdfRows.map(x=>x.text).join('\n');
    listPassages(docRows(),result.limited?'First 40 excerpts':'PDF excerpts');
  }catch(e){if(run===epoch)box.textContent=e.message}
};
action('listDoc',async()=>{const rows=docRows();return ()=>listPassages(rows,'Source excerpts')});
action('rank',async()=>{
  const rows=docRows();
  const r=await jsonPost('rank',{text:$('query').value,language:$('queryLang').value,passages:rows.map(x=>({text:x.original,language:x.language}))});
  return ()=>listPassages(r.hits.map(x=>({...rows[x.index],...x})),'Ranked passages');
});
action('transcribe',async()=>{
  const r=await upload('clip','clipFile');
  return ()=>{
    box.innerHTML='<h2>Recording review</h2>';
    if(r.segments.length){
      box.innerHTML+='<p>Review the wording and keep one short statement per line.</p><textarea id="transcript" rows="5" dir="auto" aria-label="Transcript"></textarea><button id="applySpeech">Use reviewed text</button>';
      $('transcript').value=r.segments.map(s=>s.text).join('\n');
      $('applySpeech').onclick=()=>useClaim($('transcript').value);
    }else box.innerHTML+='<p>No speech was recognized.</p>';
    r.frames.forEach(f=>{
      const frame=document.createElement('article');
      frame.innerHTML='<small>'+f.seconds+' seconds</small><img alt="Sampled video frame" src="data:image/jpeg;base64,'+f.jpeg+'"><button>Compare with caption</button>';
      frame.querySelector('button').onclick=()=>{
        view(false);const dt=new DataTransfer();
        dt.items.add(new File([Uint8Array.from(atob(f.jpeg),c=>c.charCodeAt(0))],'frame.jpg',{type:'image/jpeg'}));
        $('photo').files=dt.files;$('photoBox').open=true;$('photo').onchange();$('text').focus();
      };
      box.append(frame);
    });
  };
});
function leads(rows){
  return rows.map(x=>'<article><small>'+esc(x.source)+' · '+esc(x.date||'Date unknown')+'</small><p>'+link({...x,source:x.title})+'</p><p>'+esc(x.note||'')+'</p></article>').join('');
}
$('reverse').onchange=()=>{$('sharePhoto').checked=false;$('reverseRow').hidden=!$('reverse').checked};
$('inspectFile').onchange=()=>{$('sharePhoto').checked=false;epoch++;box.textContent='Ready to inspect.'};
$('searchClaim').oninput=()=>{$('shareSearch').checked=false};
$('providers').onchange=()=>{$('shareSearch').checked=false};
action('inspect',async()=>{
  const fields={face:$('face').checked,web:$('reverse').checked,consent:$('sharePhoto').checked};
  $('sharePhoto').checked=false;
  const r=await upload('inspect','inspectFile',fields);
  return ()=>{
    box.innerHTML='<h2>Image review</h2><p>'+esc(r.metadata.format)+' · '+r.metadata.width+' × '+r.metadata.height+' pixels</p>'+
      '<div class="review"><b>Content Credentials</b><p>'+esc(r.credentials.status)+' '+esc(r.credentials.generator||'')+'</p></div>'+
      (r.experimental_face_score===undefined?'':'<div class="review visual"><b>Experimental synthetic face score · '+r.experimental_face_score.toFixed(3)+'</b><p>Higher scores indicate more resemblance to the model’s fake class. This is an uncalibrated signal for cropped faces. It cannot prove manipulation.</p></div>')+
      (r.web_error?'<p>'+esc(r.web_error)+'</p>':'')+(r.matches?leads(r.matches)||'<p>No matching pages returned.</p>':'');
  };
});
action('research',async()=>{
  const providers=[...$('providers').querySelectorAll('input:checked')].map(x=>x.value);
  const consent=$('shareSearch').checked;$('shareSearch').checked=false;
  if(!providers.length)throw Error('Choose at least one source.');
  const r=await jsonPost('research',{text:$('searchClaim').value,providers,consent});
  return ()=>box.innerHTML='<h2>Reading leads</h2><p>'+Object.entries(r.status).map(([k,v])=>esc(k)+' · '+esc(v)).join(' / ')+'</p><p>'+esc(r.notice)+'</p>'+leads(r.results);
});
api('/api/capabilities').then(info=>{
  $('speechStatus').textContent=info.speech?'Whisper weights installed':'Run the 4.0 installer for local speech recognition.';
  $('visionProvider').textContent=info.providers.vision?'Google Vision configured':'Set GOOGLE_VISION_API_KEY in .env to enable.';
  $('reverse').disabled=!info.providers.vision;
  for(const [code,name] of Object.entries({gdelt:'GDELT news',wikidata:'Wikidata entities',factcheck:'Google Fact Check',brave:'Brave Search'})){
    const enabled=info.providers[code]!==false;
    $('providers').insertAdjacentHTML('beforeend','<label class="toggle"><input type="checkbox" value="'+code+'" '+(!enabled?'disabled':code==='gdelt'||code==='wikidata'?'checked':'')+'><span>'+name+(!enabled?' · key required':'')+'</span></label>');
  }
}).catch(()=>{$('speechStatus').textContent='Check your local connection.'});
function reports(){try{return JSON.parse(localStorage.getItem(storeName)||'[]')}catch{return []}}
function saveReport(r){
  try{
    const rows=reports();if(rows.length>=20)return alert('Delete an older report before saving another.');
    localStorage.setItem(storeName,JSON.stringify([{at:new Date().toISOString(),report:r},...rows]));
    $('saveReport').textContent='Saved';$('saveReport').disabled=true;
  }catch{alert('Storage unavailable or full. Use Save JSON instead.')}
}
function historyView(){
  view(false);$('work').hidden=true;$('history').hidden=false;$('workspace').classList.remove('active');$('historyTab').classList.add('active');
  const rows=reports(),el=$('historyRows'),keys=['Supported','Refuted','Uncertain'];
  el.innerHTML=rows.length?'<div class="stats">'+keys.map(k=>'<div class="'+k+'"><strong>'+rows.reduce((n,t)=>n+t.report.summary[k],0)+'</strong>'+k+'</div>').join('')+'<div><strong>'+rows.length+'</strong>Reports</div></div>':'<p>Choose Save on a completed verification to keep a local copy.</p>';
  rows.forEach(({at,report},i)=>{
    const card=document.createElement('div');card.className='panel';
    card.innerHTML='<small>'+esc(new Date(at).toLocaleString())+' · '+esc(report.engine)+'</small><h3>'+esc(report.claims[0].claim)+'</h3><button>Open report</button><button>Delete</button>';
    card.querySelector('button').onclick=()=>{view(false);render(report);$('results').insertAdjacentHTML('afterbegin','<p class="review">Saved report · '+esc(new Date(at).toLocaleString())+'. Run a new check for current evidence.</p>');$('results').scrollIntoView()};
    card.lastElementChild.onclick=()=>{rows.splice(i,1);localStorage.setItem(storeName,JSON.stringify(rows));historyView()};
    el.append(card);
  });
}
$('historyTab').onclick=historyView;
$('erase').onclick=()=>{if(confirm('Delete all saved reports from this browser?')){localStorage.removeItem(storeName);historyView()}};
