export function installCatalog(translations) {
  if (location.origin !== 'https://app.v2.gather.town' || window !== window.top) return;
  const english = /^https:\/\/app\.v2\.gather\.town\/locales\/en-US\.[a-f0-9]{7,64}\.json$/;
  const originalFetch = window.fetch;
  window.fetch = function (input, ...args) {
    if (typeof input === 'string' && /^\/locales\/[a-z]{2}(?:-[A-Z]{2})?\.[a-f0-9]{7,64}\.json$/.test(input)) {
      input = input.replace(/^\/locales\/[^.]+/, '/locales/en-US');
    }
    return originalFetch.call(this, input, ...args);
  };
  const original = Response.prototype.json;
  Response.prototype.json = function () {
    const parsed = Reflect.apply(original, this, arguments);
    if (!english.test(this.url) || !this.ok || !this.headers.get('content-type')?.includes('application/json')) return parsed;
    return parsed.then(messages => {
      for (const [id, [source, korean]] of Object.entries(translations)) {
        if (messages?.[id] === source) messages[id] = korean;
      }
      return messages;
    });
  };
}
