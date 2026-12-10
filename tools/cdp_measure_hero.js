const http = require('http');

function getJson(url) {
  return new Promise((resolve, reject) => {
    http.get(url, (res) => {
      let data = '';
      res.on('data', (chunk) => { data += chunk; });
      res.on('end', () => { try { resolve(JSON.parse(data)); } catch (e) { reject(e); } });
    }).on('error', reject);
  });
}

async function waitForList() {
  for (let i = 0; i < 60; i += 1) {
    try { return await getJson('http://127.0.0.1:9222/json'); }
    catch (e) { await new Promise((r) => setTimeout(r, 250)); }
  }
  throw new Error('no devtools');
}

function wsConnect(url) {
  return new Promise((resolve, reject) => {
    const ws = new WebSocket(url);
    ws.onopen = () => resolve(ws);
    ws.onerror = reject;
  });
}

function send(ws, id, method, params) {
  return new Promise((resolve, reject) => {
    const handler = (event) => {
      const msg = JSON.parse(event.data);
      if (msg.id === id) {
        ws.removeEventListener('message', handler);
        if (msg.error) reject(new Error(JSON.stringify(msg.error)));
        else resolve(msg.result);
      }
    };
    ws.addEventListener('message', handler);
    ws.send(JSON.stringify({ id, method, params }));
  });
}

(async () => {
  const width = parseInt(process.argv[2] || '1440', 10);
  const height = parseInt(process.argv[3] || '1200', 10);
  const list = await waitForList();
  const page = list.find((item) => item.type === 'page');
  const ws = await wsConnect(page.webSocketDebuggerUrl);
  await send(ws, 1, 'Page.enable', {});
  await send(ws, 2, 'Runtime.enable', {});
  await send(ws, 3, 'Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: 1, mobile: width < 700 });
  await send(ws, 4, 'Page.navigate', { url: 'https://lumierann.ru/' });
  await new Promise((r) => setTimeout(r, 3500));

  const expr = `(() => {
    const img = document.querySelector('.hero__image');
    const hero = document.querySelector('.hero');
    const figure = document.querySelector('.hero__figure');
    const r = img.getBoundingClientRect();
    const hr = hero.getBoundingClientRect();
    const fr = figure.getBoundingClientRect();
    return {
      viewport: { w: innerWidth, h: innerHeight },
      image: { w: Math.round(r.width), h: Math.round(r.height), top: Math.round(r.top), bottom: Math.round(r.bottom) },
      figure: { h: Math.round(fr.height), bottom: Math.round(fr.bottom) },
      hero: { h: Math.round(hr.height), bottom: Math.round(hr.bottom) },
      natural: { w: img.naturalWidth, h: img.naturalHeight },
      cssMaxHeight: getComputedStyle(img).maxHeight,
      dpr: devicePixelRatio
    };
  })()`;
  const result = await send(ws, 5, 'Runtime.evaluate', { expression: expr, returnByValue: true });
  console.log(JSON.stringify(result.result.value, null, 2));
  ws.close();
  process.exit(0);
})().catch((e) => { console.error(e); process.exit(1); });
