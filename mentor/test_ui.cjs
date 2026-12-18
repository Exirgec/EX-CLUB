// Offline logic tests with a minimal DOM stub. Run node mentor/test_ui.cjs.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const js=fs.readFileSync(__dirname+'/index.html','utf8').split('<script>')[1].split('</script>')[0];
const elements={},document={documentElement:{},getElementById:id=>elements[id]??={},querySelector:()=>({scrollIntoView(){}})};
vm.runInNewContext(js,{document});
const click=dataset=>elements.panel.onclick({target:{closest:()=>({dataset})}});
for(const lang of ['fa','en']){
 assert.equal(document.documentElement.lang,lang);
 for(const [i,correct] of [1,0,1].entries()){
  click({i:String(i)});
  click({a:String(1-correct)});
  assert(!elements.panel.innerHTML.includes('<code>'));
  elements.help.onclick();
  assert(elements.panel.innerHTML.includes('Practice'));
  click({a:String(correct)});
  assert(elements.panel.innerHTML.includes('python3 -m mentor.demo '+['crm','erp','skills'][i]));
  elements.reset.onclick();
  assert(!elements.panel.innerHTML.includes('<pre'));
  console.log(lang,i,'PASS');
 }
 elements.lang.onclick();
}
for(const [name,questions] of [['پژوهشکدهٔ اکسیر',['پیگیری‌های مشتری','سند نامتوازن','بررسی تغییر فایل‌ها']],['EXIR Research Institute',['follow-ups','unbalanced entries','staff time']]]){
 for(const [i,question] of questions.entries()){
  click({i:String(i)});
  assert(elements.panel.innerHTML.includes(name));
  assert(elements.panel.innerHTML.includes(question));
  elements.reset.onclick();
 }
 elements.lang.onclick();
 console.log(name,'3 cases PASS');
}
for(const [lead,program] of [['گک پانی','مسئول بخش منتورینگ اکس‌کلاب'],['Gec Pani','Head of Mentoring, EX CLUB']]){
 for(const i of [-1,0,1,2]){
  if(i>=0) click({i:String(i)});
  assert(elements.panel.innerHTML.includes(lead));
  assert(elements.panel.innerHTML.includes('href="https://exir.fun/exmentor"'));
  const text=elements.panel.innerHTML.replace(/<[^>]+>/g,'');
  assert(text.includes(document.documentElement.lang==='fa'?'جهت منتوریگ Exir.fun/exmentor مرتبط شوید':'For mentoring, contact us at Exir.fun/exmentor'));
  elements.help.onclick();
  const draft=elements.panel.innerHTML.split('<pre dir="auto">')[1].split('</pre>')[0];
  assert(draft.includes(lead)&&draft.includes(program));
  elements.reset.onclick();
 }
 elements.lang.onclick();
 console.log(lead,'4 drafts PASS');
}

for(const [lang,live,physical,offline] of [['fa','حضور زنده و آنلاین در باشگاه','فقط برای مدیران انسانی شرکت یا بخش فرانچایز تولید','هنوز متصل نیستند'],['en','Live online club participation','limited to human company managers or the production franchise division','not connected yet']]){
 assert.equal(document.documentElement.lang,lang);
 for(const i of [-1,0,1,2]){
  if(i>=0)click({i:String(i)});
  assert(elements.panel.innerHTML.includes(live));
  assert(elements.panel.innerHTML.includes(physical));
  assert(elements.panel.innerHTML.includes(offline));
  elements.reset.onclick();
 }
 elements.lang.onclick();
 console.log(lang,'online policy 4 cases PASS');
}
