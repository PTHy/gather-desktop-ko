import assert from 'node:assert/strict';
import test from 'node:test';
import fs from 'node:fs';
import vm from 'node:vm';
import {JSDOM} from 'jsdom';
import React from 'react';
import {createRoot} from 'react-dom/client';
import {flushSync} from 'react-dom';
import {createHash} from 'node:crypto';
import {checkMessage} from './message-format.mjs';
import * as asar from '@electron/asar';
import {installCatalog} from '../src/catalog.mjs';
import {previewEntry} from '../tools/preview-entry.mjs';
const read = file => JSON.parse(fs.readFileSync(new URL(file,import.meta.url)));
const pairs = read('../src/remote.json');
const native = read('../src/native.json');
const archive = (process.env.GATHER_KO_OFFICIAL_APP || '/Applications/GatherV2.app') + '/Contents/Resources/app.asar';
const url = 'https://app.v2.gather.town/locales/en-US.a91eb8e58.json';
const route = new URL(url).pathname;
const english = Object.fromEntries(Object.entries(pairs).map(([id,[source]])=>[id,source]));
function setup(options={}) {
  const dom = new JSDOM('<div id="root"></div>',{url:options.origin || url,runScripts:'outside-only'});
  const {window} = dom;
  const body = options.body || JSON.stringify({...english, custom:'Chat'});
  window.Response = class extends Response {};
  window.fetch = input => {
    const response = new window.Response(body,{status:options.status || 200,headers:{'content-type':options.type || 'application/json'}});
    Object.defineProperty(response,'url',{value:options.responseUrl || new URL(input instanceof Request ? input.url : input, url).href});
    return Promise.resolve(response);
  };
  window.eval('('+installCatalog.toString()+')')(pairs);
  return window;
}
test('73개 네이티브 키와 ICU 변수·select 분기·마크업 일치',() => {
  const source = JSON.parse(asar.extractFile(archive,'build/locales/en-US.local.json'));
  assert.equal(Object.keys(source).length,73);
  assert.deepEqual(Object.keys(native).sort(),Object.keys(source).sort());
  for (const [id,message] of Object.entries(native)) {
    checkMessage(id, source[id], message);
    assert.match(message,/[가-힣]/);
  }
});
test('원격 사전 3,620개 키·원문·번역·원문 유지 사유 및 ICU 포매팅',() => {
  const ids = Object.keys(pairs).sort();
  assert.equal(ids.length,3620);
  const canonical = JSON.stringify(ids.map(id => [id,pairs[id][0]]));
  assert.equal(createHash('sha256').update(canonical).digest('hex'),
    'fa7de35faaf31341b434576481dcba0ccdf04d4fe9989134d10208eb696aa916');
  const preserved = read('../src/unchanged.json');
  assert.deepEqual(Object.keys(preserved).sort(),ids.filter(id => pairs[id][0] === pairs[id][1]));
  for (const id of ids) {
    const [source,translated] = pairs[id];
    assert.equal(typeof translated,'string',id);
    assert(translated.length > 0,id);
    if (source === translated) assert.match(preserved[id],/[가-힣]/,id);
    assert.equal(translated.match(/^\s*/u)[0],source.match(/^\s*/u)[0],id + ' 앞 공백');
    assert.equal(translated.match(/\s*$/u)[0],source.match(/\s*$/u)[0],id + ' 뒤 공백');
    assert.equal(translated.split('\n').length,source.split('\n').length,id + ' 개행');
    for (const literal of source.match(/https?:\/\/[^\s<>]+|[\w.-]+@[\w.-]+\.[a-z]{2,}/gi) || []) {
      assert(translated.includes(literal),id + ' URL 또는 이메일');
    }
    checkMessage(id,source,translated);
  }
});

test('ICU 분기·offset·#·스타일·태그 위치의 변경 감지',() => {
  const pattern='{n, selectordinal, offset:1 =1 {#st} one {<b>{n, number, percent}</b>} other {#th}}';
  checkMessage('fixture',pattern,pattern.replace('#st','#번째').replace('#th','#번째'));
  for (const [from,to] of [['selectordinal','plural'],['offset:1','offset:2'],['=1','=2'],
    ['#th','th'],['percent','integer'],['<b>{n, number, percent}</b>','{n, number, percent}<b></b>']]) {
    assert.throws(()=>checkMessage('fixture',pattern,pattern.replace(from,to)));
  }
});

