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
assert.match(await page.text(),/<script\b[^>]*\bsrc="\/main\.bd5741780ffe8bd4\.js"/,'현재 로그인 페이지의 배포가 변경되었습니다');
const loader = await publicResponse('main.bd5741780ffe8bd4.js','3296574826f0d021343474230ed841144b49ebf0f7acc551a38da44d614618e5');
assert(loader.includes('fetch((e=I.Hg,`/locales/${(0,x.eG)(e)}.038a1cb67.json`))).json()'));
const catalog=JSON.parse(await publicResponse('locales/en-US.038a1cb67.json','960f20f72a8926f51e8b0b889f5195b469d5eaae894ef17835ecc309c22dff1e'));
const reviewed=JSON.parse(fs.readFileSync(new URL('../src/remote.json',import.meta.url)));
assert.equal(Object.keys(catalog).length,3620);
assert.deepEqual(Object.keys(reviewed).sort(),Object.keys(catalog).sort());
for (const [id,[english]] of Object.entries(reviewed)) assert.equal(catalog[id],english);
console.log(JSON.stringify({reviewed:Object.keys(reviewed).length,total:Object.keys(catalog).length}));
const components = await publicResponse('bundle.b6bef98c8d252aec.js','d356b67f1934205edbf9f07c62aa832cd760a8ba346b41fa2a5e3d61854e0f01');
for (const [slot,id,call] of [['placeholder','4841a72','y'],['tooltip','9ee4e97','eD'],['"aria-label"','Dismiss','c']]) {
  assert(components.includes(slot + ':(0,'+call+'.t)("'+id+'")'));
  assert(Object.hasOwn(reviewed,id));
}
const {checkSettingsComponent} = await import('../tests/settings-component.mjs');
await checkSettingsComponent(components);
