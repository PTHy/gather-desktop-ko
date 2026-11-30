;(() => {
  if (location.origin !== 'https://app.v2.gather.town' || window !== window.top) return;
  const {contextBridge, ipcRenderer} = require('electron');
  const catalog = ipcRenderer.sendSync('gather-ko-read');
  contextBridge.exposeInMainWorld('gatherKoPreference', {
    enabled: Boolean(catalog),
    catalog,
    set: value => ipcRenderer.invoke('gather-ko-write', value)
  });
  function load() {
    if (!document.documentElement) return false;
    const script = document.createElement('script');
    script.textContent = /*CATALOG_SCRIPT*/null;
    document.documentElement.appendChild(script);
    script.remove();
    return true;
  }
  if (!load()) {
    const observer = new MutationObserver(() => {
      if (load()) observer.disconnect();
    });
    observer.observe(document, {childList:true});
  }
})();
