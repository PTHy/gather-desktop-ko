// The settings component, JSX runtime, and locale options in the reviewed Gather web build.
export function installLanguageSetting(preference) {
  const chunks = window.rspackChunkgather_browser ||= [];
  chunks.push([['gather-ko-language-setting'], {}, runtime => {
    const settingsId = 21254;
    const modules = runtime.m;
    if (!modules) return;
    function decorate(factory) {
      if (typeof factory !== 'function') return factory;
      const source = factory.toString();
      const markers = ['user.setSelectedLanguage(e)', 'eT=r(54380)', 'tG.D5.map(e=>e)',
        'eU=r(51769)', 'tG=r(79824)', 'eU.l6,{value:t,onChange:n,options:a}'];
      if (!markers.every(marker => source.includes(marker))) return factory;
      return function(module, exports, load) {
        const scopedLoad = new Proxy(load, {apply(target, receiver, args) {
          const original = Reflect.apply(target, receiver, args);
          if (args[0] !== 54380) return original;
          return {...original, Y(type, props, ...rest) {
            if (Array.isArray(props?.options) && props.options.length &&
                props.options[0] === load(79824).D5[0] && type === load(51769).l6) {
              const officialKorean = props.options.some(option => option.value === 'ko');
              if (!officialKorean || preference.enabled) {
                props = {...props, value: preference.enabled ? 'ko' : props.value,
                  options: officialKorean ? props.options : [...props.options, {value:'ko', label:'한국어', shortLabel:'한국어'}],
                  onChange: changeLanguage.bind(null, props.onChange, officialKorean)};
              }
            }
            return original.Y(type, props, ...rest);
          }};
        }});
        return factory.call(this, module, exports, scopedLoad);
      };
    }
    async function changeLanguage(original, officialKorean, value) {
      const localKorean = !officialKorean && value === 'ko';
      if (!localKorean && !preference.enabled) return original(value);
      if (localKorean && preference.enabled) return;
      if (!window.confirm('언어를 바꾸려면 Gather 화면을 다시 불러와야 합니다. 지금 변경할까요?')) return;
      if (!localKorean) await original(value);
      await preference.set(localKorean);
      window.location.reload();
    }
    let factory = decorate(modules[settingsId]);
    Object.defineProperty(modules, settingsId, {configurable:true, enumerable:true,
      get: () => factory, set: value => { factory = decorate(value); }});
  }]);
}
