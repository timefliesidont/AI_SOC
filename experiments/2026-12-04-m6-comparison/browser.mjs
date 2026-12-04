import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { mkdtemp, readFile, readdir } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { setTimeout as delay } from 'node:timers/promises';

const [chrome, address = 'http://127.0.0.1:5179/'] = process.argv.slice(2);
const app = new URL(address);
assert(app.hostname === '127.0.0.1' && app.protocol === 'http:');
const profile = await mkdtemp(join(tmpdir(), 'ai-soc-browser-'));
const child = spawn(chrome, ['--headless', '--disable-background-networking', '--no-first-run',
  '--remote-debugging-port=0', `--user-data-dir=${profile}`, 'about:blank'], { stdio: 'ignore' });

async function until(check, message) {
  const deadline = Date.now() + 60_000;
  while (Date.now() < deadline) {
    if (child.exitCode !== null) throw new Error(`Chromium exited with status ${child.exitCode}`);
    const result = await check();
    if (result) return result;
    await delay(150);
  }
  throw new Error(message);
}

let socket;
try {
  const port = await until(async () => {
    try {
      return (await readFile(join(profile, 'DevToolsActivePort'), 'utf8')).split('\n')[0];
    } catch (err) {
      if (err.code !== 'ENOENT') throw err;
    }
  }, 'Chromium did not start');
  const targets = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
  socket = new WebSocket(targets.find(target => target.type === 'page').webSocketDebuggerUrl);
  await new Promise((resolve, reject) => {
    socket.addEventListener('open', resolve, { once: true });
    socket.addEventListener('error', reject, { once: true });
  });

  let nextID = 0;
  const pending = new Map();
  socket.addEventListener('message', event => {
    const { id, result, error } = JSON.parse(event.data);
    const callback = pending.get(id);
    if (callback) {
      pending.delete(id);
      callback(error, result);
    }
  });
  function send(method, params = {}) {
    const id = ++nextID;
    return new Promise((resolve, reject) => {
      pending.set(id, (error, result) => error ? reject(new Error(error.message)) : resolve(result));
      socket.send(JSON.stringify({ id, method, params }));
    });
  }
  async function evalPage(expression) {
    const response = await send('Runtime.evaluate', { expression, returnByValue: true });
    if (response.exceptionDetails) throw new Error(response.exceptionDetails.exception?.description || 'Page expression failed');
    return response.result.value;
  }
  async function waitFor(selector) {
    await until(async () => {
      try {
        return await evalPage(`Boolean(document.querySelector(${JSON.stringify(selector)}))`);
      } catch (error) {
        if (!/context|navigat/i.test(error.message)) throw error;
      }
    }, `Missing rendered element ${selector}`);
  }
  const dimensions = [];
  async function checkLayout(width, height) {
    await send('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: 1, mobile: false });
    const rendered = await evalPage(`JSON.stringify({
      viewport: document.documentElement.clientWidth,
      page: document.documentElement.scrollWidth,
      cells: [...document.querySelectorAll('.comparison-table td a')].map(link => link.textContent.trim())
    })`);
    const { viewport, page, cells } = JSON.parse(rendered);
    assert.equal(viewport, width);
    assert.equal(page, viewport);
    assert.deepEqual(cells, Array(4).fill('20 / 20 slots'));
    dimensions.push([width, height]);
  }

  await send('Page.navigate', { url: app.href });
  await waitFor('button.compare-button');
  await evalPage(`document.querySelector('select[name=withhold]').value = 'aminer';
    document.querySelector('button.compare-button').click()`);
  await waitFor('.comparison-table');
  await checkLayout(1440, 900);
  await checkLayout(390, 844);
  await evalPage(`document.querySelector('.comparison-table tbody tr:last-child td:last-child a').click()`);
  await waitFor('.comparison-table tbody tr:last-child td:last-child [aria-current]');
  assert.equal(await evalPage('document.querySelectorAll(".timeline-row").length'), 20);

  const memberLink = await evalPage(`[...document.querySelectorAll('.timeline-row')]
    .find(row => /\\b[2-9] records|[0-9]{2,} records/.test(row.querySelector('.event-meta').textContent))
    .querySelector('.event-link').href`);
  assert.equal(new URL(memberLink).origin, app.origin);
  await send('Page.navigate', { url: memberLink });
  await waitFor('details.members ol li:nth-child(2) a');
  const prior = await evalPage('new URL(location.href).searchParams.get("record")');
  await evalPage(`document.querySelector('details.members').open = true;
    [...document.querySelectorAll('details.members ol a')].find(link => link.getAttribute('aria-current') !== 'true').click()`);
  await until(async () => await evalPage('new URL(location.href).searchParams.get("record")') !== prior,
              'The group member citation did not change');
  await waitFor('#source pre');

  await send('Browser.setDownloadBehavior', { behavior: 'allow', downloadPath: profile });
  await evalPage('document.querySelector("a.export").click()');
  const filename = await until(async () => (await readdir(profile)).find(name => /^comparison-.+\.json$/.test(name)),
                              'Browser did not download the comparison export');
  const exported = JSON.parse(await readFile(join(profile, filename), 'utf8'));
  assert.equal(exported.case.case_id, 'fox-later');
  assert.equal(exported.withheld_detector, 'aminer');
  assert.equal(exported.runs.length, 4);
  assert(exported.runs.every(run => run.status === 'success' && run.selected_count === 20));
  console.log(JSON.stringify({ chromium: (await send('Browser.getVersion')).product, dimensions,
    selected_group_member: true, exported_runs: exported.runs.length,
    comparison_id: exported.comparison_id, comparison_fingerprint: exported.config_fingerprint }));
} finally {
  socket?.close();
  child.kill();
}
