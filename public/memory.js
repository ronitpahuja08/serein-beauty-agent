// Same-browser memory only. Never save image bytes or confirmed ingredient lists.
(() => {
  const demoPage = window.location && new URLSearchParams(window.location.search).get('demo') === '1';
  const KEY = demoPage ? 'serein.demo.memory.v1' : 'serein.memory.v1';
  const DAYS = 30 * 24 * 60 * 60 * 1000;
  function clean(value) {
    if (!value || value.version !== 1 || !value.profile || typeof value.profile.name !== 'string' ||
        !value.profile.name.trim() || value.profile.name.length > 40 ||
        !/^[0-9]+$/.test(String(value.profile.age)) || Number(value.profile.age) < 13 || Number(value.profile.age) > 99 ||
        !Number.isFinite(value.expiresAt) || value.expiresAt <= Date.now()) return null;
    const messages = (Array.isArray(value.messages) ? value.messages : []).slice(-60).filter(m =>
      m && ['user','assistant'].includes(m.role) && typeof m.text === 'string').map(m => ({
      role:m.role, text:m.text.slice(0,16000),
      products:(Array.isArray(m.products) ? m.products : []).slice(0,8).filter(p => p && typeof p.title === 'string').map(p => ({
        title:p.title.slice(0,180), number:Number.isInteger(p.number) ? p.number : 0,
        image_url:typeof p.image_url === 'string' && /^https:\/\//.test(p.image_url) ? p.image_url.slice(0,3000) : ''
      })),
      sources:(Array.isArray(m.sources) ? m.sources : []).slice(0,12).filter(s => s &&
        typeof s.title === 'string' && typeof s.url === 'string' && /^https:\/\//.test(s.url)).map(s => ({
          title:s.title.slice(0,240), url:s.url.slice(0,1500), text:typeof s.text === 'string' ? s.text.slice(0,2000) : '',
          ...(s.kind === 'guidance' ? {kind:'guidance'} : {})
        }))
    }));
    return {version:1, profile:{name:value.profile.name.trim(),age:String(Number(value.profile.age))},
      token:typeof value.token === 'string' && value.token.length <= 32000 ? value.token : '', messages,
      draft:typeof value.draft === 'string' ? value.draft.slice(0,1000) : '', expiresAt:value.expiresAt};
  }
  window.sereinMemory = {
    load() { try { return clean(JSON.parse(window.localStorage.getItem(KEY))); } catch { return null; } },
    save(value) {
      try {
        const data = clean({...value, version:1, expiresAt:Date.now()+DAYS});
        if (!data) return false;
        window.localStorage.setItem(KEY,JSON.stringify(data)); return true;
      } catch { return false; }
    },
    clear() { try { window.localStorage.removeItem(KEY); return true; } catch { return false; } }
  };
})();
