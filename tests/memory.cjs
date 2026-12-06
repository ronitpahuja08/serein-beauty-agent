const assert=require('node:assert/strict'), vm=require('node:vm'), fs=require('node:fs');
const items=new Map();
const storage={getItem:k=>items.get(k)??null,setItem:(k,v)=>items.set(k,v),removeItem:k=>items.delete(k)};
function boot() {
  const nodes={};
  function node(){return {hidden:false,value:'',textContent:'',children:[],checked:false,
    focus(){},scrollIntoView(){},classList:{add(){}},setAttribute(){},removeAttribute(){},
    addEventListener(k,f){this[k]=f},append(...v){this.children.push(...v)},replaceChildren(){this.children=[]},
    remove(){},reset(){},requestSubmit(){return this.onsubmit({preventDefault(){}})}};}
  const el=id=>nodes[id]??=node();
  el('chat').hidden=true; el('intro').hidden=false; el('label-panel').hidden=true;
  const window={localStorage:storage,addEventListener(){}};
  const context=vm.createContext({window,document:{getElementById:el,createElement:node,
    createTextNode:x=>x,querySelectorAll:()=>[]},URL,AbortController,setTimeout,clearTimeout,
    FormData:class{*[Symbol.iterator](){yield ['name','Maya'];yield ['age','22']}},
    navigator:{},fetch:async (_url,request)=>({ok:true,json:async()=>({token:'signed-context',
      text:'Your name is Maya.',sources:[{title:'Guide',url:'https://example.org/guide',text:'Source'}]})})});
  vm.runInContext(fs.readFileSync('public/memory.js','utf8'),context);
  vm.runInContext(fs.readFileSync('public/serein.js','utf8'),context);
  return {el,memory:window.sereinMemory};
}
(async()=>{
  let a=boot(); a.el('profile').submit({preventDefault(){}});
  a.el('prompt').value='What is my name?'; await a.el('composer').requestSubmit();
  assert.equal(a.memory.load().token,'signed-context');
  assert.equal(a.memory.load().messages.length,2);
  a.el('prompt').value='my next question';a.el('prompt').input();
  let b=boot();
  assert.equal(b.el('chat').hidden,false);assert.equal(b.el('intro').hidden,true);
  assert.equal(b.el('personal-greeting').textContent,'Hi, Maya.');
  assert.equal(b.el('messages').children.length,2);
  assert.equal(b.el('prompt').value,'my next question');
  assert.equal(b.memory.load().token,'signed-context');
  b.el('new').onclick();
  let c=boot();assert.equal(c.memory.load().messages.length,0);assert.equal(c.memory.load().profile.name,'Maya');
  c.el('forget').onclick();let d=boot();assert.equal(d.memory.load(),null);assert.equal(d.el('chat').hidden,true);
  d.memory.save({profile:{name:'Maya',age:'22'},token:'x',messages:[],photo:'DO NOT STORE',ingredients:'DO NOT STORE'});
  assert.ok(![...items.values()][0].includes('DO NOT STORE'));
  const raw=JSON.parse([...items.values()][0]);raw.expiresAt=1;storage.setItem('serein.memory.v1',JSON.stringify(raw));
  assert.equal(boot().memory.load(),null);
  storage.setItem('serein.memory.v1','broken json');assert.equal(boot().memory.load(),null);
  storage.setItem=()=>{throw new Error('Quota exceeded')};
  assert.equal(boot().memory.save({profile:{name:'Maya',age:'22'},messages:[]}),false);
  console.log('PASS reload restores profile, transcript, sources, draft and signed context; new chat, clear, expiry, corrupt storage and privacy');
})();
