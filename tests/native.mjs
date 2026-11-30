import assert from 'node:assert/strict';
import {spawn, execFileSync} from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {randomUUID} from 'node:crypto';
import {once} from 'node:events';
import {setTimeout as delay} from 'node:timers/promises';
import {fileURLToPath} from 'node:url';
const app = process.env.GATHER_KO_PREVIEW_APP || fileURLToPath(new URL('../dist/Gather Korean Preview.app', import.meta.url));
const plist = key => execFileSync('/usr/libexec/PlistBuddy',['-c','Print :' + key,app + '/Contents/Info.plist'],{encoding:'utf8'}).trim();
assert.equal(plist('CFBundleIdentifier'),'com.gather.GatherV2.KoreanPreviewIsolated');
const readHandler = () => execFileSync('python3',[fileURLToPath(new URL('./read-handler.py',import.meta.url))],{encoding:'utf8'}).trim();
const originalHandler = readHandler();
const run = randomUUID();
const profile = path.join(os.homedir(),'Library/Application Support/GatherV2-KoreanTest-' + run);
assert(!fs.existsSync(profile));
async function until(fn, message) {
  for (let i=0;i<180;i++) {
    const value = await fn();
    if (value) return value;
    await delay(250);
  }
  throw Error(message);
}
async function connect(url) {
  const socket = new WebSocket(url);
  await once(socket,'open');
  let id = 0;
  return {socket, async send(method, params={}) {
    const expected = ++id;
    return new Promise((resolve,reject) => {
      const timer = setTimeout(() => reject(Error(method + ' 시간 초과')),5000);
      socket.onmessage = event => {
        const data = JSON.parse(event.data);
        if (data.id !== expected) return;
        clearTimeout(timer);
        if (data.error) reject(Error(method + ' 실패'));
        else resolve(data.result);
      };
      socket.send(JSON.stringify({id:expected,method,params}));
    });
  }};
}
async function launch(reload) {
  const active = path.join(profile,'DevToolsActivePort');
  fs.rmSync(active,{force:true});
  fs.rmSync(path.join(profile,'menu-verified'),{force:true});
  const child = spawn(app + '/Contents/MacOS/GatherV2',['--user-data-dir='+profile],{
    stdio:['ignore','ignore','pipe'],env:{...process.env,GATHER_KO_TEST_RUN:run,GATHER_KO_BACKGROUND_TEST:'1',GATHER_KO_TEST_PORT:'0'}
  });
  child.stderr.on('data', chunk => {
    for (const label of ['SyntaxError','TypeError','ReferenceError','Code signature','DevTools listening','Unable to find helper app','Uncaught Exception','Invalid signature',"GPU process isn't usable"]) {
      if (chunk.toString().includes(label)) console.error(label);
    }
  });
  const ended = once(child,'exit');
  let browser, page;
  try {
    const [port, browserPath] = await until(() => {
      assert.equal(child.exitCode,null,'시험판 조기 종료');
      if (!fs.existsSync(active)) return;
      const lines = fs.readFileSync(active,'utf8').trim().split('\n');
      if (lines.length === 2) return lines;
    },'전용 디버그 포트 생성 실패');
    assert.match(port,/^\d+$/);
    assert.match(browserPath,/^\/devtools\/browser\/[a-f0-9-]+$/);
    const owner = execFileSync('/usr/sbin/lsof',['-nP','-a','-p',String(child.pid),'-iTCP:'+port,'-sTCP:LISTEN','-Fn'],{encoding:'utf8'});
    assert(owner.includes('n127.0.0.1:'+port));
    const root = '127.0.0.1:' + port;
    browser = await connect('ws://'+root+browserPath);
    const target = await until(async () => {
      const pages = await (await fetch('http://'+root+'/json/list')).json();
      return pages.find(p=>p.type==='page' && URL.canParse(p.url) && new URL(p.url).origin === 'https://app.v2.gather.town' && new URL(p.url).pathname === '/signin');
    },'로그인 뷰 대기 시간 초과');
    const ws = new URL(target.webSocketDebuggerUrl);
    assert.equal(ws.host,root);
    page = await connect(ws.href);
    const evaluate = async expression => (await page.send('Runtime.evaluate',{expression,returnByValue:true})).result.value;
    const loadedCatalog = () => performance.getEntriesByType('resource').map(item => new URL(item.name))
      .find(url => url.origin === location.origin && /^\/locales\/en-US\.[a-f0-9]{7,64}\.json$/.test(url.pathname))?.href;
    let evidence;
    const check = async () => until(async () => {
      const state = await evaluate(`({
        bridge:window._electron_interop?.getAppInfoV2()?.desktopAppVersion,
        labels:['오피스에 로그인하거나 계정을 만드세요','Google로 계속하기','SSO로 계속하기','이메일로 로그인'].map((text,i)=>
          Array.from(document.querySelectorAll(i===0?'h1':'button')).some(el=>el.textContent.trim()===text)),
        hook:Response.prototype.json.toString().includes('translations'),
        catalog:Boolean((${loadedCatalog})()),
        path:location.pathname
      })`);
      evidence = state && {bridge:state.bridge==='0.70.4',signIn:state.path==='/signin',labels:state.labels,hook:state.hook,catalog:state.catalog};
      return state?.path === '/signin' && state.bridge === '0.70.4' && state.labels.every(Boolean) && state.catalog;
    },'네이티브 브리지 또는 로그인 번역 4개 검증 실패').catch(error=>{console.error(evidence); throw error;});
    if (reload) {
      await until(async () => (await evaluate('typeof window.gatherKoPreference')) === 'object','언어 설정 브리지 대기');
      assert.equal(await evaluate('window.gatherKoPreference.enabled'),false);
      await until(async () => await evaluate(`(() => {
        const chunks = window.rspackChunkgather_browser;
        if (!chunks || chunks.push === Array.prototype.push) return false;
        let installed = false;
        chunks.push([['gather-ko-settings-test'],{},runtime=>{
          installed = typeof Object.getOwnPropertyDescriptor(runtime.m,21254)?.set === 'function';
        }]);
        return installed;
      })()`),'공식 웹 런타임의 언어 설정 연결 실패');
      await page.send('Runtime.evaluate',{expression:'window.gatherKoPreference.set(true)',awaitPromise:true});
      await page.send('Page.reload',{ignoreCache:true});
    }
    await check();
    const pairs = JSON.parse(fs.readFileSync(new URL('../src/remote.json',import.meta.url)));
    assert.equal(Object.keys(pairs).length,3620);
    const expected = Object.fromEntries(Object.entries(pairs).map(([key,[,translation]])=>[key,translation]));
    const catalogCheck = await page.send('Runtime.evaluate',{
      expression:`(async () => {
        const response = await fetch((${loadedCatalog})(),{credentials:'omit'});
        const data = await response.json();
        return Object.keys(data).length === 3620 && Object.entries(${JSON.stringify(expected)}).every(([id,text])=>data[id]===text);
      })()`, awaitPromise:true,returnByValue:true
    });
    assert.equal(catalogCheck.result.value,true,'실제 네이티브 렌더러의 3,620개 사전 키');
    if (reload) {
      const time = await evaluate('performance.timeOrigin');
      await page.send('Page.reload',{ignoreCache:true});
      await until(async () => (await evaluate('performance.timeOrigin')) > time,'새 문서 로드 실패');
      await check();
    }
    await until(()=>fs.existsSync(path.join(profile,'menu-verified')),'네이티브 메뉴 검증 실패');
    if (!reload) {
      assert.equal(await evaluate('window.gatherKoPreference.enabled'),true);
      await page.send('Runtime.evaluate',{expression:'window.gatherKoPreference.set(false)',awaitPromise:true});
      await page.send('Page.reload',{ignoreCache:true});
      await until(async () => await evaluate(`window.gatherKoPreference?.enabled === false && document.querySelector('h1')?.textContent?.includes('Sign')`),'영어 로그인 화면 복귀 실패');
    }
    fs.writeFileSync(path.join(profile,'request-quit'),'');
    const result = await until(()=>child.exitCode!==null || child.signalCode,'시험판 종료 실패');
    assert(result);
    assert.equal(child.exitCode,0);
    return child.pid;
  } finally {
    page?.socket.close(); browser?.socket.close();
    if (child.exitCode === null && !child.signalCode) child.kill('SIGKILL');
    await ended;
  }
}
try {
  const first = await launch(true);
  const second = await launch(false);
  assert.notEqual(first,second);
  assert.equal(readHandler(),originalHandler,'gather2 기본 핸들러 변경');
  console.log('네이티브 사전 3,620키·로그인 4문구·메뉴 3문구·브리지·새로고침·재실행·정상 종료 통과');
} finally {
  fs.rmSync(profile,{recursive:true,force:true,maxRetries:12,retryDelay:250});
}
