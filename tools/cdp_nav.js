const http = require('http');

function getJson(url) {
  return new Promise((resolve, reject) => {
    http.get(url, (res) => {
      let data = '';
      res.on('data', (chunk) => { data += chunk; });
      res.on('end', () => { try { resolve(JSON.parse(data)); } catch (error) { reject(error); } });
    }).on('error', reject);
  });
}

async function waitForList() {
  for (let i = 0; i < 60; i += 1) {
    try { return await getJson('http://127.0.0.1:9222/json'); }
    catch (error) { await new Promise((resolve) => setTimeout(resolve, 250)); }
  }
  throw new Error('Chrome DevTools endpoint is not available');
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
  const list = await waitForList();
  const page = list.find((item) => item.type === 'page');
  const ws = await wsConnect(page.webSocketDebuggerUrl);
  await send(ws, 1, 'Page.enable', {});
  await send(ws, 2, 'Runtime.enable', {});
  await send(ws, 3, 'Emulation.setDeviceMetricsOverride', { width: 390, height: 844, deviceScaleFactor: 1, mobile: true });
  await send(ws, 4, 'Page.navigate', { url: 'https://lumierann.ru/' });
  await new Promise((resolve) => setTimeout(resolve, 3500));

  const before = await send(ws, 5, 'Runtime.evaluate', {
    expression: `(() => { const n=document.querySelector('[data-nav]'); return {display:getComputedStyle(n).display, expanded:document.querySelector('[data-nav-toggle]').getAttribute('aria-expanded')}; })()`,
    returnByValue: true,
  });
  await send(ws, 6, 'Runtime.evaluate', { expression: `document.querySelector('[data-nav-toggle]').click()` });
  await new Promise((resolve) => setTimeout(resolve, 400));
  const after = await send(ws, 7, 'Runtime.evaluate', {
    expression: `(() => { const n=document.querySelector('[data-nav]'); return {display:getComputedStyle(n).display, expanded:document.querySelector('[data-nav-toggle]').getAttribute('aria-expanded'), body:document.body.className}; })()`,
    returnByValue: true,
  });

  console.log('before:', JSON.stringify(before.result.value));
  console.log('after:', JSON.stringify(after.result.value));
  ws.close();
  process.exit(0);
})().catch((error) => { console.error(error); process.exit(1); });
