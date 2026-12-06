// Run the shipped script against a deferred transport. No browser or API keys required.
const vm = require('node:vm'), assert = require('node:assert/strict');
const nodes = {}, calls = [];
let openCamera;
let stopped = 0;
const profileInput = {name:'',age:''};
function element() {
  return {value:'',textContent:'',children:[],checked:false,focus(){},scrollIntoView(){},classList:{add(){}},setAttribute(){},
    showModal(){this.open=true},close(){this.open=false; this.onclose?.()}, 
    addEventListener(k,f){this[k==='close'?'onclose':k]=f}, append(...v){this.children.push(...v)}, remove(){},
    removeAttribute(){}, replaceChildren(){this.children=[]},requestSubmit(){return this.onsubmit({preventDefault(){}})}};
}
const el=id=>nodes[id]??=element();
el('label-panel').hidden=true;
const document={getElementById:el,createElement:tag=>tag==='canvas' ? {
  getContext:()=>({drawImage(){}}),toDataURL:()=> 'data:image/jpeg;base64,cGhvdG8='
}:element(),createTextNode:v=>v,querySelectorAll:()=>[]};
vm.runInNewContext(require('fs').readFileSync('public/serein.js','utf8'),{
 window:{addEventListener(){}},document,
 createImageBitmap: async file => {
   if (file.bad) throw new Error('bad file');
   return {width:100,height:100,close(){}};
 },
 navigator:{mediaDevices:{getUserMedia:()=>new Promise((resolve,reject)=>openCamera={resolve,reject})}},
 URL,AbortController,setTimeout,clearTimeout,FormData:class { *[Symbol.iterator](){yield ['name',profileInput.name]; yield ['age',profileInput.age]} },
 fetch:(url,o)=>new Promise(resolve=>calls.push({resolve,body:JSON.parse(o.body),signal:o.signal}))
});
(async()=>{
 el('chat').hidden=true;
 el('profile').submit({preventDefault(){}});
 assert.equal(el('chat').hidden,true);
 assert.match(el('profile-error').textContent,/name/);
 profileInput.name='Maya'; profileInput.age='12';
 el('profile').submit({preventDefault(){}});
 assert.equal(el('chat').hidden,true);
 assert.match(el('profile-error').textContent,/13 to 99/);
 profileInput.age='22';
 el('profile').submit({preventDefault(){}});
 assert.equal(el('chat').hidden,false);
 const draft=el('prompt'),send=()=>el('composer').requestSubmit();
 draft.value='first';
 const pending=send();
 assert.equal(draft.value,'');
 assert.equal(calls[0].body.profile.name,'Maya');
 assert.equal(calls[0].body.profile.age,'22');
 draft.value='keep me'; await send(); assert.equal(calls.length,1);
 calls[0].resolve({ok:true,json:async()=>({token:'abc',text:'ok'})}); await pending;
 assert.equal(draft.value,'keep me');
 const failed=send(); draft.value='another draft';
 calls[1].resolve({ok:false,status:503,json:async()=>({})}); await failed;
 assert.equal(draft.value,'another draft');
 assert.equal(el('send').disabled,false);
 const last = () => calls.at(-1);
 const resolve = (call,extra={}) => call.resolve({ok:true,json:async()=>({token:'abc',text:'ok',...extra})});
 const upload = async file => el('upload').onchange({target:{files:[{type:'image/jpeg',size:800,...file}]}});
 draft.value='stale turn';
 const stale=send(), staleCall=last();
 el('new').onclick();
 assert.equal(staleCall.signal.aborted,true);
 draft.value='fresh turn';
 const fresh=send(), freshCall=last();
 resolve(staleCall,{text:'stale response',token:'stale-token'});
 await stale;
 assert.equal(el('send').disabled,true);
 resolve(freshCall);
 await fresh;
 assert.equal(el('send').disabled,false);
 assert.equal(el('messages').children.some(n=>n.children.includes('stale response')),false);

 await upload();
 el('photo-kind').value='face';
 el('photo-kind').onchange();
 el('consent').checked=true;
 await upload();
 assert.equal(el('consent').checked,false);
 draft.value='face photo';
 const noPhotoType = calls.length;
 await send();
 assert.equal(calls.length,noPhotoType);
 assert.match(el('notice').textContent,/Choose whether/);
 el('photo-kind').value='face';
 el('photo-kind').onchange();
 const privateTurn=send(), privateCall=last();
 assert.equal(privateCall.body.photo,'');
 assert.equal(privateCall.body.localPhoto,true);
 assert.equal(privateCall.body.review,false);
 resolve(privateCall);
 await privateTurn;

 let camera=el('camera-btn').onclick();
 openCamera.reject(new Error('Denied'));
 await camera;
 assert.match(el('notice').textContent,/Camera unavailable/);
 camera=el('camera-btn').onclick();
 el('new').onclick();
 openCamera.resolve({getTracks:()=>[{stop(){stopped++}}]});
 await camera;
 assert.equal(stopped,1);
 assert.equal(Boolean(el('camera').open),false);

 draft.value='Check a label';
 const noLabelRequest=calls.length;
 await send();
 assert.equal(calls.length,noLabelRequest);
 assert.equal(el('label-panel').hidden,false);
 await upload();
 assert.equal(el('photo-kind').value,'label');
 draft.value='Does it contain glycerin?';
 const noConsent=calls.length;
 await send();
 assert.equal(calls.length,noConsent);
 el('consent').checked=true;
 const transcribe=send(), labelCall=last();
 assert.equal(labelCall.body.mode,'transcribe');
 assert.equal(labelCall.body.message,'');
 assert.equal(labelCall.body.photo,'cGhvdG8=');
 assert.equal(draft.value,'Does it contain glycerin?');
 resolve(labelCall,{transcription:'Water, [unreadable], Glycerin',ocr_status:'partial'});
 await transcribe;
 el('confirm-label').onclick();
 assert.match(el('label-status').textContent,/Correct/);
 draft.value='Glycerin';
 await send();
 assert.equal(last(),labelCall);
 el('ingredients').value='Water, Glycerin';
 el('ingredients').oninput();
 el('confirm-label').onclick();
 const ask=send(), ingredientCall=last();
 assert.equal(ingredientCall.body.ingredients,'Water, Glycerin');
 assert.equal(ingredientCall.body.mode,'ingredient');
 resolve(ingredientCall,{text:'Glycerin appears [1].',sources:[{title:'Test source',url:'https://example.org'}]});
 await ask;
 const answer=el('messages').children.at(-1);
 const citation=answer.children.find(node=>node && node.textContent==='[1]');
 assert.match(citation.href,/#message-\d+-source-1$/);
 citation.onclick({preventDefault(){}});
 assert.equal(answer.children.at(-1).open,true);
 draft.value='Find a shampoo under ₹500';
 const shopping=send(), shoppingCall=last();
 assert.equal(shoppingCall.body.mode,'chat');
 assert.equal(shoppingCall.body.ingredients,'');
 resolve(shoppingCall);
 await shopping;
 el('close-label').onclick();
 assert.equal(el('label-panel').hidden,true);
 draft.value='Ingredients: Aqua, Glycerin';
 await send();
 assert.equal(last(),shoppingCall);
 assert.equal(el('ingredients').value,'Aqua, Glycerin');
 console.log('PASS composer, recovery, camera races, photo consent, OCR review and citation focus');
})().catch(e=>{console.error(e);process.exitCode=1});