test('3,620개 검토 키 번역 및 원문 불일치·새 버전·다른 출처·잘못된 응답 처리',async()=>{
  assert.equal(Object.keys(pairs).length,3620);
  let w=setup();
  const messages=await (await w.fetch(route.replace("a91eb8e58","b12345678"))).json();
  for (const [id,[,ko]] of Object.entries(pairs)) assert.equal(messages[id],ko);
  assert.equal(messages.custom,'Chat');
  for (const [options,input] of [[{},'/api/messages'],[{},route+'?different'],[{},'/locales/en-US.future.json'],
    [{responseUrl:'https://example.com'},route],[{type:'text/plain'},route],[{origin:'https://example.com'},route],
    [{status:404},route]]) {
    w=setup(options); assert.equal((await (await w.fetch(input)).json()).Drafts,'Drafts');
  }
  w=setup({body:'{"Drafts":"Changed"}'}); assert.equal((await (await w.fetch(route)).json()).Drafts,'Changed');
  await assert.rejects((await setup({body:'bad json'}).fetch(route)).json(),SyntaxError);
});
test('React 재렌더·동적 메뉴·툴팁·ARIA·입력 선택·동일 문자열 사용자 콘텐츠 보존',async()=>{
  const w=setup(); globalThis.window=w; globalThis.document=w.document;
  try {
    const messages=await (await w.fetch(route)).json();
    const tr=text=>messages[Object.entries(pairs).find(([,v])=>v[0]===text)[0]];
    const root=createRoot(document.querySelector('#root'));
    const h=React.createElement;
    const render=(show,name)=>flushSync(()=>root.render(h('section',null,
      h('h1',null,tr('Chat')),h('p',null,name),h('textarea',{defaultValue:'Chat',placeholder:tr('Enter description')}),
      h('div',{contentEditable:true,suppressContentEditableWarning:true},'Drafts'),
      show && h('button',{'aria-label':tr('Dismiss'),title:tr('Invite guests')},tr('Drafts')))));
    render(false,'Chat');
    const input=document.querySelector('textarea'), row=document.querySelector('p');
    input.setSelectionRange(1,3);
    render(true,'Channels');
    assert.equal(row,document.querySelector('p')); assert.equal(row.textContent,'Channels');
    assert.equal(document.querySelector('h1').textContent,'채팅');
    assert.equal(input.value,'Chat'); assert.equal(input.selectionStart,1); assert.equal(input.selectionEnd,3);
    assert.equal(input.placeholder,'설명 입력'); assert.equal(document.querySelector('[contenteditable]').textContent,'Drafts');
    const button=document.querySelector('button');
    assert.deepEqual([button.textContent,button.title,button.getAttribute('aria-label')],['임시 보관함','게스트 초대','닫기']);
    render(false,'Chat'); assert.equal(row.textContent,'Chat'); assert(!document.querySelector('button'));
    flushSync(()=>root.unmount());
  } finally {process.once('exit',()=>w.close());}
});
test('시험판의 IPC·업데이트 권한 초기화, 확인·다운로드·대기 설치 대역',async()=>{
  const raw=asar.extractFile(archive,'build/js/entry.js').toString();
  const safe=previewEntry(raw);
  assert(!safe.includes('tccutil reset All'));
  assert(!safe.includes('var cY=r(77758)'));
  const reset=safe.match(/let pp=(async\(\)=>false),pd=/)[1];
  for(const caller of ['!eo||pp()', 'if(await pp())']) {
    assert(safe.includes(caller));
    assert.equal(await vm.runInNewContext('('+reset+')')(),false);
  }
  const updater=vm.runInNewContext('('+safe.match(/var cY=(\{autoUpdater:.+?\}),cj=r\(/)[1]+')').autoUpdater;
  for(const event of ['update-available','update-downloaded']) updater.on(event,()=>assert.fail('update event'));
  assert.equal(await updater.checkForUpdates(),null);
  assert.equal((await updater.downloadUpdate()).length,0);
  assert.equal(updater.quitAndInstall(),undefined);
  assert.throws(()=>previewEntry('unknown build'));
});
test('패키지 트레이 렌더러의 미입장 상태 버튼 3개',async()=>{
  const html=asar.extractFile(archive,'build/tray-window.html').toString();
  const w=new JSDOM(html,{url:'https://tray.example.invalid/tray-window.html',runScripts:'outside-only',pretendToBeVisual:true}).window;
  w._gatherInterop={getLocaleMessages:async()=>native};
  w.__ElectronReduxBridge={stateSyncEnhancer:()=>createStore=>createStore};
  try {
    w.eval(asar.extractFile(archive,'build/js/trayWindow.js').toString());
    for(let attempt=0;attempt<100 && !w.document.querySelector('.open-gather');attempt++) await new Promise(resolve=>setTimeout(resolve,10));
    for(const [selector,text] of [['.open-gather','Gather 열기'],['.send-logs','데스크톱 로그 보내기'],['.quit','Gather 종료']]) {
      assert.equal(w.document.querySelector(selector)?.textContent,text);
    }
  } finally { w.close(); }
});
test('로그 전송 확인 대화상자의 제목·내용·버튼 및 취소 경로',async()=>{
  const map=JSON.parse(asar.extractFile(archive,'build/js/entry.js.map'));
  const code=map.sourcesContent[map.sources.findIndex(name=>name.endsWith('/src/main/send-logs.ts'))];
  const runtime=code.replace(/^import .*;$/gm,'').replace(/^export /gm,'');
  let captured;
  const env={t:id=>native[id],createScopedLogger:()=>({info(){}}),showMessageDialog:opts=>{
    captured=opts;return Promise.resolve({response:1});
  },logFocusStateForExtraDebugging:()=>assert.fail('취소 후 로그 접근')};
  await vm.runInNewContext(runtime+'\nshowUploadLogsPrompt()',env);
  await Promise.resolve();
  assert.equal(captured.message,'데스크톱 로그를 보낼까요?');
  assert(captured.detail.includes('프로세스와 시스템 사양'));
  assert.deepEqual(Array.from(captured.buttons),['확인','취소']);
});
