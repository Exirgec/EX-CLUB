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
