import assert from 'node:assert/strict';
import {parse, TYPE} from '@formatjs/icu-messageformat-parser';
import {IntlMessageFormat} from 'intl-messageformat';

function structure(nodes) {
  return nodes.filter(node => node.type !== TYPE.literal).map(node => {
    const signature = {...node};
    if (node.children) signature.children = structure(node.children);
    if (node.options) {
      signature.options = Object.fromEntries(Object.keys(node.options).sort().map(key =>
        [key, structure(node.options[key].value)]));
    }
    return signature;
  }).sort((a, b) => {
    const left = JSON.stringify(a);
    const right = JSON.stringify(b);
    return left < right ? -1 : left > right ? 1 : 0;
  });
}

function argumentsFor(nodes, locale) {
  const argumentsByName = new Map();
  const add = (name, values) => {
    const choices = argumentsByName.get(name) ?? new Set();
    for (const value of values) choices.add(value);
    argumentsByName.set(name, choices);
  };
  function visit(elements) {
    for (const node of elements) {
      switch (node.type) {
        case TYPE.argument:
          if (!argumentsByName.has(node.value)) add(node.value, []);
          break;
        case TYPE.tag:
          add(node.value, [chunks => '<' + node.value + '>' + chunks.join('') + '</' + node.value + '>']);
          visit(node.children);
          break;
        case TYPE.number:
          add(node.value, [42]);
          break;
        case TYPE.date:
        case TYPE.time:
          add(node.value, [new Date('2026-11-30T03:00:00Z')]);
          break;
        case TYPE.select:
          add(node.value, Object.keys(node.options).map(key => key === 'other' ? '__unlisted__' : key));
          break;
        case TYPE.plural: {
          const rules = new Intl.PluralRules(locale, {type:node.pluralType});
          const keys = Object.keys(node.options);
          for (const key of keys) {
            if (key.startsWith('=')) {
              add(node.value, [Number(key.slice(1))]);
            } else {
              const examples = [0, 1, 2, 3, 4, 5, 10, 11, 20, 21, 22, 23, 24, 25, 100, 101, 1.5];
              const value = examples.find(number => !keys.includes('=' + number) &&
                rules.select(number - node.offset) === key);
              if (value !== undefined) add(node.value, [value]);
            }
          }
          if (!argumentsByName.get(node.value)?.size) add(node.value, [137]);
          break;
        }
      }
      if (node.options) Object.values(node.options).forEach(option => visit(option.value));
    }
  }
  visit(nodes);
  let cases = [{}];
  for (const [name, choices] of argumentsByName) {
    const values = choices.size ? [...choices] : ['사용자 입력 Chat'];
    cases = cases.flatMap(previous => values.map(value => ({...previous, [name]:value})));
  }
  return cases;
}

export function checkMessage(id, source, translated) {
  const english = parse(source);
  const korean = parse(translated);
  assert.deepEqual(structure(korean), structure(english), id + ' ICU 구조');
  for (const [locale, ast] of [['en-US',english], ['ko-KR',korean]]) {
    const formatter = new IntlMessageFormat(ast, locale);
    for (const values of argumentsFor(ast, locale)) {
      assert.equal(typeof formatter.format(values), 'string', id + ' ' + locale);
    }
  }
}
