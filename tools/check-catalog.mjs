import fs from 'node:fs';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
const publicResponse = async (path, hash) => {
  const res = await fetch('https://app.v2.gather.town/'+path,{credentials:'omit',redirect:'error'});
  assert.equal(res.status,200);
  const bytes = Buffer.from(await res.arrayBuffer());
  assert.equal(createHash('sha256').update(bytes).digest('hex'),hash,'공개 리소스 변경');
  return bytes.toString();
};
const page = await fetch('https://app.v2.gather.town/signin',{credentials:'omit',redirect:'error'});
assert.equal(page.status,200);
assert.match(await page.text(),/<script\b[^>]*\bsrc="\/main\.618c7378dde9fbed\.js"/,'현재 로그인 페이지의 배포가 변경되었습니다');
const loader = await publicResponse('main.618c7378dde9fbed.js','e5122ec771fd6ae83ddb265140f12712c03880daf64e1a48b2a19336266a9f6b');
assert(loader.includes('fetch((e=I.Hg,`/locales/${(0,x.eG)(e)}.a91eb8e58.json`))).json()'));
const catalog=JSON.parse(await publicResponse('locales/en-US.a91eb8e58.json','960f20f72a8926f51e8b0b889f5195b469d5eaae894ef17835ecc309c22dff1e'));
const reviewed=JSON.parse(fs.readFileSync(new URL('../src/remote.json',import.meta.url)));
assert.equal(Object.keys(catalog).length,3620);
assert.deepEqual(Object.keys(reviewed).sort(),Object.keys(catalog).sort());
for (const [id,[english]] of Object.entries(reviewed)) assert.equal(catalog[id],english);
console.log(JSON.stringify({reviewed:Object.keys(reviewed).length,total:Object.keys(catalog).length}));
const components = await publicResponse('bundle.88a214e76597dc3d.js','0c59752113f39fafe743e1addf3c6f5b404e1b42761dfda755fe199eb11178d4');
for (const [slot,id,call] of [['placeholder','4841a72','y'],['tooltip','9ee4e97','eD'],['"aria-label"','Dismiss','c']]) {
  assert(components.includes(slot + ':(0,'+call+'.t)("'+id+'")'));
  assert(Object.hasOwn(reviewed,id));
}
const {checkSettingsComponent} = await import('../tests/settings-component.mjs');
await checkSettingsComponent(components);
