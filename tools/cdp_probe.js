const http = require('http');

function getJson(url) {
  return new Promise((resolve, reject) => {
    http.get(url, (res) => {
      let data = '';
      res.on('data', (chunk) => { data += chunk; });
      res.on('end', () => {
        try { resolve(JSON.parse(data)); } catch (e) { reject(e); }
      });
    }).on('error', reject);
  });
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

async function waitForList() {
  for (let i = 0; i < 60; i += 1) {
    try {
      return await getJson('http://127.0.0.1:9222/json');
    } catch (error) {
      await new Promise((resolve) => setTimeout(resolve, 250));
    }
  }
  throw new Error('Chrome DevTools endpoint is not available');
}

(async () => {
  const target = process.argv[2];
  const list = await waitForList();
  const page = list.find((item) => item.type === 'page');
  if (!page) throw new Error('No page target');

  const ws = await wsConnect(page.webSocketDebuggerUrl);
  await send(ws, 1, 'Page.enable', {});
  await send(ws, 2, 'Runtime.enable', {});
  await send(ws, 3, 'Emulation.setDeviceMetricsOverride', {
    width: parseInt(target || '390', 10),
    height: 900,
    deviceScaleFactor: 1,
    mobile: true,
  });
  await send(ws, 4, 'Page.navigate', { url: process.argv[3] || 'https://lumierann.ru/' });

  await new Promise((resolve) => setTimeout(resolve, 4000));

  const expression = `(() => {
    const vw = document.documentElement.clientWidth;
    const all = [...document.querySelectorAll('body *')];
    const overflow = all.filter(el => {
      const r = el.getBoundingClientRect();
      const style = getComputedStyle(el);
      if (style.position === 'fixed' || style.display === 'none') return false;
      return r.right > vw + 1;
    }).slice(0, 25).map(el => {
      const r = el.getBoundingClientRect();
      return {
        tag: el.tagName,
        cls: (el.className && el.className.toString ? el.className.toString() : '').slice(0, 90),
        left: Math.round(r.left),
        right: Math.round(r.right),
        width: Math.round(r.width),
        text: (el.textContent || '').trim().slice(0, 40)
      };
    });
    const container = document.querySelector('.hero .container');
    const title = document.querySelector('.hero__title');
    return {
      vw,
      scrollWidth: document.documentElement.scrollWidth,
      bodyScrollWidth: document.body.scrollWidth,
      meta: document.querySelector('meta[name=viewport]') && document.querySelector('meta[name=viewport]').content,
      container: container ? getComputedStyle(container).width : null,
      titleSize: title ? getComputedStyle(title).fontSize : null,
      titleWidth: title ? Math.round(title.getBoundingClientRect().width) : null,
      overflow
    };
  })()`;

  const result = await send(ws, 5, 'Runtime.evaluate', { expression, returnByValue: true });
  console.log(JSON.stringify(result.result.value, null, 2));
  ws.close();
  process.exit(0);
})().catch((error) => {
  console.error(error);
  process.exit(1);
});
