'use strict';
(() => {
  let hostOrigin = '*';
  let started = false;
  let lastHeight = 0;
  let resizePending = false;
  const send = (type, payload = {}) => window.parent.postMessage(
    { isStreamlitMessage: true, type, ...payload }, hostOrigin
  );
  const fit = () => {
    if (resizePending) return;
    resizePending = true;
    requestAnimationFrame(() => {
      resizePending = false;
      const box = document.body.getBoundingClientRect();
      const height = Math.max(320, Math.ceil(box.height) + 4);
      if (lastHeight !== height) {
        lastHeight = height;
        send('streamlit:setFrameHeight', { height });
      }
    });
  };
  const readScript = (src) => new Promise((resolve, reject) => {
    const script = document.createElement('script');
    script.src = src;
    script.onload = resolve;
    script.onerror = reject;
    document.head.append(script);
  });
  window.addEventListener('message', async (event) => {
    if (event.source !== window.parent || event.data?.type !== 'streamlit:render' || started) return;
    const snapshot = event.data.args?.snapshot;
    if (!snapshot || !Array.isArray(snapshot.data) || !Array.isArray(snapshot.geo)) return;
    started = true;
    hostOrigin = event.origin && event.origin !== 'null' ? event.origin : '*';
    window.PL = snapshot;
    window.plFetch = (path) => {
      const m = /^cities\/(index|\d{2})\.json$/.exec(path);
      const item = m && (m[1] === 'index' ? snapshot.index : snapshot.cities[m[1]]);
      return item ? Promise.resolve(item) : Promise.reject(Error('Unrecognized policy shard'));
    };
    try {
      await readScript('app.js');
      await readScript('analysis.js');
      await readScript('structure-metrics.js');
      await readScript('advanced-insights.js');
      await readScript('network.js');
      await readScript('insights.js');
      await readScript('municipal.js');
      new ResizeObserver(fit).observe(document.body);
      fit();
    } catch {
      document.querySelector('#map').innerHTML = '<p class="quiet">站点界面未载入。请刷新页面后重试。</p>';
      fit();
    }
  });
  send('streamlit:componentReady', { apiVersion: 1 });
  fit();
})();
