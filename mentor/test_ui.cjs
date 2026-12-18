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
for (const lang of ['fa','en']){
 for (const hours of [1,2,3]){
  click({hours:String(hours)});
  const cost=(369*hours).toLocaleString(lang);
  assert(elements.panel.innerHTML.includes(lang==='fa'?cost+' دلار':'$'+cost));
  assert(elements.panel.innerHTML.includes(lang==='fa'?'رایگان':'is free'));
  elements.help.onclick();
  assert(elements.panel.innerHTML.includes(lang==='fa'?'پیش از رزرو':'before booking'));
  elements.reset.onclick();
  assert(elements.panel.innerHTML.includes('data-hours="1" aria-pressed="true"'));
  console.log(lang,hours,cost,'PASS');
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
for(const [lead,program] of [['گک پانی','هوش مصنوعی آلفا'],['Gec Pani','Alpha AI']]){
 for(const i of [-1,0,1,2]){
  if(i>=0) click({i:String(i)});
  assert(elements.panel.innerHTML.includes(lead));
  elements.help.onclick();
  const draft=elements.panel.innerHTML.split('<pre dir="auto">')[1].split('</pre>')[0];
  assert(draft.includes(lead)&&draft.includes(program));
  elements.reset.onclick();
 }
 elements.lang.onclick();
 console.log(lead,'4 drafts PASS');
}
