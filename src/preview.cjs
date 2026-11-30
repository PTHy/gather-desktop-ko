;(() => {
  const { app, BrowserWindow } = require('electron');
  const fs = require('node:fs');
  const path = require('node:path');
  const profile = path.join(app.getPath('appData'), 'GatherV2-KoreanTest-' + (process.env.GATHER_KO_TEST_RUN || 'preview').replace(/[^a-zA-Z0-9-]/g, ''));
  fs.mkdirSync(profile, { recursive: true });
  app.setPath('userData', profile);
  app.setPath('sessionData', profile);
  app.setAppLogsPath(path.join(profile, 'logs'));
  app.setLoginItemSettings = () => {};
  const config = path.join(profile, 'config.json');
  if (!fs.existsSync(config)) fs.writeFileSync(config, JSON.stringify({ autoUpdates: false }));
  require('electron').shell.openExternal = async () => {};
  app.setAsDefaultProtocolClient = () => false;
  if (process.env.GATHER_KO_BACKGROUND_TEST !== '1') return;
  const stop = path.join(profile, 'request-quit');
  const watcher = fs.watch(profile, {persistent:false}, (_event, name) => {
    if (name === 'request-quit' && fs.existsSync(stop)) {
      watcher.close();
      fs.unlinkSync(stop);
      app.quit();
    }
  });
  app.setActivationPolicy('accessory');
  app.focus = () => {};
  for (const name of ['show', 'showInactive', 'focus', 'restore', 'moveTop']) {
    BrowserWindow.prototype[name] = function () {};
  }
  BrowserWindow.prototype.show = function () { this.emit('show'); };
  if (app.dock) app.dock.show = async () => {};
  app.once('ready', () => app.dock?.hide());
  const timer = setInterval(() => {
    const { Menu } = require('electron');
    const labels = [];
    const collect = menu => {
      for (const item of menu?.items || []) {
        labels.push(item.label);
        if (item.submenu) collect(item.submenu);
      }
    };
    collect(Menu.getApplicationMenu());
    if (['실제 크기', '확대', '축소'].every(label => labels.includes(label))) {
      fs.writeFileSync(path.join(profile, 'menu-verified'), 'ok');
      clearInterval(timer);
    }
  }, 500);
  timer.unref();
  app.commandLine.appendSwitch('remote-debugging-address', '127.0.0.1');
  app.commandLine.appendSwitch('remote-debugging-port', process.env.GATHER_KO_TEST_PORT || '0');
})();
