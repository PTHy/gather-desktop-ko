import * as asar from '@electron/asar';
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import {previewEntry} from './preview-entry.mjs';
import {localeEntry} from './locale-entry.mjs';
import {installLanguageSetting} from '../src/language-setting.mjs';
import {installCatalog} from '../src/catalog.mjs';

const [original, target, work, mode] = process.argv.slice(2);
if (!['preview','production','upgrade'].includes(mode) || fs.existsSync(target)) throw Error('새 임시 아카이브가 필요합니다');
const files = archive => asar.listPackage(archive).map(name => name.slice(1)).sort();
const unpacked = archive => files(archive).filter(name => {
  const stat = asar.statFile(archive, name, false);
  return stat.unpacked && !stat.files;
});
const resource = name => fs.readFileSync(new URL('../src/' + name, import.meta.url), 'utf8');
const external = unpacked(original);
asar.extractAll(original, work);
const locale = 'build/locales/en-US.local.json';
const preload = 'build/js/preload/appViewPreload.js';
const entry = 'build/js/entry.js';
const translated = JSON.parse(resource('native.json'));
const source = JSON.parse(asar.extractFile(original, locale));
if (Object.keys(source).length !== 73 || Object.keys(translated).length !== 73 ||
    Object.keys(source).some(id => !translated[id])) throw Error('네이티브 사전 불일치');
const koreanLocale = 'build/locales/ko.local.json';
fs.writeFileSync(path.join(work, koreanLocale), JSON.stringify(translated));
const office = 'build/locales/ko.office.json';
fs.writeFileSync(path.join(work, office), resource('remote.json'));
const script = '(' + installLanguageSetting.toString() + ')(window.gatherKoPreference);' +
  'if(window.gatherKoPreference.enabled)(' + installCatalog.toString() + ')(window.gatherKoPreference.catalog);';
const boot = resource('preload.cjs').replace('/*CATALOG_SCRIPT*/null', () => JSON.stringify(script));
fs.appendFileSync(path.join(work, preload), '\n' + boot);
let main = localeEntry(fs.readFileSync(path.join(work, entry), 'utf8'), mode === 'upgrade');
if (mode === 'preview') main = resource('preview.cjs') + '\n' + previewEntry(main);
fs.writeFileSync(path.join(work, entry), main);
process.chdir(path.dirname(work));
await asar.createPackageWithOptions(path.basename(work), target, {unpack:'{' + external.map(p => '**/' + p).join(',') + '}'});
const names = files(original);
if (JSON.stringify([...names,koreanLocale,office].sort()) !== JSON.stringify(files(target)) || JSON.stringify(external) !== JSON.stringify(unpacked(target))) throw Error('아카이브 파일 구성 불일치');
const modified = new Set([entry, preload]);
for (const name of names) {
  const stat = asar.statFile(original, name, false);
  if (stat.files || modified.has(name)) continue;
  if (stat.link !== asar.statFile(target, name, false).link || !asar.extractFile(original, name).equals(asar.extractFile(target, name))) throw Error('예기치 않은 파일 변경: ' + name);
}
console.log(crypto.createHash('sha256').update(asar.getRawHeader(target).headerString).digest('hex'));
