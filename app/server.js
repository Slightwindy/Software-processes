/**
 * 宿舍智造局 · 服务端
 * 零依赖：仅使用 Node.js 内置模块（http / fs / path / crypto）
 * 数据：data/db.json（首次运行由 data/seed.js 生成，之后读写持久化）
 *
 * 启动：node app/server.js     默认 http://127.0.0.1:5178
 */
'use strict';

const http = require('http');
const fs = require('fs');
const path = require('path');
const crypto = require('crypto');

const ROOT = __dirname;
const DATA_DIR = path.join(ROOT, 'data');
const DB_FILE = path.join(DATA_DIR, 'db.json');
const PUBLIC_DIR = path.join(ROOT, 'public');
const PORT = Number(process.env.PORT || 5178);
// 默认监听所有网卡，手机连同一 Wi-Fi 即可访问；只想本机用时设 HOST=127.0.0.1
const HOST = process.env.HOST || '0.0.0.0';

/* ---------------------------------------------------------------- 工具函数 */

const now = () => Date.now();
const uid = (prefix) => `${prefix}${crypto.randomBytes(4).toString('hex')}`;
const clone = (v) => JSON.parse(JSON.stringify(v));

function readBody(req) {
  return new Promise((resolve, reject) => {
    let raw = '';
    req.on('data', (c) => {
      raw += c;
      if (raw.length > 1e6) reject(new Error('payload too large'));
    });
    req.on('end', () => {
      if (!raw) return resolve({});
      try {
        resolve(JSON.parse(raw));
      } catch (e) {
        reject(new Error('invalid json'));
      }
    });
    req.on('error', reject);
  });
}

const MIME = {
  '.html': 'text/html; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.svg': 'image/svg+xml',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.ico': 'image/x-icon',
  '.woff2': 'font/woff2',
};

/* ---------------------------------------------------------------- 数据层 */

let state = null;

function loadState() {
  if (fs.existsSync(DB_FILE)) {
    state = JSON.parse(fs.readFileSync(DB_FILE, 'utf8'));
    return;
  }
  const seed = require(path.join(DATA_DIR, 'seed.js'));
  state = seed.build();
  saveState();
}

let saveTimer = null;
function saveState() {
  clearTimeout(saveTimer);
  saveTimer = setTimeout(() => {
    const tmp = DB_FILE + '.tmp';
    fs.writeFileSync(tmp, JSON.stringify(state, null, 2), 'utf8');
    fs.renameSync(tmp, DB_FILE);
  }, 30);
}

function resetState() {
  delete require.cache[require.resolve(path.join(DATA_DIR, 'seed.js'))];
  const seed = require(path.join(DATA_DIR, 'seed.js'));
  state = seed.build();
  fs.writeFileSync(DB_FILE, JSON.stringify(state, null, 2), 'utf8');
}

/* ---------------------------------------------------------- 业务辅助函数 */

const memberCount = (dorm) => dorm.members.length;
const sceneById = (id) => state.scenes.find((s) => s.id === id);
const userById = (id) => state.users.find((u) => u.id === id);
const productById = (id) => state.products.find((p) => p.id === id);

function findDeviceByType(dorm, type) {
  return dorm.devices.find((d) => d.type === type);
}

function log(dorm, entry) {
  dorm.logs.unshift(Object.assign({ id: uid('log'), ts: now() }, entry));
  dorm.logs = dorm.logs.slice(0, 60);
}

/** 场景执行引擎：把场景动作作用到虚拟宿舍的设备上，并记录执行轨迹 */
function applyScene(scene, { triggeredBy = 'manual' } = {}) {
  const dorm = state.dorm;
  const trace = [];
  for (const action of scene.actions) {
    const device = action.deviceId
      ? dorm.devices.find((d) => d.id === action.deviceId)
      : findDeviceByType(dorm, action.deviceType);
    if (!device) {
      trace.push({ deviceType: action.deviceType, text: action.label || '设备未添加，已跳过', skipped: true });
      continue;
    }
    device.state = Object.assign({}, device.state, action.state || {});
    device.updatedAt = now();
    trace.push({ deviceId: device.id, deviceType: device.type, text: action.label || '' });
  }
  dorm.currentSceneId = scene.id;
  dorm.sceneStartedAt = now();
  dorm.sceneRunCount = (dorm.sceneRunCount || 0) + 1;
  dorm.lastTriggeredBy = triggeredBy;
  log(dorm, {
    kind: 'scene',
    sceneId: scene.id,
    sceneName: scene.name,
    text: `场景「${scene.name}」已执行，联动 ${trace.filter((t) => !t.skipped).length} 台设备`,
  });
  saveState();
  return trace;
}

