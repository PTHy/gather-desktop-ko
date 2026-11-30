export function previewEntry(entry) {
  const updater = 'var cY=r(77758),';
  const resetStart = 'let pp=async(e=K())=>{aK.debug(`resetApplicationSystemPermissionGrants called';
  const resetEnd = '},pd=!0;class ph';
  for (const marker of [updater, resetStart, resetEnd]) {
    if (entry.split(marker).length !== 2) throw Error('시험판 보호 지점이 일치하지 않습니다');
  }
  const start = entry.indexOf(resetStart);
  const end = entry.indexOf(resetEnd, start);
  if (end <= start || !entry.slice(start, end).includes('tccutil reset All')) throw Error('권한 초기화 경로 불일치');
  const safe = entry.slice(0,start) + 'let pp=async()=>false' + entry.slice(end + 1);
  return safe.replace(updater, 'var cY={autoUpdater:{on(){},setFeedURL(){},async checkForUpdates(){return null},async downloadUpdate(){return []},quitAndInstall(){}}},');
}
