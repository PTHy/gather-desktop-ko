import assert from 'node:assert/strict';
import fs from 'node:fs';
import {fileURLToPath} from 'node:url';
import {JSDOM} from 'jsdom';
import * as asar from '@electron/asar';

const official = (process.env.GATHER_KO_OFFICIAL_APP || '/Applications/GatherV2.app') + '/Contents/Resources/app.asar';
const preview = (process.env.GATHER_KO_PREVIEW_APP || fileURLToPath(new URL('../dist/Gather Korean Preview.app',import.meta.url))) + '/Contents/Resources/app.asar';
const preload = 'build/js/preload/appViewPreload.js';
const original = asar.extractFile(official,preload);
const patched = asar.extractFile(preview,preload);
assert(patched.subarray(0,original.length).equals(original),'공식 preload 보존');
const injection = patched.subarray(original.length).toString();
const translations = JSON.parse(fs.readFileSync(new URL('../src/remote.json',import.meta.url)));
const sources = Object.fromEntries(Object.entries(translations).map(([id,[value]])=>[id,value]));
const url = 'https://app.v2.gather.town/locales/en-US.a91eb8e58.json';
const dom = new JSDOM('<html><body><p>Chat</p></body></html>',{
  url:'https://app.v2.gather.town/signin',runScripts:'dangerously'
});
try {
  const w = dom.window;
  w.Response = class extends Response {};
  const reply = new w.Response(JSON.stringify(sources),{headers:{'Content-Type':'application/json'}});
  Object.defineProperty(reply,'url',{value:url});
  w.require = () => ({
    contextBridge:{exposeInMainWorld:(key, value) => {w[key] = value;}},
    ipcRenderer:{sendSync:() => JSON.parse(asar.extractFile(preview,'build/locales/ko.office.json'))}
  });
  w.eval(injection);
  assert.equal(w.document.querySelectorAll('script').length,0);
  const translated = await reply.json();
  assert.equal(Object.keys(translated).length,3620);
  for (const [id,[,ko]] of Object.entries(translations)) assert.equal(translated[id],ko,id);
  assert.equal(w.document.querySelector('p').textContent,'Chat');
  console.log('최종 ASAR preload의 번역 부분을 JSDOM에서 실행해 3,620개 응답 키를 확인했습니다.');
} finally {
  dom.window.close();
}