function voteThreshold(dorm) {
  return Math.ceil(memberCount(dorm) / 2);
}

function evaluateVote(vote) {
  const dorm = state.dorm;
  const yes = vote.ballots.filter((b) => b.choice === 'yes').length;
  const no = vote.ballots.filter((b) => b.choice === 'no').length;
  const total = vote.ballots.length;
  vote.tally = { yes, no, total };
  vote.quorum = voteThreshold(dorm);
  vote.passed = total >= vote.quorum && yes > no;
  return vote;
}

function groupStatus(group) {
  const product = productById(group.productId);
  if (group.status !== 'ongoing') return group;
  if (group.members.length >= product.minMembers) {
    group.status = 'success';
    group.successAt = now();
    group.order = {
      id: uid('ord'),
      total: product.groupPrice * group.members.length,
      price: product.groupPrice,
      createdAt: now(),
    };
  }
  return group;
}

/* ------------------------------------------------------------- API 路由 */

const routes = [];
function route(method, pattern, handler) {
  routes.push({ method, pattern, handler });
}

route('GET', /^\/api\/bootstrap$/, () => {
  const dorm = state.dorm;
  const myScenes = state.scenes.filter((s) => s.authorId === state.me && s.dormId === dorm.id);
  const marketScenes = state.scenes.filter((s) => s.published && s.dormId !== dorm.id);
  const activeScene = dorm.currentSceneId ? sceneById(dorm.currentSceneId) : null;
  return {
    me: userById(state.me),
    users: state.users,
    dorm,
    activeScene,
    scenes: {
      mine: myScenes,
      market: marketScenes,
    },
    favorites: [...state.scenes.filter((s) => state.favorites.includes(s.id))],
    products: state.products,
    votes: state.votes.filter((v) => v.dormId === dorm.id).map(evaluateVote),
    groups: state.groups,
    notifications: state.notifications,
    meta: {
      serverTime: now(),
      votesNeeded: voteThreshold(dorm),
      version: '1.2.0',
    },
  };
});

route('POST', /^\/api\/reset$/, () => {
  resetState();
  return { ok: true };
});

/* ---- 设备 ---- */

route('POST', /^\/api\/devices$/, (m, body) => {
  const dorm = state.dorm;
  const type = String(body.type || '').trim();
  if (!type) throw httpError(400, '缺少设备类型');
  if (dorm.devices.some((d) => d.type === type && !body.allowDuplicate)) {
    throw httpError(409, '该类型设备已存在');
  }
  const device = Object.assign(
    { id: uid('dev'), type, name: body.name || type, room: body.room || '主区域', state: {}, addedBy: state.me, addedAt: now() },
    body.device || {}
  );
  dorm.devices.push(device);
  log(dorm, { kind: 'device', text: `添加设备「${device.name}」` });
  saveState();
  return device;
});

route('PATCH', /^\/api\/devices\/([\w-]+)$/, (m, body) => {
  const dorm = state.dorm;
  const device = dorm.devices.find((d) => d.id === m[1]);
  if (!device) throw httpError(404, '设备不存在');
  if (body.state) device.state = Object.assign({}, device.state, body.state);
  if (body.name) device.name = body.name;
  device.updatedAt = now();
  const label = body.state && 'on' in body.state ? (body.state.on ? '开启' : '关闭') : '调节';
  log(dorm, { kind: 'device', deviceId: device.id, deviceType: device.type, text: `手动${label}「${device.name}」` });
  saveState();
  return device;
});

