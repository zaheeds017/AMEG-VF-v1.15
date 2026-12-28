const $=id=>document.getElementById(id);
const esc=t=>String(t).replace(/[&<>"']/g,v=>'&#'+v.charCodeAt(0)+';');
const pct=x=>(100*x).toFixed(1)+'%';
let sources=[], image=null, inputUrl="", data;
let languageInfo,photoUrl,automatic=true,typingTimer,sequence=0;
function setAuto(){
  automatic=true;$('manual').hidden=true;$('changeLanguage').textContent='Change';
  $('language').value='eng_Latn';languageMode();scheduleDetection();
}
function scheduleDetection(){
  clearTimeout(typingTimer);sequence++;
  if(!automatic)return;
  const t=$('text').value.trim();
  $('autoLabel').textContent=t?'Detecting language…':'Auto-detect language';
  $('previewTranslation').hidden=true;
  if(!t){$('language').value='eng_Latn';languageMode(false);return}
  typingTimer=setTimeout(()=>detectNow().catch(()=>{}),320);
}
async function detectNow(){
  clearTimeout(typingTimer);
  if(!automatic)return $('language').value;
  const text=$('text').value.trim(),seq=++sequence;
  try{
    const d=await api('/api/detect',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({text})});
    if(seq!==sequence||!automatic||text!==$('text').value.trim())return;
    $('language').value=d.language;
    $('autoLabel').textContent=d.name+(d.ambiguous?' · check language':' · detected');
    languageMode(false);
    return d.language;
  }catch(e){
    if(seq===sequence){$('autoLabel').textContent=text?'Language unclear · type more':'Auto-detect language';$('previewTranslation').hidden=true;}
    throw e;
  }
}
$('changeLanguage').onclick=()=>{
  if(!automatic){setAuto();return}
  sequence++;clearTimeout(typingTimer);automatic=false;$('manual').hidden=false;
  $('changeLanguage').textContent='Auto';$('language').onchange();$('language').focus();
};
$('detect').onclick=setAuto;
$('text').addEventListener('input',scheduleDetection);
function languageMode(clear=true){
  const lang=$('language').value, info=languageInfo?.languages[lang];
  const translated=lang!=='eng_Latn';
  $('previewTranslation').hidden=!translated;
  $('langNote').textContent=translated?
    (languageInfo?.translation?'Original and English translation will appear together. Check names and negation.':'Run INSTALL_MULTIMODAL.bat or sh install_multimodal.sh and restart.')+
    (info?.ocr?'':' OCR is unavailable for this script.'):(automatic?'Text is identified locally. For non-English screenshots, choose Change before reading the image.':'Manual selection applies to text and screenshots.');
  $('text').placeholder=lang==='tel_Telu'?'భారతదేశ రాజధాని న్యూఢిల్లీ.':lang==='hin_Deva'?'मंगल ग्रह के दो चंद्रमा हैं।':'Paste a headline or a short statement…';
  if(clear)reset();
}
async function loadLanguages(){
  languageInfo=await api('/api/languages');
  const entries=Object.entries(languageInfo.languages);
  const favorites=['eng_Latn','tel_Telu','hin_Deva','tam_Taml','kan_Knda','mal_Mlym','mar_Deva','ben_Beng','urd_Arab','guj_Gujr'];
  for(const id of ['language','evidenceLanguage']){
    const box=$(id);box.replaceChildren();
    for(const [title,rows] of [['English and Indian languages',favorites.map(k=>[k,languageInfo.languages[k]])],['More languages',entries.filter(([k])=>!favorites.includes(k))]]){
      const group=document.createElement('optgroup');group.label=title;
      for(const [k,v] of rows)group.append(new Option(v.name,k));
      box.append(group);
    }
    box.value='eng_Latn';
  }
  $('evidenceLanguage').prepend(new Option('Auto-detect','auto'));
  $('evidenceLanguage').value='auto';
  for(const select of document.querySelectorAll('.ref select')) populateSource(select);
  for(const id of ['docLang','queryLang']){
    $(id).replaceChildren(...[...$('language').children].map(node=>node.cloneNode(true)));
    $(id).prepend(new Option('Auto-detect','auto'));$(id).value='auto';
  }
  if($('text').value)scheduleDetection();
  $('visionStatus').textContent=languageInfo.vision?'CLIP ready · one short caption per check.':'Install the vision model with python model_setup.py --vision.';
  languageMode();
}
$('language').onchange=()=>{
  sequence++;automatic=false;$('manual').hidden=false;$('changeLanguage').textContent='Auto';
  $('autoLabel').textContent=$('language').selectedOptions[0].textContent+' · manual';languageMode();
};
$('evidenceLanguage').onchange=reset;
$('alternative').oninput=reset;
function removePhoto(){
  if(photoUrl)URL.revokeObjectURL(photoUrl);
  $('photo').value='';$('thumbnail').removeAttribute('src');$('alternative').value='';$('photoInfo').hidden=true;
}
$('removePhoto').onclick=()=>{removePhoto();reset()};
$('photo').onchange=()=>{
  reset();
  const file=$('photo').files[0];
  if(!file){removePhoto();return}
  if(file.size>5242880){removePhoto();return error('Maximum file size is 5 MiB.')}
  if(photoUrl)URL.revokeObjectURL(photoUrl);
  photoUrl=URL.createObjectURL(file);$('thumbnail').src=photoUrl;$('photoInfo').hidden=false;
};
$('previewTranslation').onclick=async()=>{
  reset();busy(true);
  try{
    const r=await api('/api/translate',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({text:$('text').value,language:$('language').value})});
    $('translationPreview').textContent=r.claims.map(t=>t.english).join('\n');
    $('translationPreview').hidden=false;
  }catch(e){error(e.message)}finally{busy(false)}
};
function contextPanels(r){
  const t=r.translation, v=r.visual;
  const translations=t.claims.length?'<section class="review"><b>'+esc(languageInfo.languages[t.language].name)+' → English</b>'+t.claims.map(pair=>'<p dir="auto">'+esc(pair.original)+'</p><p>'+esc(pair.english)+'</p>').join('')+'<small>Check that the translation preserves names, dates and meaning.</small></section>':'';
  const visual=v?'<section class="review visual"><b>Visual comparison · '+esc(v.model)+'</b>'+v.captions.map((cap,i)=>'<div><small>'+(i?'Alternative':'Claim')+' · cosine '+cap.cosine.toFixed(3)+'</small><p>'+esc(cap.english)+'</p></div>').join('')+'<p>'+esc(v.notice)+'</p></section>':'';
  return translations+visual;
}
let reviewers={}, extended=false;
function engineMode(){
  const e=$('engine').value;
  $('engineNote').textContent=e==='minilm'?'Local sentence matching and inference.':
    !extended?'Install locally with python model_setup.py --extended, then refresh this page.':
    e==='consensus'?'Two local models must agree. This can withhold more answers.':'Checks text with a model trained on FEVER, MNLI and ANLI.';
}
$('engine').onchange=()=>{engineMode();reset()};
function reviewMode(){
  const name=$('reviewer').value, cloud=name!=='local';
  $('consentRow').hidden=!cloud;
  $('consent').checked=false;
  $('consent').required=cloud;
  const info=reviewers[name];
  $('reviewNote').textContent=!cloud?'No claims are sent to an AI provider.':
    info?.error?info.error:
    info?.configured?info.model+' · Up to 3 statements. Requires agreement and an exact supporting or refuting quote.':
    'Set '+name.toUpperCase()+'_API_KEY in your local .env file. Never paste keys into a claim.';
}
$('reviewer').onchange=()=>{reviewMode();reset()};
const empty=$('results').innerHTML;
function error(t=''){$('error').textContent=t;$('error').hidden=!t}
function reset(){$('translationPreview').hidden=true;$('consent').checked=false;error();$('results').innerHTML=empty;$('count').textContent=$('text').value.length+' / 4000'}
function view(catalog){
  for(const id of ['studio','history'])$(id).hidden=true;
  for(const id of ['toolsTab','historyTab'])$(id).classList.remove('active');
  $('compare').hidden=true;$('compareTab').classList.remove('active');
  $('catalog').hidden=!catalog;$('work').hidden=catalog;
  $('workspace').classList.toggle('active',!catalog);$('library').classList.toggle('active',catalog);
}
$('workspace').onclick=()=>view(false);$('library').onclick=()=>view(true);
function link(e){return /^https:\/\//i.test(e.url||'')?'<a href="'+esc(e.url)+'" target="_blank" rel="noreferrer">'+esc(e.source)+'</a>':esc(e.source)}
function filter(){
  const key=$('search').value.toLowerCase();
  $('sources').innerHTML=sources.filter(e=>[e.source,e.subject,e.text].join(' ').toLowerCase().includes(key)).map(e=>
    '<article class="source"><div class="line"><h2>'+esc(e.subject)+'</h2>'+link(e)+'</div><p>'+esc(e.text)+'</p><button data-id="'+esc(e.id)+'">Use saved page &rsaquo;</button></article>').join('')||'No reference found.';
}
$('search').oninput=filter;
$('sources').onclick=e=>{
  const found=sources.find(s=>s.id===e.target.dataset.id);
  if(!found)return;
  $('mode').value='snapshot';$('page').value=found.url;mode();view(false);$('text').focus();
};
function mode(){
  const m=$('mode').value;
  $('evidenceField').hidden=!['bundle','passage'].includes(m);
  $('url').hidden=!['wikipedia','passage'].includes(m);$('url').disabled=$('url').hidden;
  $('url').required=m==='wikipedia';
  $('url').placeholder=m==='passage'?'Optional HTTPS citation':'https://en.wikipedia.org/wiki/Mars';
  $('page').hidden=m!=='snapshot';$('passage').hidden=m!=='passage';
  $('bundle').hidden=m!=='bundle';
  for(const el of $('bundle').querySelectorAll('input,textarea,select'))el.disabled=m!=='bundle';
  $('scope').textContent={
    bundle:'Add up to six passages. Citation links and publication dates are supplied by you and are not verified automatically.',
    discover:'Up to 3 statements. Sends keywords to Wikipedia and reads recent fact-check feeds. Online results can change.',
    library:sources.length+' saved passages on geography, science and selected public documents. Use your own source for other news.',
    snapshot:'Search only this page’s saved passages. No live requests.',
    passage:'One excerpt per line, up to six. You are responsible for source quality. Links are for citation only.',
    wikipedia:'Online lookup sends only the article title to Wikipedia. Checks the introduction, not the entire page.'
  }[m];reset();
}
$('mode').onchange=mode;
for(const id of ['url','page','text','passage','strict','entries']) $(id).oninput=reset;
function clean(){removePhoto();$('description').hidden=true;image=null;inputUrl="";$("linkPanel").hidden=true;$('file').value='';$('ocr').textContent='Read text from a PNG or JPEG. This does not authenticate the image.'}
$('clear').onclick=()=>{clean();$('text').value='';setAuto();$('text').focus()};
$('sample').onclick=()=>{clean();setAuto();$('engine').value='minilm';engineMode();$('reviewer').value='local';reviewMode();$('strict').checked=false;$('mode').value='library';$('text').value='Mars has two moons.\nMars has rings.\nThe city council approved a new metro line yesterday.';mode();$('verify').requestSubmit()};
async function api(url,opt){
  const res=await fetch(url,opt);const body=await res.json();
  if(!res.ok)throw Error(typeof body.detail==='string'?body.detail:'Check the input length and source fields.');
  return body;
}
function busy(on){for(const el of $('verify').elements)el.disabled=on;$('url').disabled=on||$('url').hidden;$('sample').disabled=on;$('library').disabled=on;
for(const el of $('bundle').querySelectorAll('input,textarea,select'))el.disabled=on||$('bundle').hidden;}
$('file').onchange=async()=>{
  const file=$('file').files[0];if(!file)return;
  clean();reset();if(file.size>5242880)return error('Maximum file size is 5 MiB.');
  const fd=new FormData();fd.append('file',file);fd.append('language',$('language').value);
  $('ocr').textContent='Reading text locally…';busy(true);
  try{const r=await api('/api/ocr',{method:'POST',body:fd});image=r.info;$('text').value=r.text;scheduleDetection();
    $('ocr').textContent=image+'. Check the transcription before verifying. Image authenticity is unknown.';reset()
  }catch(e){clean();error(e.message)}finally{busy(false)}
};
function tracks(e){
  return Object.entries(e.scores).map(([k,v])=>'<div class="track"><span>'+esc(k)+'</span><div><i style="width:'+pct(v)+'"></i></div><small>'+pct(v)+'</small></div>').join('');
}
function card(c,i){
  const s=c.screening;
  const second=c.review?'<div class="review"><b>'+esc(data.reviewer)+' · '+esc(c.review.status)+'</b><p>'+esc(c.review.model)+' · Local verdict: '+esc(c.local_verdict)+'</p>'+(c.review.quote?'<p>'+esc(c.review.id)+' · “'+esc(c.review.quote)+'”</p>':'')+'</div>':'';
  const ev=c.evidence.map(e=>'<div class="passage"><small>'+esc(e.id)+'</small>'+(e.original_text?'<p dir="auto">'+esc(e.original_text)+'</p>':'')+'<blockquote>'+esc(e.text)+'</blockquote><div class="line meta">'+link(e)+'<b class="badge '+e.stance+'">'+e.stance+'</b><span>'+esc(e.date||e.revision||'')+'</span></div><p class="diagnosis">'+esc(e.explanation)+(e.duplicate_source?' Similar wording excluded from the domain count.':'')+'</p></div>').join('');
  const metrics=c.evidence.map(e=>'<p><b>'+esc(e.id)+'</b> · Term match '+pct(e.relevance)+' · Cosine '+e.similarity+' · MiniLM threshold '+pct(e.threshold)+'</p>'+tracks(e)+(e.deberta_scores?'<p>DeBERTa · threshold 80%</p>'+tracks({scores:e.deberta_scores}):'')).join('');
  const graph=c.evidence.map(e=>'<div class="graph"><span>'+esc(e.source)+'</span>&rsaquo;<span>'+esc(e.id)+'</span><b>'+e.stance+' &rsaquo;</b><span>'+c.id+'</span>&rsaquo;<span class="'+c.verdict+'">'+c.verdict+'</span></div>').join('');
  const leads=c.related.length?'<details open><summary>Related fact checks · reading only</summary>'+c.related.map(a=>'<p>'+link(a)+' '+esc(a.date)+'<br>'+esc(a.title)+'</p>').join('')+'</details>':'';
  return '<article class="card"><div class="line"><span class="tag">CLAIM '+String(i+1).padStart(2,'0')+'</span><b class="badge '+c.verdict+'">'+c.verdict+'</b></div><h3>'+esc(c.claim)+'</h3><p>'+esc(c.reason)+'</p><div class="review"><b>Evidence · '+esc(c.evidence_basis)+'</b><p>'+esc(c.domains.join(', ')||'No corroborating domain')+' · '+c.directional_count+' directional passages</p><p>Domains are a proxy for independence. Check authorship and dates.</p></div>'+second+ev+leads+
    (ev?'<details><summary>Evidence graph &amp; inference scores</summary>'+graph+metrics+'<p>Model scores measure the relationship between two texts. They do not measure the probability a claim is true.</p></details>':'')+
    '<details><summary>Text screening · independent model</summary><p>'+(s.features?'Lower-label score <b>'+pct(s.lower_score)+'</b> from '+s.features+' learned features. Most influential terms: '+s.terms.map(t=>esc(t[0])).join(', ')+'.':'No known terms.')+'</p><p>The LIAR model groups pants-fire, false and barely-true together. It was trained on US political statements. This score does not affect the verdict.</p></details></article>';
}
function render(r){
  const telemetry=r.telemetry.requests.length?'<details class="requests"><summary>Source lookup · '+r.telemetry.requests.length+' requests</summary>'+r.telemetry.requests.map(x=>'<p>'+esc(x.provider)+' / '+esc(x.status)+' / '+x.items+' results</p>').join('')+'<p>Query terms: '+esc(r.telemetry.queries.join(' | ')||'Direct URL')+'</p></details>':'';
  const total='<div class="stats">'+['Supported','Refuted','Uncertain'].map(t=>'<div class="'+t+'"><strong>'+r.summary[t]+'</strong>'+t+'</div>').join('')+'<div><strong>'+Math.round(100*r.summary.coverage)+'%</strong>Decided</div></div>';
  data=r;
  $('results').innerHTML='<div class="line"><h2>Results <small> / '+r.claims.length+'</small></h2><div><button id="csv">CSV</button> &nbsp; <button id="export">Save JSON</button> &nbsp; <button id="print">Print / PDF</button> &nbsp; <button id="saveReport">Save</button></div></div><p style="margin-bottom:12px">'+esc(r.mode)+' · '+esc(r.engine)+(r.strict?' · Two domains required':'')+' · '+r.external_requests+' external requests · '+Math.round(r.elapsed_ms)+' ms</p>'+total+contextPanels(r)+telemetry+(r.input_url?'<p class="origin">Imported from '+esc(r.input_url)+'</p>':'')+r.claims.map(card).join('');
  $('export').onclick=()=>{const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}));a.download='ClaimTrace-results.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),3000)};
  $('saveReport').onclick=()=>saveReport(r);
  $('print').onclick=()=>window.print();
  $('csv').onclick=()=>saveCSV(r);
}
$('verify').onsubmit=async ev=>{
  ev.preventDefault();error();busy(true);
  $('results').innerHTML='<div class="empty"><h2>Checking sources…</h2><p>The first request loads the local model.</p></div>';
  const m=$('mode').value;
  try{
    if(!await detectNow())throw Error('The claim changed. Check it again.');
    const payload=JSON.stringify({
    language:$('language').value,evidence_language:$('evidenceField').hidden?'eng_Latn':$('evidenceLanguage').value,
    engine:$('engine').value,reviewer:$('reviewer').value,cloud_consent:$('consent').checked,text:$('text').value,mode:m,strict:$('strict').checked,references:m==='bundle'?readRefs():[],passage:m==='passage'?$('passage').value:'',image_info:image,input_url:inputUrl,
    url:m==='snapshot'?$('page').value:['passage','wikipedia'].includes(m)?$('url').value:''});
    if($('photo').files.length){
      const fd=new FormData();
      fd.append('file',$('photo').files[0]);fd.append('payload',payload);
      fd.append('alternative',$('alternative').value);
      render(await api('/api/multimodal',{method:'POST',body:fd}));
    }else{
      render(await api('/api/verify',{method:'POST',headers:{'Content-Type':'application/json'},body:payload}));
    }
    if(innerWidth<790)$('results').scrollIntoView({behavior:'smooth'});
  }catch(e){$('results').innerHTML=empty;error(e.message)}finally{$('consent').checked=false;busy(false)}
};
(async()=>{
  try{
    const status=await api('/api/health');await loadLanguages();extended=status.extended;engineMode();reviewers=status.reviewers;reviewMode();sources=await api('/api/sources');
    $('health').textContent=status.weights?'●  Local engine':'Model missing';
    if(!status.ocr)$('ocr').textContent='Image input requires Tesseract OCR. Text verification is available.';
    const pages=[...new Map(sources.map(e=>[e.url,e])).values()];
    $('page').innerHTML=pages.map(e=>'<option value="'+esc(e.url)+'">'+esc(e.origin==='geography'?'Countries / capital directory':e.source+' / '+e.subject)+'</option>').join('');
    mode();filter();
  }catch(e){error(e.message);$('health').textContent='Connection error'}
})();

