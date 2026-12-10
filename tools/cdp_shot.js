const fs = require('fs');
const http = require('http');

function getJson(url) {
  return new Promise((resolve, reject) => {
    http.get(url, (res) => {
      let data = '';
      res.on('data', (chunk) => { data += chunk; });
      res.on('end', () => {
        try { resolve(JSON.parse(data)); } catch (error) { reject(error); }
      });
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
  const width = parseInt(process.argv[2] || '390', 10);
  const url = process.argv[3] || 'https://lumierann.ru/';
  const out = process.argv[4] || 'shot.png';
  const mobile = width < 700;

  const list = await waitForList();
  const page = list.find((item) => item.type === 'page');
  const ws = await wsConnect(page.webSocketDebuggerUrl);

  await send(ws, 1, 'Page.enable', {});
  await send(ws, 2, 'Emulation.setDeviceMetricsOverride', {
    width,
    height: 900,
    deviceScaleFactor: 1,
    mobile,
  });
  await send(ws, 3, 'Page.navigate', { url });
  await new Promise((resolve) => setTimeout(resolve, 2500));

  const scrollScript = `(async () => {
    const step = Math.max(400, Math.floor(window.innerHeight * 0.8));
    for (let y = 0; y < document.body.scrollHeight; y += step) {
      window.scrollTo(0, y);
      await new Promise((resolve) => setTimeout(resolve, 120));
    }
    window.scrollTo(0, 0);
    await new Promise((resolve) => setTimeout(resolve, 400));
  })()`;
  await send(ws, 31, 'Runtime.evaluate', { expression: scrollScript, awaitPromise: true });
  await new Promise((resolve) => setTimeout(resolve, 1200));

  const metrics = await send(ws, 4, 'Page.getLayoutMetrics', {});
  const size = metrics.cssContentSize || metrics.contentSize;
  const height = Math.min(Math.ceil(size.height), 20000);

  const shot = await send(ws, 5, 'Page.captureScreenshot', {
    format: 'png',
    captureBeyondViewport: true,
    clip: { x: 0, y: 0, width, height, scale: 1 },
  });

  fs.writeFileSync(out, Buffer.from(shot.data, 'base64'));
  console.log(`saved ${out} ${width}x${height}`);
  ws.close();
  process.exit(0);
})().catch((error) => {
  console.error(error);
  process.exit(1);
});
