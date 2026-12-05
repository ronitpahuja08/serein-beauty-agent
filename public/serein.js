const el = id => document.getElementById(id);
let profile, token = '', photo = '', stream, busy = false;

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
    for (const source of sources) {
      const href = safeLink(source.url);
      if (!href) continue;
      const link = document.createElement('a');
      link.href = href;
      link.textContent = source.title;
      link.target = '_blank';
      link.rel = 'noopener noreferrer';
      box.append(link);
    }
    line.append(box);
  }
  el('messages').append(line);
  return line;
}
function resetPhoto() {
  photo = '';
  el('preview').removeAttribute('src');
  el('attachment').hidden = true;
  el('upload').value = '';
  el('consent').checked = false;
}
function processPhoto(source, width, height) {
  const canvas = document.createElement('canvas');
  const scale = Math.min(1, 960 / Math.max(width,height));
  canvas.width = Math.round(width * scale);
  canvas.height = Math.round(height * scale);
  canvas.getContext('2d').drawImage(source,0,0,canvas.width,canvas.height);
  const preview = canvas.toDataURL('image/jpeg',.83);
  photo = preview.split(',')[1];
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
  try {
    if (file.size > 5e6) throw new Error();
    const image = await createImageBitmap(file);
    try { processPhoto(image,image.width,image.height); } finally { image.close(); }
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
    stream = await navigator.mediaDevices.getUserMedia({video:{facingMode:'user'},audio:false});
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
  const body = {message, photo, review:el('consent').checked, profile:{age:profile.age}, token};
  busy = true;
  el('send').disabled = true;
  el('welcome').hidden = true;
  el('notice').textContent = '';
  const pending = bubble('user', (message || 'Shared a photo') + (photo && message ? '\nPhoto attached' : ''));
  const waiting = bubble('assistant','Checking sources…');
  waiting.scrollIntoView({block:'end'});
  try {
    const response = await fetch('/api/chat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});
    if (!response.ok) throw new Error();
    const reply = await response.json();
    token = reply.token;
    el('prompt').value = '';
    resetPhoto();
    bubble('assistant',reply.text,reply.sources).scrollIntoView({block:'end'});
  } catch {
    pending.remove();
    el('notice').textContent = 'Couldn’t send. Your draft is still here. Try again.';
  } finally {
    waiting.remove();
    busy = false;
    el('send').disabled = false;
    el('prompt').focus();
  }
};
