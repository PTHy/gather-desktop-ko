export function installCatalog(url, translations) {
  if (location.origin !== 'https://app.v2.gather.town' || window !== window.top) return;
  const original = Response.prototype.json;
  Response.prototype.json = function () {
    const parsed = Reflect.apply(original, this, arguments);
    if (this.url !== url || !this.ok || !this.headers.get('content-type')?.includes('application/json')) return parsed;
    return parsed.then(messages => {
      for (const [id, [english, korean]] of Object.entries(translations)) {
        if (messages?.[id] === english) messages[id] = korean;
      }
      return messages;
    });
  };
}
