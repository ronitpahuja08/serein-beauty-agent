// Run the shipped script against a deferred transport. No browser or API keys required.
const vm = require('node:vm'), assert = require('node:assert/strict');
const nodes = {}, calls = [];
function element() {
  return {value:'',textContent:'',children:[],checked:false,focus(){},scrollIntoView(){},classList:{add(){}},setAttribute(){},
    addEventListener(k,f){this[k]=f}, append(...v){this.children.push(...v)}, remove(){},
    removeAttribute(){}, replaceChildren(){this.children=[]},requestSubmit(){return this.onsubmit({preventDefault(){}})}};
}
const el=id=>nodes[id]??=element();
const document={getElementById:el,createElement:element,createTextNode:v=>v,querySelectorAll:()=>[]};
vm.runInNewContext(require('fs').readFileSync('public/serein.js','utf8'),{
 window:{addEventListener(){}},document,URL,AbortController,setTimeout,clearTimeout,FormData:class { *[Symbol.iterator](){yield ['name','']; yield ['age','']} },
 fetch:(url,o)=>new Promise(resolve=>calls.push({resolve,body:JSON.parse(o.body)}))
});
(async()=>{
 el('profile').submit({preventDefault(){}});
 const draft=el('prompt'),send=()=>el('composer').requestSubmit();
 draft.value='first';
 const pending=send();
 assert.equal(draft.value,'');
 draft.value='keep me'; await send(); assert.equal(calls.length,1);
 calls[0].resolve({ok:true,json:async()=>({token:'abc',text:'ok'})}); await pending;
 assert.equal(draft.value,'keep me');
 const failed=send(); draft.value='another draft';
 calls[1].resolve({ok:false,status:503,json:async()=>({})}); await failed;
 assert.equal(draft.value,'another draft');
 assert.equal(el('send').disabled,false);
 console.log('PASS composer clear, duplicate guard, success and failure draft preservation');
})().catch(e=>{console.error(e);process.exitCode=1});
