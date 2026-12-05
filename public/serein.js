const el = id => document.getElementById(id);
let profile, token = '', photo = '', stream, busy = false;
const demo = window.sereinDemo;
let demoPhoto = false;
if (demo) {
  el('class-demo').hidden = false;
  for (const id of ['chat-modes','camera-btn','photo-consent']) el(id).hidden = true;
  el('welcome').querySelector('.suggestions').hidden = true;
}

function safeLink(value) {
  try { const url = new URL(value); return url.protocol === 'https:' ? url.href : ''; }
  catch { return ''; }
}
function appendText(parent, value) {
  const pattern = /\[([^\]\n]+)\]\((https:\/\/[^\s)]+)\)|\*\*([^*]+)\*\*/g;
  let end = 0;
  for (const match of value.matchAll(pattern)) {
    parent.append(document.createTextNode(value.slice(end, match.index)));
    const href = match[2] && safeLink(match[2]);
    const node = document.createElement(href ? 'a' : 'strong');
    node.textContent = match[1] || match[3];
    if (href) { node.href = href; node.target = '_blank'; node.rel = 'noopener noreferrer'; }
    parent.append(node);
    end = match.index + match[0].length;
  }
  parent.append(document.createTextNode(value.slice(end)));
}
function bubble(role, value, sources = []) {
  const line = document.createElement('article');
  line.className = 'message ' + role;
  const byline = document.createElement('small');
  byline.textContent = role === 'user' ? 'You' : 'Serein';
  line.append(byline);
  appendText(line, value);
  if (sources.length) {
    const box = document.createElement('details');
    const title = document.createElement('summary');
    title.textContent = 'Sources';
    box.append(title);
    for (const [index,source] of sources.entries()) {
      const href = safeLink(source.url);
      if (!href) continue;
      const link = document.createElement('a');
      link.href = href;
      link.textContent = '[' + (index+1) + '] ' + source.title;
      link.target = '_blank';
      link.rel = 'noopener noreferrer';
      box.append(link);
    }
    line.append(box);
  }
  el('messages').append(line);
  return line;
}
let confirmed = '', generation = 0;
const labelMode = () => el('purpose').value === 'label';
function invalidateLabel() {
  confirmed = '';
  el('label-status').textContent = 'Review the text before confirming.';
}
function clearLabel() {
  el('ingredients').value = '';
  invalidateLabel();
}
el('purpose').onchange = () => {
  resetPhoto();
  clearLabel();
  el('label-panel').hidden = !labelMode();
  el('permission').textContent = labelMode() ? 'Allow Gemini to transcribe this label' : 'Allow Gemini to review this face photo';
  el('prompt').placeholder = labelMode() ? 'Ask about one ingredient, e.g. Does it contain glycerin?' : 'Ask about a product, concern or price…';
  el('notice').textContent = '';
};
el('ingredients').oninput = invalidateLabel;
el('confirm-label').onclick = () => {
  confirmed = el('ingredients').value.trim();
  el('label-status').textContent = confirmed ? 'Confirmed. Ask about one ingredient.' : 'Paste or transcribe the label first.';
};
function resetPhoto() {
  generation++;
  demoPhoto = false;
  photo = '';
  el('preview').removeAttribute('src');
  el('attachment').hidden = true;
  el('upload').value = '';
  el('consent').checked = false;
}
function processPhoto(source, width, height) {
  resetPhoto();
  if (labelMode()) clearLabel();
  const canvas = document.createElement('canvas');
  const scale = Math.min(1, 960 / Math.max(width,height));
  canvas.width = Math.round(width * scale);
  canvas.height = Math.round(height * scale);
  canvas.getContext('2d').drawImage(source,0,0,canvas.width,canvas.height);
  const preview = canvas.toDataURL('image/jpeg',.83);
  photo = preview.split(',')[1];
  if (photo.length > 900000 || Math.min(width,height)<32) {
    resetPhoto();
    el('notice').textContent = 'Choose a clearer or smaller photo.';
    return;
  }
  el('preview').src = preview;
  el('attachment').hidden = false;
  el('notice').textContent = '';
}
el('profile').addEventListener('submit', event => {
  event.preventDefault();
  profile = Object.fromEntries(new FormData(event.target));
  el('greeting').textContent = profile.name.trim() ? 'Hi, ' + profile.name.trim() + '.' : 'Hi there.';
  el('intro').hidden = true;
  el('chat').hidden = false;
  el('new').hidden = false;
  el('prompt').focus();
});
el('new').onclick = () => {
  if (busy) return;
  token = '';
  demo?.reset();
  el('purpose').value = 'chat';
  el('purpose').onchange();
  resetPhoto();
  el('messages').replaceChildren();
  el('welcome').hidden = false;
  el('notice').textContent = '';
  el('prompt').value = '';
  el('prompt').focus();
};
el('upload-btn').onclick = () => el('upload').click();
el('upload').onchange = async event => {
  const file = event.target.files[0];
  if (!file) return;
  resetPhoto();
  const version = generation;
  try {
    if (!['image/jpeg','image/png','image/webp'].includes(file.type) || file.size > 5e6) throw new Error();
    if (demo) {
      const matched = await demo.matches(file);
      if (generation !== version) return;
      if (!matched) {
        el('notice').textContent = 'Choose the original classroom acne.jpeg. This demo uses that exact file.';
        return;
      }
    }
    const image = await createImageBitmap(file);
    try {
      if (generation === version) {
        processPhoto(image,image.width,image.height);
        demoPhoto = !!(demo && photo);
      }
    } finally { image.close(); }
  } catch { el('notice').textContent = 'Choose a JPEG, PNG or WebP under 5 MB.'; }
};
el('remove').onclick = resetPhoto;
function stopCamera() {
  if (stream) stream.getTracks().forEach(track => track.stop());
  stream = undefined;
  el('viewfinder').srcObject = null;
}
el('camera-btn').onclick = async () => {
  try {
    stream = await navigator.mediaDevices.getUserMedia({video:{facingMode:labelMode()?'environment':'user'},audio:false});
    el('viewfinder').srcObject = stream;
    el('camera').showModal();
  } catch { stopCamera(); el('notice').textContent = 'Camera unavailable. You can attach a photo instead.'; }
};
el('camera').addEventListener('close',stopCamera);
el('close-camera').onclick = () => el('camera').close();
el('capture').onclick = () => {
  const video = el('viewfinder');
  if (!video.videoWidth) return;
  processPhoto(video,video.videoWidth,video.videoHeight);
  el('camera').close();
};
document.querySelectorAll('[data-prompt]').forEach(button => {
  button.onclick = () => {el('prompt').value=button.dataset.prompt;el('prompt').focus();};
});
el('prompt').addEventListener('keydown',event => {
  if (event.key==='Enter' && !event.shiftKey && !event.isComposing) {
    event.preventDefault();
    el('composer').requestSubmit();
  }
});
el('composer').onsubmit = async event => {
  event.preventDefault();
  const message = el('prompt').value.trim();
  if ((!message && !photo) || busy) return;
  const label = labelMode(), review = el('consent').checked && !!photo;
  const notice = el('notice'), input = el('prompt');
  if (label && photo && !review) {
    notice.textContent = 'Allow transcription or remove the photo and paste the ingredients.';
    return;
  }
  if (label && !photo && !confirmed) {
    notice.textContent = 'Review and confirm the ingredient list first.';
    return;
  }
  if (label && photo && message) {
    notice.textContent = 'Send the label without a question first, then check its text.';
    return;
  }
  // Unreviewed face images stay on the device. Only a shopping intent is sent.
  const hadLocalPhoto = !!photo && !review;
  const body = {message:message || (review ? '' : 'Help me choose a skincare product'),
    localPhoto:hadLocalPhoto, photo:review ? photo : '', review, profile:{age:profile.age}, token,
    mode:label ? (photo ? 'transcribe' : 'ingredient') : 'chat',
    ingredients:label && !photo ? confirmed : ''};
  const hadPhoto = !!photo;
  const matchedDemoPhoto = demoPhoto;
  busy = true;
  const controls = ['send','new','purpose','ingredients','confirm-label','upload-btn','camera-btn'];
  controls.forEach(id=>el(id).disabled=true);
  el('welcome').hidden = true;
  notice.textContent = '';
  input.value = '';
  resetPhoto();
  input.focus();
  const pending = bubble('user', (message || (label ? 'Product label' : 'Help me choose a product')) +
    (hadPhoto ? (review ? '\nPhoto attached' : '\nPhoto stayed on this device') : ''));
  const status = demo ? (matchedDemoPhoto ? 'Loading demo scenario…' : 'Checking your demo answers…') :
    (body.mode === 'transcribe' ? 'Reading the product label…' :
      body.mode === 'ingredient' ? 'Checking the confirmed ingredients…' :
      body.photo ? 'Reviewing the photo…' : 'Checking sources…');
  const waiting = bubble('assistant',status);
  waiting.classList.add('working');
  waiting.setAttribute('role','status');
  waiting.scrollIntoView({block:'end'});
  const controller = new AbortController();
  const timer = setTimeout(()=>controller.abort(),45000);
  try {
    let reply;
    if (demo) {
      await new Promise(resolve=>setTimeout(resolve,450));
      reply = demo.advance(message,matchedDemoPhoto);
    } else {
      const response = await fetch('/api/chat',{method:'POST',headers:{'Content-Type':'application/json'},
        body:JSON.stringify(body),signal:controller.signal});
      if (!response.ok) throw new Error(String(response.status));
      reply = await response.json();
      token = reply.token;
    }
    if (body.mode === 'transcribe') {
      el('ingredients').value = reply.transcription || '';
      invalidateLabel();
    }
    bubble('assistant',reply.text,reply.sources).scrollIntoView({block:'end'});
  } catch (error) {
    const reason = error.name === 'AbortError' ? 'Request timed out.' :
      ({400:'Check the message or image.',413:'Image too large.',429:'Request limit reached.',503:'Service temporarily unavailable.'}[error.message] || 'Connection failed.');
    if (!input.value && message) input.value = message;
    notice.textContent = reason + (hadPhoto ? ' Reattach the photo to retry.' : ' Review your draft and try again.');
    const failed = document.createElement('small');
    failed.textContent = 'Failed · ' + reason;
    pending.append(failed);
    if (message) {
      const edit = document.createElement('button');
      edit.type='button'; edit.textContent='Restore text';
      edit.onclick=()=>{
        if (input.value && input.value!==message) {
          notice.textContent='Save or clear your current draft first.';
          return;
        }
        input.value=message; input.focus();
      };
      pending.append(edit);
    }
  } finally {
    clearTimeout(timer);
    waiting.remove();
    busy = false;
    controls.forEach(id=>el(id).disabled=false);
  }
};
window.addEventListener('pagehide',stopCamera);
