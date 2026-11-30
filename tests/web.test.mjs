import assert from 'node:assert/strict';
import {mkdtemp, readFile, rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {test} from 'node:test';
import {pathToFileURL} from 'node:url';
import vm from 'node:vm';
import {build} from '../web/build.mjs';

test('웹 확장의 언어 선택, 재로딩, 원문 복구', async t => {
  const dir = await mkdtemp(join(tmpdir(), 'gather-ko-web-'));
  t.after(() => rm(dir, {recursive: true, force: true}));
  const out = await build(pathToFileURL(dir + '/'));
  const read = name => readFile(new URL(name, out), 'utf8');
  const manifest = JSON.parse(await read('manifest.json'));
  for (const script of manifest.content_scripts) {
    assert.deepEqual(script.matches, ['https://app.v2.gather.town/*']);
    assert.equal(script.run_at, 'document_start');
  }
  const page = await read(manifest.content_scripts.find(script => script.world === 'MAIN').js[0]);
  const controls = await read('controls.js');
  const storage = new Map();
  const localStorage = {
    getItem: key => storage.get(key) ?? null,
    setItem: (key, val) => storage.set(key, val),
    removeItem: key => storage.delete(key)
  };
  const origin = 'https://app.v2.gather.town';
  const readOffice = async () => {
    class OfficeResponse extends Response {}
    const window = {fetch: async (path) => {
      const result = new OfficeResponse(JSON.stringify({'1101582': 'Help Center', changed: 'New text'}), {
        headers: {'Content-Type': 'application/json'}
      });
      Object.defineProperty(result, 'url', {value: new URL(path, origin).href});
      return result;
    }};
    window.top = window;
    vm.runInNewContext(page, {window, location: {origin}, localStorage, Response: OfficeResponse});
    const data = await (await window.fetch('/locales/en-US.1234567.json')).json();
    assert.equal(data.changed, 'New text');
    return data['1101582'];
  };
  let listener;
  const chrome = {runtime: {id: 'test', onMessage: {addListener: fn => { listener = fn; }}}};
  vm.runInNewContext(controls, {localStorage, chrome});
  function request(message) {
    let reply;
    listener(message, {id: 'test'}, value => { reply = value; });
    return reply;
  }
  assert.equal(request({type: 'get'}).enabled, false);
  assert.equal(await readOffice(), 'Help Center');
  request({type: 'set', enabled: true});
  assert.equal(request({type: 'get'}).enabled, true);
  assert.equal(await readOffice(), '도움말 센터');
  listener({type: 'set', enabled: false}, {id: 'other'}, () => assert.fail());
  assert.equal(request({type: 'get'}).enabled, true);
  request({type: 'set', enabled: false});
  assert.equal(storage.size, 0);
  assert.equal(await readOffice(), 'Help Center');
});