route('DELETE', /^\/api\/devices\/([\w-]+)$/, (m) => {
  const dorm = state.dorm;
  const i = dorm.devices.findIndex((d) => d.id === m[1]);
  if (i < 0) throw httpError(404, '设备不存在');
  const [removed] = dorm.devices.splice(i, 1);
  log(dorm, { kind: 'device', text: `移除设备「${removed.name}」` });
  saveState();
  return { ok: true };
});

/* ---- 场景 ---- */

function normalizeScene(body, base) {
  const dorm = state.dorm;
  const actions = (body.actions || []).map((a) => ({
    deviceType: a.deviceType,
    deviceId: a.deviceId || undefined,
    state: a.state || {},
    label: a.label || '',
  }));
  return {
    id: (base && base.id) || uid('scene'),
    name: String(body.name || (base && base.name) || '未命名场景').slice(0, 24),
    description: String(body.description || (base && base.description) || ''),
    tags: body.tags || (base && base.tags) || [],
    cover: body.cover || (base && base.cover) || 'moon',
    authorId: (base && base.authorId) || state.me,
    dormId: dorm.id,
    published: base ? base.published : false,
    importedFrom: (base && base.importedFrom) || body.importedFrom || null,
    trigger: body.trigger || (base && base.trigger) || { type: 'manual', label: '手动触发' },
    conditions: body.conditions || (base && base.conditions) || [],
    actions,
    stats: (base && base.stats) || { likes: 0, favorites: 0, imports: 0, runs: 0 },
    createdAt: (base && base.createdAt) || now(),
    updatedAt: now(),
  };
}

route('POST', /^\/api\/scenes$/, (m, body) => {
  if (!body.name || !String(body.name).trim()) throw httpError(400, '请填写场景名称');
  if (!body.actions || !body.actions.length) throw httpError(400, '请至少添加一个设备动作');
  const scene = normalizeScene(body);
  state.scenes.push(scene);
  log(state.dorm, { kind: 'scene', sceneId: scene.id, sceneName: scene.name, text: `新建场景「${scene.name}」` });
  saveState();
  return scene;
});

route('PATCH', /^\/api\/scenes\/([\w-]+)$/, (m, body) => {
  const scene = sceneById(m[1]);
  if (!scene) throw httpError(404, '场景不存在');
  if (scene.authorId !== state.me) throw httpError(403, '只能修改自己创建的场景');
  Object.assign(scene, normalizeScene(body, scene));
  saveState();
  return scene;
});

route('POST', /^\/api\/scenes\/([\w-]+)\/(like|favorite)$/, (m) => {
  const scene = sceneById(m[1]);
  if (!scene) throw httpError(404, '场景不存在');
  const key = m[2] === 'like' ? 'likes' : 'favorites';
  const set = m[2] === 'like' ? 'likedScenes' : 'favorites';
  const list = state[set];
  const i = list.indexOf(scene.id);
  if (m[2] === 'like' && scene.authorId === state.me) throw httpError(400, '不能给自己点赞');
  if (i >= 0) {
    list.splice(i, 1);
    scene.stats[key] = Math.max(0, scene.stats[key] - 1);
    return { active: false, count: scene.stats[key] };
  }
  list.push(scene.id);
  scene.stats[key] += 1;
  saveState();
  return { active: true, count: scene.stats[key] };
});

route('POST', /^\/api\/scenes\/([\w-]+)\/publish$/, (m) => {
  const scene = sceneById(m[1]);
  if (!scene) throw httpError(404, '场景不存在');
  if (scene.authorId !== state.me) throw httpError(403, '只能发布自己的场景');
  scene.published = true;
  scene.publishedAt = now();
  log(state.dorm, { kind: 'scene', sceneId: scene.id, sceneName: scene.name, text: `场景「${scene.name}」已发布到场景集市` });
  saveState();
  return scene;
});

