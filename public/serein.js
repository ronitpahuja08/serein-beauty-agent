const el = id => document.getElementById(id);
let profile, token = '', photo = '', stream, busy = false;
let activeRequest = null, cameraRequest = 0;
let messageId = 0;
let transcript = [];
const memory = window.sereinMemory;
const demo = window.sereinDemo;
let demoPhoto = null, demoActive = false;
function saveMemory() {
  if (demoActive || demoPhoto || !profile || !memory) return;
  const saved = memory.save({profile,token,messages:transcript,draft:el('prompt').value});
  el('memory-status').textContent = saved ? 'Saved in this browser · 30 days' : 'Memory unavailable in this browser';
}
function showChat() {
  el('personal-greeting').textContent = 'Hi, ' + profile.name + '.';
  el('personal-greeting').hidden = false;
  el('intro').hidden = true; el('chat').hidden = false;
  el('new').hidden = false; el('forget').hidden = false;
}
function safeLink(value) {
  try { const url = new URL(value); return url.protocol === 'https:' ? url.href : ''; }
  catch { return ''; }
}
function appendText(parent, value, citations, sourcesBox) {
  const pattern = /\[([^\]\n]+)\]\((https:\/\/[^\s)]+)\)|\*\*([^*]+)\*\*|\[(\d+)\]/g;
  let end = 0;
  for (const match of value.matchAll(pattern)) {
    parent.append(document.createTextNode(value.slice(end, match.index)));
    if (match[4]) {
      const source = citations.get(Number(match[4]));
      if (source) {
        const link = document.createElement('a');
        link.href = '#' + source.id;
        link.textContent = match[0];
        link.setAttribute('aria-label', 'Go to source ' + match[4]);
        link.onclick = event => {
          event.preventDefault();
          sourcesBox.open = true;
          source.focus();
        };
        parent.append(link);
      } else {
        parent.append(document.createTextNode(match[0]));
      }
      end = match.index + match[0].length;
      continue;
    }
    const href = match[2] && safeLink(match[2]);
    const node = document.createElement(href ? 'a' : 'strong');
    node.textContent = match[1] || match[3];
    if (href) { node.href = href; node.target = '_blank'; node.rel = 'noopener noreferrer'; }
    parent.append(node);
    end = match.index + match[0].length;
  }
  parent.append(document.createTextNode(value.slice(end)));
}
function productThumbnails(parent, products) {
  if (!Array.isArray(products) || !products.length) return;
  const strip = document.createElement('div');
  strip.className = 'product-thumbnails';
  for (const product of products.slice(0,8)) {
    const tile = document.createElement('figure');
    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'product-thumbnail';
    const title = String(product.title || 'Product').slice(0,180);
    button.setAttribute('aria-label', 'Enlarge image: ' + title);
    const url = safeLink(product.image_url || '');
    const fallback = () => { button.replaceChildren(document.createTextNode('No photo')); button.disabled = true; };
    if (url && url.startsWith('https://')) {
      const image = document.createElement('img');
      image.alt = title; image.loading = 'lazy'; image.referrerPolicy = 'no-referrer';
      image.onerror = fallback; image.src = url; button.append(image);
      button.onclick = () => {
        const dialog = document.createElement('dialog');
        dialog.className = 'product-image-viewer';
        dialog.setAttribute('aria-label', title);
        const close = document.createElement('button');
        close.type = 'button'; close.textContent = 'Close image';
        close.onclick = () => dialog.close();
        const large = document.createElement('img');
        large.alt = title; large.referrerPolicy = 'no-referrer'; large.src = url;
        const caption = document.createElement('p');
        caption.textContent = title + ' · Retailer-supplied image';
        dialog.append(close, large, caption);
        dialog.onclick = event => { if (event.target === dialog) dialog.close(); };
        dialog.onclose = () => { dialog.remove(); button.focus(); };
        document.body.append(dialog); dialog.showModal(); close.focus();
      };
    } else fallback();
    const caption = document.createElement('figcaption');
    caption.textContent = String(product.number || '') + '. ' + title;
    tile.append(button, caption); strip.append(tile);
  }
  parent.append(strip);
}
function bubble(role, value, sources = [], products = []) {
  const line = document.createElement('article');
  line.className = 'message ' + role;
  const byline = document.createElement('small');
  byline.textContent = role === 'user' ? 'You' : 'Serein';
  line.append(byline);
  const citations = new Map();
  const box = document.createElement('details');
  const id = ++messageId;
  if (sources.length) {
    const title = document.createElement('summary');
    title.textContent = 'Sources';
    box.append(title);
    for (const [index,source] of sources.entries()) {
      const href = safeLink(source.url);
      if (!href) continue;
      const link = document.createElement('a');
      link.href = href;
      link.id = 'message-' + id + '-source-' + (index+1);
      link.textContent = '[' + (index+1) + '] ' + source.title;
      link.target = '_blank';
      link.rel = 'noopener noreferrer';
      box.append(link);
      citations.set(index+1, link);
      if (source.kind === 'guidance' && source.text) {
        const passage = document.createElement('p');
        passage.className = 'source-passage';
        passage.textContent = source.text;
        box.append(passage);
      }
    }
  }
  productThumbnails(line, products);
  appendText(line, value, citations, box);
  if (citations.size) line.append(box);
  el('messages').append(line);
  return line;
}
let confirmed = '', generation = 0;
const labelEditorOpen = () => !el('label-panel').hidden;
const labelRequest = /^(?:check|read|scan|review)\s+(?:(?:a|this|the|my)\s+)?(?:(?:product|ingredient)\s+)?label[.!?]*$/i;
const labelQuestion = /^(?:does (?:it|this|this product|the label) (?:have|contain|include)\b|check for\b|is there\b|is .+ (?:present|listed|in (?:it|this|the list|the label))[?.!]*$)/i;
const normalizeIngredient = value => value.trim().replace(/[?.!]+$/, '').toLowerCase();
function asksAboutLabel(message) {
  if (!labelEditorOpen()) return false;
  const name = normalizeIngredient(message);
  const terms = el('ingredients').value.split(/[,;\n]/);
  return labelQuestion.test(message) || (!!name && terms.some(term => normalizeIngredient(term) === name));
}
function invalidateLabel() {
  confirmed = '';
  el('label-status').textContent = 'Review the text before confirming.';
}
function clearLabel() {
  el('ingredients').value = '';
  invalidateLabel();
}
function closeLabel() {
  clearLabel();
  el('label-panel').hidden = true;
}
function openLabel() {
  el('label-panel').hidden = false;
  el('notice').textContent = '';
}
function updatePhotoConsent() {
  const kind = el('photo-kind').value;
  el('consent').checked = false;
  el('photo-consent').hidden = !kind;
  el('permission').textContent = kind === 'label' ? 'Allow the AI provider to transcribe this label' :
    demoPhoto ? 'Use this sample photo in the walkthrough on this device' : 'Allow the AI provider to review this face photo';
}
el('photo-kind').onchange = () => {
  updatePhotoConsent();
  if (el('photo-kind').value === 'label') {
    clearLabel();
    openLabel();
  }
  el('notice').textContent = '';
};
el('close-label').onclick = () => {
  closeLabel();
  el('notice').textContent = '';
  el('prompt').focus();
};
el('ingredients').oninput = invalidateLabel;
el('confirm-label').onclick = () => {
  const text = el('ingredients').value.trim();
  if (/\[unreadable\]/i.test(text)) {
    invalidateLabel();
    el('label-status').textContent = 'Correct the [unreadable] text or retake the photo before confirming.';
    return;
  }
  confirmed = text;
  el('label-status').textContent = confirmed ? 'Confirmed. Try “Does it contain glycerin?”' : 'Paste or transcribe the label first.';
  if (confirmed) el('prompt').focus();
};
function resetPhoto() {
  generation++;
  demoPhoto = null;
  photo = '';
  el('preview').removeAttribute('src');
  el('attachment').hidden = true;
  el('upload').value = '';
  el('photo-kind').value = '';
  updatePhotoConsent();
}
function processPhoto(source, width, height, classroomPhoto = null) {
  resetPhoto();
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
  demoPhoto = demo ? classroomPhoto : null;
  el('photo-kind').value = labelEditorOpen() ? 'label' : demoPhoto ? 'face' : '';
  el('photo-kind').onchange();
  el('notice').textContent = '';
}
el('profile').addEventListener('submit', event => {
  event.preventDefault();
  const entered = Object.fromEntries(new FormData(event.target));
  const name = (entered.name || '').trim();
  const age = String(entered.age || '').trim();
  let error = '';
  if (!name || name.length > 40 || !/\p{L}/u.test(name) || !/^[\p{L}\p{M} .’'-]+$/u.test(name)) {
    error = 'Enter your name using letters, spaces, apostrophes, periods or hyphens (up to 40 characters).';
  } else if (!/^[0-9]+$/.test(age) || Number(age) < 13 || Number(age) > 99) {
    error = 'Enter a whole-number age from 13 to 99.';
  }
  el('profile-error').textContent = error;
  el('profile-error').hidden = !error;
  if (error) { el('profile-error').focus(); return; }
  profile = {name, age:String(Number(age))};
  showChat();
  saveMemory();
  el('prompt').focus();
});
function setBusy(value) {
  busy = value;
  for (const id of ['send','photo-kind','ingredients','confirm-label','close-label','upload-btn','camera-btn','start-label']) {
    el(id).disabled = value;
  }
}

el('new').onclick = () => {
  activeRequest?.abort();
  activeRequest = null;
  setBusy(false);
  token = '';
  transcript = [];
  demoActive = false;
  demo?.reset();
  closeCamera();
  closeLabel();
  resetPhoto();
  el('messages').replaceChildren();
  el('welcome').hidden = false;
  el('notice').textContent = '';
  el('prompt').value = '';
  el('prompt').focus();
  saveMemory();
};
el('forget').onclick = () => {
  const cleared = memory?.clear();
  activeRequest?.abort(); activeRequest = null; setBusy(false);
  demoActive = false;
  demo?.reset();
  closeCamera(); resetPhoto(); closeLabel();
  profile = undefined; token = ''; transcript = [];
  el('messages').replaceChildren(); el('prompt').value = '';
  el('intro').hidden = false; el('chat').hidden = true;
  el('new').hidden = true; el('forget').hidden = true;
  el('profile').reset?.();
  el('memory-status').textContent = cleared ? 'Memory cleared' : 'Browser storage could not be cleared';
};
el('prompt').addEventListener('input',saveMemory);
el('upload-btn').onclick = () => el('upload').click();
el('upload').onchange = async event => {
  const file = event.target.files[0];
  if (busy || !file) return;
  resetPhoto();
  const version = generation;
  try {
    if (!['image/jpeg','image/png','image/webp'].includes(file.type) || file.size > 5e6) throw new Error();
    const classroomPhoto = demo || !labelEditorOpen() ? await window.sereinClassPhotoMatches?.(file) : null;
    if (generation !== version) return;
    await decodePhoto(file, image => {
      if (generation !== version || busy) return;
      processPhoto(image, image.naturalWidth || image.width, image.naturalHeight || image.height, classroomPhoto);
      if (!demo && classroomPhoto && photo) {
        const link = document.createElement('a');
        link.href = '/?demo=1';
        link.textContent = 'Open the scripted walkthrough';
        el('notice').append('Classroom photo detected. ',link);
      }
    });
  } catch {
    if (generation === version) el('notice').textContent = 'Choose a readable JPEG, PNG or WebP under 5 MB.';
  }
};

async function decodePhoto(file, useImage) {
  if (typeof createImageBitmap === 'function') {
    let bitmap;
    try { bitmap = await createImageBitmap(file); }
    catch { /* Try the image element if this browser cannot decode the bitmap. */ }
    if (bitmap) {
      try { useImage(bitmap); }
      finally { bitmap.close(); }
      return;
    }
  }
  const url = URL.createObjectURL(file);
  try {
    const image = new Image();
    await new Promise((resolve, reject) => {
      image.onload = resolve;
      image.onerror = reject;
      image.src = url;
    });
    useImage(image);
  } finally {
    URL.revokeObjectURL(url);
  }
}

el('remove').onclick = resetPhoto;
function stopCamera() {
  cameraRequest++;
  if (stream) stream.getTracks().forEach(track => track.stop());
  stream = undefined;
  el('viewfinder').srcObject = null;
}
function closeCamera() {
  stopCamera();
  if (el('camera').open) el('camera').close();
}
el('camera-btn').onclick = async () => {
  if (busy || el('camera-btn').disabled) return;
  const request = ++cameraRequest;
  el('camera-btn').disabled = true;
  try {
    const incoming = await navigator.mediaDevices.getUserMedia({
      video:{facingMode:labelEditorOpen()?'environment':'user'},audio:false
    });
    if (cameraRequest !== request || busy) {
      incoming.getTracks().forEach(track => track.stop());
      return;
    }
    stream = incoming;
    el('viewfinder').srcObject = stream;
    el('camera').showModal();
  } catch {
    if (cameraRequest === request) {
      stopCamera();
      el('notice').textContent = 'Camera unavailable. You can attach a photo instead.';
    }
  } finally {
    if (!busy) el('camera-btn').disabled = false;
  }
};
el('camera').addEventListener('close', () => {
  stopCamera();
  if (!busy) el('camera-btn').focus();
});
el('close-camera').onclick = closeCamera;
el('capture').onclick = () => {
  const video = el('viewfinder');
  if (!video.videoWidth) return;
  processPhoto(video,video.videoWidth,video.videoHeight);
  el('camera').close();
};
document.querySelectorAll('[data-prompt]').forEach(button => {
  button.onclick = () => {
    el('prompt').value = button.dataset.prompt;
    el('prompt').focus();
  };
});
el('start-label').onclick = () => {
  if (photo && el('photo-kind').value !== 'label') {
    el('photo-kind').value = 'label';
    el('photo-kind').onchange();
  }
  openLabel();
  el('ingredients').focus();
};
el('prompt').addEventListener('keydown',event => {
  if (event.key==='Enter' && !event.shiftKey && !event.isComposing) {
    event.preventDefault();
    el('composer').requestSubmit();
  }
});
el('composer').onsubmit = async event => {
  event.preventDefault();
  const notice = el('notice'), input = el('prompt');
  const message = input.value.trim();
  if ((!message && !photo) || busy) return;
  const ingredients = message.match(/^ingredients?\s*:\s*([\s\S]*)$/i);
  if (!photo && (ingredients || labelRequest.test(message))) {
    openLabel();
    if (ingredients) {
      el('ingredients').value = ingredients[1];
      invalidateLabel();
    }
    input.value = '';
    el('ingredients').focus();
    return;
  }
  const kind = el('photo-kind').value;
  if (photo && !kind) {
    notice.textContent = 'Choose whether the attachment is a face photo or a product label.';
    el('photo-kind').focus();
    return;
  }
  if (demoPhoto && kind !== 'face') {
    notice.textContent = 'Choose Face photo to use this classroom sample.';
    el('photo-kind').focus();
    return;
  }
  const matchedDemoPhoto = demoPhoto;
  if (matchedDemoPhoto && !el('consent').checked) {
    notice.textContent = 'Tick the checkbox to use the sample photo in the walkthrough.';
    el('consent').focus();
    return;
  }
  if (matchedDemoPhoto && labelEditorOpen()) closeLabel();
  const review = el('consent').checked && !!photo && !matchedDemoPhoto;
  const mode = photo ? (kind === 'label' ? 'transcribe' : 'chat') : (asksAboutLabel(message) ? 'ingredient' : 'chat');
  if (mode === 'transcribe' && !review) {
    notice.textContent = 'Allow transcription or remove the photo and paste the ingredients.';
    return;
  }
  if (mode === 'ingredient' && !confirmed) {
    notice.textContent = 'Review and confirm the ingredient list first.';
    return;
  }
  // Unreviewed face images stay on the device. Only a shopping intent is sent.
  const hadLocalPhoto = !!photo && !review;
  const body = {message:mode === 'transcribe' ? '' : (message || (review ? '' : 'Help me choose a product')),
    localPhoto:hadLocalPhoto, photo:review ? photo : '', review, profile:{name:profile.name,age:profile.age}, token,
    mode, ingredients:mode === 'ingredient' ? confirmed : ''};
  const hadPhoto = !!photo;
  const useDemo = !!matchedDemoPhoto || (demoActive && !hadPhoto && mode === 'chat' && !labelEditorOpen());
  if (demoActive && !useDemo) demo.reset();
  demoActive = useDemo;
  if (useDemo) el('memory-status').textContent = 'Classroom walkthrough stays in this tab';
  const controller = new AbortController();
  activeRequest = controller;
  setBusy(true);
  closeCamera();
  el('welcome').hidden = true;
  notice.textContent = '';
  if (mode !== 'transcribe') input.value = '';
  resetPhoto();
  input.focus();
  const pending = bubble('user', (mode === 'transcribe' ? 'Product label' : (message || 'Help me choose a product')) +
    (hadPhoto ? (review ? '\nPhoto attached' : '\nPhoto stayed on this device') : ''));
  const demoStages = useDemo ? demo.pacing(matchedDemoPhoto) : null;
  const status = demoStages ? demoStages[0][0] :
    (body.mode === 'transcribe' ? 'Reading the product label…' :
      body.mode === 'ingredient' ? 'Checking the confirmed ingredients…' :
      body.photo ? 'Reviewing the photo…' : 'Checking sources…');
  const waiting = bubble('assistant',status);
  waiting.classList.add('working');
  waiting.setAttribute('role','status');
  waiting.scrollIntoView({block:'end'});
  const timer = setTimeout(()=>controller.abort(),45000);
  try {
    let reply;
    if (useDemo) {
      for (const [label, duration] of demoStages) {
        waiting.lastChild.textContent = label;
        await new Promise(resolve=>setTimeout(resolve,duration));
        if (activeRequest !== controller) return;
      }
      reply = demo.advance(message,matchedDemoPhoto);
    } else {
      const response = await fetch('/api/chat',{method:'POST',headers:{'Content-Type':'application/json'},
        body:JSON.stringify(body),signal:controller.signal});
      if (!response.ok) throw new Error(String(response.status));
      reply = await response.json();
    }
    if (activeRequest !== controller) return;
    if (!useDemo) {
      token = reply.token || '';
      transcript.push({role:'user',text:mode === 'transcribe' ? 'Product label image submitted' : (message || 'Photo-assisted shopping request'),sources:[]});
      transcript.push({role:'assistant',text:reply.text,sources:reply.sources || [],products:reply.products || []});
      transcript = transcript.slice(-60);
      saveMemory();
    }
    if (body.mode === 'transcribe') {
      openLabel();
      el('ingredients').value = reply.transcription || '';
      invalidateLabel();
      if (reply.ocr_status === 'partial') {
        el('label-status').textContent = 'Correct the [unreadable] sections from the label.';
      }
    }
    bubble('assistant',reply.text,reply.sources,reply.products).scrollIntoView({block:'end'});
  } catch (error) {
    if (activeRequest !== controller) return;
    const reason = error.name === 'AbortError' ? 'Request timed out.' :
      ({400:'Check the message or image.',413:'Image too large.',429:'Request limit reached.',503:'Service temporarily unavailable.'}[error.message] || 'Connection failed.');
    if (!input.value && message) input.value = message;
    saveMemory();
    notice.textContent = reason + (hadPhoto ? ' Reattach the photo to retry.' : ' Review your draft and try again.');
    const failed = document.createElement('small');
    failed.textContent = 'Failed · ' + reason;
    pending.append(failed);
    if (message && mode !== 'transcribe') {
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
    if (activeRequest === controller) {
      activeRequest = null;
      setBusy(false);
    }
  }
};
window.addEventListener('pagehide', closeCamera);

// Restore only text and signed context; images and label confirmations require a new action.
if (memory) {
  const saved = memory.load();
  if (saved) {
    profile = saved.profile; token = saved.token; transcript = saved.messages;
    showChat();
    for (const message of transcript) bubble(message.role,message.text,message.sources,message.products);
    el('welcome').hidden = transcript.length > 0;
    el('prompt').value = saved.draft;
    el('memory-status').textContent = 'Restored from this browser';
  }
}
window.addEventListener('pagehide',saveMemory);
