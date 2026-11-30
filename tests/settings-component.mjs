import assert from 'node:assert/strict';
import vm from 'node:vm';
import {installLanguageSetting} from '../src/language-setting.mjs';

export async function checkSettingsComponent(bundle) {
  const context = vm.createContext({self:{}});
  vm.runInContext(bundle, context);
  const factory = context.self.rspackChunkgather_browser[0][1][21254].toString();
  const start = factory.indexOf('function({hideDivider:e}={}){let t=eB.eF.user.selectedLanguage');
  const end = factory.indexOf(');var tz=', start);
  assert(start > 0 && end > start);
  const component = factory.slice(start,end);
  const options = [{value:'en-US',label:'English'},{value:'fr',label:'Français'}];
  const selector = Symbol();
  const renders = [];
  const jsx = (type,props) => { if (type === selector) renders.push(props); };
  const load = id => ({54380:{Y:jsx,FD:jsx},79824:{D5:options},51769:{l6:selector}})[id];
  const accountWrites = [];
  const localWrites = [];
  let accepted = true;
  let reloads = 0;
  const user = {selectedLanguage:'en-US',setSelectedLanguage:async v=>{accountWrites.push(v);}};
  const preference = {enabled:false,set:async v=>{preference.enabled=v;localWrites.push(v);}};
  Object.assign(context,{window:{confirm:()=>accepted, location:{reload:()=>reloads++}},
    eB:{eF:{user}},eO:{useRef:()=>({}),useEffect(){}},tL:{z6:()=>0},tV:{Hg:0},tG:{D5:options},
    eX:{},eD:{t:id=>id},e$:{i:{}},eU:{l6:selector},preference});
  vm.runInContext('('+installLanguageSetting.toString()+')(preference)',context);
  const runtime = {m:{}};
  context.window.rspackChunkgather_browser[0][2](runtime);
  const imports = ['eT=r(54380)','eU=r(51769)','tG=r(79824)'];
  for (const statement of imports) assert(factory.includes(statement));
  runtime.m[21254] = vm.runInContext('(function(module,exports,r){const ' +
    imports.join(',') + ';return ('+component+')();})',context);
  const render = () => {runtime.m[21254]({}, {}, load);return renders.at(-1);};
  assert.deepEqual(Array.from(render().options,x=>x.value),['en-US','fr','ko']);
  accepted=false;
  await render().onChange('ko');
  assert.deepEqual(localWrites,[]);
  accepted=true;
  await render().onChange('ko');
  assert.equal(render().value,'ko');
  assert.deepEqual(accountWrites,[]);
  await render().onChange('en-US');
  assert.equal(render().value,'en-US');
  assert.deepEqual(accountWrites,['en-US']);
  assert.deepEqual(localWrites,[true,false]);
  assert.equal(reloads,2);
  options.push({value:'ko',label:'한국어'});
  await render().onChange('ko');
  assert.deepEqual(Array.from(render().options,x=>x.value),['en-US','fr','ko']);
  assert.deepEqual(accountWrites,['en-US','ko']);
  assert.equal(reloads,2);
  preference.enabled=true;
  await render().onChange('fr');
  assert.equal(preference.enabled,false);
  assert.equal(accountWrites.at(-1),'fr');
  assert.equal(reloads,3);
  console.log('공개 설정 컴포넌트의 한국어 선택·취소·영어 복귀 및 계정 쓰기 분리 통과');
}