route('POST', /^\/api\/scenes\/([\w-]+)\/import$/, (m) => {
  const source = sceneById(m[1]);
  if (!source) throw httpError(404, '场景不存在');
  if (source.authorId === state.me && source.dormId === state.dorm.id) throw httpError(400, '这是你自己的场景');
  if (state.importedSceneIds.includes(source.id)) throw httpError(409, '该场景已导入过');
  const scene = normalizeScene(
    {
      name: source.name.length > 20 ? source.name.slice(0, 20) : source.name,
      description: source.description,
      tags: source.tags,
      cover: source.cover,
      trigger: clone(source.trigger),
      conditions: clone(source.conditions),
      actions: clone(source.actions),
      importedFrom: source.id,
    },
    { published: false, authorId: state.me, stats: { likes: 0, favorites: 0, imports: 0, runs: 0 } }
  );
  state.scenes.push(scene);
  state.importedSceneIds.push(source.id);
  source.stats.imports += 1;
  log(state.dorm, { kind: 'scene', sceneId: scene.id, sceneName: scene.name, text: `从集市导入场景「${source.name}」` });
  saveState();
  return scene;
});

route('POST', /^\/api\/scenes\/([\w-]+)\/run$/, (m) => {
  const scene = sceneById(m[1]);
  if (!scene) throw httpError(404, '场景不存在');
  const trace = applyScene(scene, { triggeredBy: 'manual' });
  scene.stats.runs = (scene.stats.runs || 0) + 1;
  return { ok: true, trace, dorm: state.dorm };
});

route('POST', /^\/api\/dorm\/stop$/, () => {
  state.dorm.currentSceneId = null;
  state.dorm.sceneStartedAt = null;
  log(state.dorm, { kind: 'scene', text: '已停止当前场景' });
  saveState();
  return state.dorm;
});

/* ---- 投票 ---- */

route('POST', /^\/api\/votes$/, (m, body) => {
  const dorm = state.dorm;
  if (!body.title || !String(body.title).trim()) throw httpError(400, '请填写提案内容');
  if (!body.deviceType) throw httpError(400, '请选择提案设备');
  const vote = {
    id: uid('vote'),
    dormId: dorm.id,
    title: String(body.title).slice(0, 40),
    proposerId: state.me,
    deviceType: body.deviceType,
    action: body.action || {},
    reason: body.reason || '',
    createdAt: now(),
    deadline: now() + (body.durationMinutes || 30) * 60000,
    ballots: [],
    status: 'ongoing',
  };
  state.votes.unshift(vote);
  log(dorm, { kind: 'vote', text: `发起投票「${vote.title}」` });
  saveState();
  return evaluateVote(vote);
});

route('POST', /^\/api\/votes\/([\w-]+)\/ballot$/, (m, body) => {
  const vote = state.votes.find((v) => v.id === m[1]);
  if (!vote) throw httpError(404, '投票不存在');
  if (vote.status !== 'ongoing') throw httpError(400, '投票已结束');
  const choice = body.choice;
  if (!['yes', 'no', 'abstain'].includes(choice)) throw httpError(400, '无效的选项');
  const exist = vote.ballots.find((b) => b.userId === state.me);
  if (exist) exist.choice = choice;
  else vote.ballots.push({ userId: state.me, choice, at: now() });
  evaluateVote(vote);
  if (vote.ballots.length === memberCount(state.dorm) && vote.status === 'ongoing') {
    vote.status = vote.passed ? 'passed' : 'rejected';
    vote.closedAt = now();
  }
  saveState();
  return vote;
});

route('POST', /^\/api\/votes\/([\w-]+)\/close$/, (m) => {
  const vote = state.votes.find((v) => v.id === m[1]);
  if (!vote) throw httpError(404, '投票不存在');
  evaluateVote(vote);
  vote.status = vote.passed ? 'passed' : 'rejected';
  vote.closedAt = now();
  if (vote.passed) {
    const device = findDeviceByType(state.dorm, vote.deviceType);
    if (device) {
      device.state = Object.assign({}, device.state, vote.action);
      device.updatedAt = now();
    }
    log(state.dorm, { kind: 'vote', deviceType: vote.deviceType, text: `投票通过，已执行「${vote.title}」` });
  }
  saveState();
  return vote;
});

/* ---- 拼团 ---- */

