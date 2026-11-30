import {copyFile, mkdir, readFile, writeFile} from 'node:fs/promises';
import {resolve} from 'node:path';
import {fileURLToPath, pathToFileURL} from 'node:url';
import {installCatalog} from '../src/catalog.mjs';
import {installLanguageSetting} from '../src/language-setting.mjs';

function pagePreference() {
  const key = 'gather-desktop-ko.web.enabled';
  return {
    get enabled() { return localStorage.getItem(key) === '1'; },
    set(enabled) {
      if (enabled) localStorage.setItem(key, '1');
      else localStorage.removeItem(key);
    }
  };
}

function connectControls(preference) {
  chrome.runtime.onMessage.addListener((request, sender, reply) => {
    if (sender.id !== chrome.runtime.id) return;
    if (request?.type === 'set' && typeof request.enabled === 'boolean') {
      preference.set(request.enabled);
    } else if (request?.type !== 'get') {
      return;
    }
    reply({enabled: preference.enabled});
  });
}

export async function build(outputDir = new URL('../dist/web/', import.meta.url)) {
  const source = file => new URL(file, import.meta.url);
  const dictionary = JSON.parse(await readFile(source('../src/remote.json'), 'utf8'));
  const page = [
    '(() => {',
    `const preference = (${pagePreference})();`,
    `(${installLanguageSetting})(preference);`,
    `if (preference.enabled) (${installCatalog})(${JSON.stringify(dictionary)});`,
    '})();'
  ].join('\n');
  await mkdir(outputDir, {recursive: true});
  await Promise.all([
    ...['manifest.json', 'popup.html', 'popup.js'].map(file => copyFile(source(file), new URL(file, outputDir))),
    writeFile(new URL('page.js', outputDir), page),
    writeFile(new URL('controls.js', outputDir), `(${connectControls})((${pagePreference})());\n`)
  ]);
  return outputDir;
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const output = process.argv[2] ? pathToFileURL(resolve(process.argv[2]) + '/') : undefined;
  console.log(fileURLToPath(await build(output)));
}
