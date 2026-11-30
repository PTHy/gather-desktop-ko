export function localeEntry(source, koreanByDefault) {
  function replace(marker, replacement) {
    if (source.split(marker).length !== 2) throw Error('공식 언어 로더 불일치: ' + marker);
    source = source.replace(marker, () => replacement);
  }
  const enabled = 'cW("gatherKoLocalOverride",' + koreanByDefault + ')';
  replace('let e=cW(cZ.selectedLanguage,dv.DEFAULT_LOCALE);try{return await dw(e)}',
    'let e=' + enabled + '?"ko":cW(cZ.selectedLanguage,dv.DEFAULT_LOCALE);try{return await dw(e)}');
  replace('t=(0,dI.localeMatcher)([e],[dv.DEFAULT_LOCALE],dv.DEFAULT_LOCALE)',
    't=e==="ko"?"ko":(0,dI.localeMatcher)([e],[dv.DEFAULT_LOCALE],dv.DEFAULT_LOCALE)');
  const ipc = 'j.ipcMain.handle("APP_GET_SELECTED_LANGUAGE"';
  const allowed = 'event.senderFrame===event.sender.mainFrame && new URL(event.senderFrame.url).origin==="https://app.v2.gather.town"';
  replace(ipc, `j.ipcMain.on("gather-ko-read",event=>{
    event.returnValue=(${allowed} && ${enabled}) ? require("../locales/ko.office.json") : null
  }),j.ipcMain.handle("gather-ko-write",async(event,value)=>{
    if (!(${allowed}) || typeof value!=="boolean") throw Error("Invalid locale setting");
    cH("gatherKoLocalOverride",value);
    await dx();
    lG();
  }),` + ipc);
  return source;
}