route('POST', /^\/api\/products\/([\w-]+)\/join$/, (m) => {
  const product = productById(m[1]);
  if (!product) throw httpError(404, '商品不存在');
  let group = state.groups.find((g) => g.productId === product.id && g.status === 'ongoing' && !g.members.includes(state.me));
  if (state.groups.some((g) => g.productId === product.id && g.members.includes(state.me))) {
    throw httpError(409, '你已经在拼团中');
  }
  if (!group) {
    group = {
      id: uid('grp'),
      productId: product.id,
      leaderId: state.me,
      members: [state.me],
      status: 'ongoing',
      createdAt: now(),
    };
    state.groups.push(group);
  } else {
    group.members.push(state.me);
  }
  groupStatus(group);
  log(state.dorm, { kind: 'group', text: `参与「${product.name}」拼团，${group.members.length}/${product.minMembers} 人` });
  saveState();
  return group;
});

/* --------------------------------------------------------------- HTTP */

function httpError(status, message) {
  const e = new Error(message);
  e.status = status;
  return e;
}

function sendJson(res, status, payload) {
  const body = JSON.stringify(payload);
  res.writeHead(status, {
    'Content-Type': 'application/json; charset=utf-8',
    'Cache-Control': 'no-store',
    'Content-Length': Buffer.byteLength(body),
  });
  res.end(body);
}

function serveStatic(req, res) {
  let urlPath = decodeURIComponent(req.url.split('?')[0]);
  if (urlPath === '/') urlPath = '/index.html';
  const filePath = path.join(PUBLIC_DIR, path.normalize(urlPath).replace(/^(\.\.[/\\])+/, ''));
  if (!filePath.startsWith(PUBLIC_DIR)) {
    res.writeHead(403);
    return res.end('forbidden');
  }
  fs.readFile(filePath, (err, data) => {
    if (err) {
      res.writeHead(404, { 'Content-Type': 'text/plain; charset=utf-8' });
      return res.end('404 not found');
    }
    res.writeHead(200, {
      'Content-Type': MIME[path.extname(filePath).toLowerCase()] || 'application/octet-stream',
      'Cache-Control': 'no-cache',
    });
    res.end(data);
  });
}

const server = http.createServer(async (req, res) => {
  res.setHeader('Access-Control-Allow-Origin', '*');
  res.setHeader('Access-Control-Allow-Headers', 'Content-Type');
  res.setHeader('Access-Control-Allow-Methods', 'GET,POST,PATCH,DELETE,OPTIONS');
  if (req.method === 'OPTIONS') {
    res.writeHead(204);
    return res.end();
  }

  const urlPath = req.url.split('?')[0];
  if (!urlPath.startsWith('/api/')) return serveStatic(req, res);

  // POST 与 PATCH 互通，方便前端统一用 POST 提交局部更新
  const matched =
    routes.find((r) => r.method === req.method && r.pattern.test(urlPath)) ||
    (req.method === 'POST' ? routes.find((r) => r.method === 'PATCH' && r.pattern.test(urlPath)) : null);
  if (!matched) return sendJson(res, 404, { error: '接口不存在' });

  try {
    const body = ['POST', 'PATCH', 'PUT'].includes(req.method) ? await readBody(req) : {};
    const m = urlPath.match(matched.pattern);
    const result = await matched.handler(m, body, req);
    sendJson(res, 200, result);
  } catch (e) {
    sendJson(res, e.status || 500, { error: e.message || '服务器内部错误' });
  }
});

loadState();
server.listen(PORT, HOST, () => {
  console.log(`宿舍智造局 服务已启动`);
  console.log(`  本机访问: http://127.0.0.1:${PORT}`);
  const nets = require('os').networkInterfaces();
  Object.keys(nets).forEach((name) => {
    (nets[name] || []).forEach((net) => {
      if (net && net.family === 'IPv4' && !net.internal) {
        console.log(`  手机访问（同一 Wi-Fi）: http://${net.address}:${PORT}   [${name}]`);
      }
    });
  });
  console.log(`数据文件: ${DB_FILE}`);
});

module.exports = { server, resetState };