$('showLink').onclick=()=>{$('linkPanel').hidden=!$('linkPanel').hidden;if(!$('linkPanel').hidden)$('article').focus()};
$('loadLink').onclick=async()=>{
  const url=$('article').value.trim();
  if(!url)return error('Enter a page URL.');
  busy(true);error();$('loadLink').textContent='Reading…';
  try{
    const r=await api('/api/import',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({url})});
    clean();inputUrl=url;
    if(r.description && r.description!==r.text){$('description').hidden=false;$('description').onclick=()=>{$('text').value=r.description;scheduleDetection();$('description').hidden=true;reset()}}$('text').value=r.text;scheduleDetection();$('mode').value='library';mode();
    $('ocr').textContent=r.origin+' · '+r.external_requests+' external requests for import. Review the wording. The original URL is excluded from evidence.';
  }catch(e){error(e.message)}finally{busy(false);$('loadLink').textContent='Load claim from URL'}
};
function readRefs(){
  return [...document.querySelectorAll('.ref')].map(el=>({
    text:el.querySelector('textarea').value.trim(),url:el.querySelector('input[type=url]').value.trim(),
    language:el.querySelector('select').value||null,
    date:el.querySelector('input[type=date]').value
  })).filter(x=>x.text);
}
function populateSource(select){
  select.replaceChildren(new Option('Use evidence language',''));
  for(const group of $('evidenceLanguage').children)select.append(group.cloneNode(true));
  select.value='';
}
function addReference(){
  const item=document.createElement('div');
  item.className='ref';
  item.innerHTML='<div class="line"><b>Source excerpt</b><button type="button">Remove</button></div><select aria-label="Source language"></select><textarea dir="auto" maxlength="1000" aria-label="Reference text" rows="3" placeholder="One independent passage…"></textarea><input type="url" aria-label="Reference URL" placeholder="Citation URL (https://…)"><label>Published <input type="date" aria-label="Publication date"></label>';
  populateSource(item.querySelector('select'));
  item.querySelector('button').onclick=()=>{item.remove();$('addRef').disabled=false;reset()};
  $('entries').append(item);
  $('addRef').disabled=$('entries').childElementCount>=6;
  reset();
}
$('addRef').onclick=()=>{if($('entries').childElementCount<6)addReference()};
addReference();addReference();
$('txtFile').onchange=async()=>{
  const file=$('txtFile').files[0];$('txtFile').value='';if(!file)return;
  if(file.size>16000)return error('Use a short UTF-8 file with up to eight claims.');
  const text=await file.text();if(text.length>4000)return error('The file exceeds 4,000 characters.');
  clean();$('text').value=text;reset();scheduleDetection();
};
function saveCSV(r){
  const rows=[['Claim','Verdict','Why','Cited domains','Passage','Relation','Reference','Note','Reviewer','Review status','Quote','Engine','Evidence basis','Claim language','Original input','Original evidence','Caption cosine','Alternative cosine','Evidence language','Alternative caption']];
  for(const [i,c] of r.claims.entries())for(const e of c.evidence.length?c.evidence:[{}])
    rows.push([c.claim,c.verdict,c.reason,c.domains.join(' '),e.text,e.stance,e.url,e.explanation,r.reviewer,c.review?.status,c.review?.quote,r.engine,c.evidence_basis,r.translation.language,r.translation.claims[i]?.original??c.claim,e.original_text,r.visual?.captions[0]?.cosine,r.visual?.captions[1]?.cosine,r.translation.passages.find(p=>p.id===e.id)?.language??(e.original_text?r.translation.evidence_language:'eng_Latn'),r.visual?.captions[1]?.original]);
  const quoteCell=value=>{
    let s=String(value??'');
    if(/^\s*[=+\-@]/.test(s)) s="'"+s;
    return '"'+s.replaceAll('"','""')+'"';
  };
  const a=document.createElement('a');
  a.href=URL.createObjectURL(new Blob(['\ufeff'+rows.map(row=>row.map(quoteCell).join(',')).join('\r\n')],{type:'text/csv;charset=utf-8'}));
  a.download='ClaimTrace-evidence.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),3000);
}
$('compareTab').onclick=()=>{
  view(false);$('work').hidden=true;$('compare').hidden=false;
  $('compareTab').classList.add('active');$('workspace').classList.remove('active');
};
for(const [id,preview] of [['first','leftPreview'],['second','rightPreview']]){
  $(id).onchange=()=>{
    $('imageStats').textContent='';const img=$(preview),file=$(id).files[0];
    if(img.src)URL.revokeObjectURL(img.src);img.hidden=true;
    if(!file)return;
    if(file.size>5242880){$(id).value='';$('imageStats').textContent='Please use a file up to 5 MiB.';return}
    img.src=URL.createObjectURL(file);img.hidden=false;
  };
}
$('imageForm').onsubmit=async ev=>{
  ev.preventDefault();const fd=new FormData();
  for(const name of ['first','second'])fd.append(name,$(name).files[0]);
  $('compareRun').disabled=true;
  try{
    const r=await api('/api/compare',{method:'POST',body:fd});
    $('imageStats').innerHTML='<h2>'+(r.identical_bytes?'Identical files':'Different files')+'</h2><p>Perceptual distance: '+r.distance+' of '+r.bits+' bits differ.</p><div class="pair">'+[r.first,r.second].map(f=>'<p>'+esc(f.format)+' · '+f.width+' × '+f.height+' · EXIF '+(f.exif?'present':'absent')+'</p>').join('')+'</div><p class="hint">'+(r.low_detail?'Low detail detected. ':'')+esc(r.notice)+'</p>';
  }catch(e){$('imageStats').textContent=e.message}finally{$('compareRun').disabled=false}
};
