/* ============================================================
   宿舍智造局 · 前端单页应用
   路由：hash 路由，无框架，直接操作 DOM
   ============================================================ */
'use strict';

const $ = (sel) => document.querySelector(sel);
const icon = (name, cls = '') => `<svg class="icon ${cls}" aria-hidden="true"><use href="#ic-${name}"></use></svg>`;

const appEl = $('#app');
const toastEl = $('#toast');
const sheetEl = $('#sheet');
const maskEl = $('#sheetMask');

/* 把小部件挂进手机容器，保证弹层定位正确 */
if (!document.body.classList.contains('capture')) document.body.classList.add('desktop');

const TYPE = {
  light: { ic: 'light', tint: 'tint-amber', color: '#d97706' },
  ac: { ic: 'ac', tint: 'tint-sky', color: '#0284c7' },
  curtain: { ic: 'curtain', tint: 'tint-violet', color: '#7c3aed' },
  socket: { ic: 'socket', tint: 'tint-mint', color: '#0f9d76' },
  speaker: { ic: 'speaker', tint: 'tint-rose', color: '#e11d48' },
  vacuum: { ic: 'vacuum', tint: 'tint-indigo', color: '#5c5ce0' },
};

const COVER = {
  moon: { cls: 'cover-moon', ic: 'moon' },
  book: { cls: 'cover-book', ic: 'book' },
  bolt: { cls: 'cover-bolt', ic: 'bolt' },
  sun: { cls: 'cover-sun', ic: 'sun' },
  snow: { cls: 'cover-snow', ic: 'snow' },
  sleep: { cls: 'cover-sleep', ic: 'sleep' },
  pen: { cls: 'cover-pen', ic: 'pen' },
};

const COLOR_TINT = { amber: 'tint-amber', mint: 'tint-mint', sky: 'tint-sky', violet: 'tint-violet', rose: 'tint-rose', indigo: 'tint-indigo' };

/* ---------------------------------------------------------- 数据访问 */

const store = { boot: null, filter: '全部', busy: false };

async function api(path, options = {}) {
  const res = await fetch(path, {
    method: options.method || (options.body ? 'POST' : 'GET'),
    headers: options.body ? { 'Content-Type': 'application/json' } : undefined,
    body: options.body ? JSON.stringify(options.body) : undefined,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || '操作失败');
  return data;
}

async function refresh() {
  store.boot = await api('/api/bootstrap');
  return store.boot;
}

const userOf = (id) => store.boot.users.find((u) => u.id === id) || { name: '未知', initials: '?', color: 'indigo' };
const sceneOf = (id) => [...store.boot.scenes.mine, ...store.boot.scenes.market].find((s) => s.id === id);
const deviceOf = (id) => store.boot.dorm.devices.find((d) => d.id === id);

/* ---------------------------------------------------------- 小工具 */

function statusbar(theme = '') {
  const d = new Date();
  const hh = String(d.getHours()).padStart(2, '0');
  const mm = String(d.getMinutes()).padStart(2, '0');
  return `<div class="statusbar ${theme}">
    <span>${hh}:${mm}</span>
    <span class="sb-icons">
      <span class="sb-bars"><i></i><i></i><i></i><i></i></span>
      <svg width="15" height="12" viewBox="0 0 15 12" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"><path d="M1.5 4.6a8 8 0 0 1 12 0M3.9 7a5 5 0 0 1 7.2 0"/><circle cx="7.5" cy="9.8" r="0.9" fill="currentColor" stroke="none"/></svg>
      <span class="sb-batt"></span>
    </span>
  </div>`;
}

function fmtClock(ts) {
  const d = new Date(ts);
  return `${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`;
}

function fmtRel(ts) {
  const diff = Date.now() - ts;
  if (diff < 60e3) return '刚刚';
  if (diff < 3600e3) return `${Math.floor(diff / 60e3)} 分钟前`;
  if (diff < 86400e3) {
    const d = new Date(ts);
    const today = new Date().getDate() === d.getDate();
    return `${today || diff < 7200e3 ? '今天' : '昨天'} ${fmtClock(ts)}`;
  }
  const d = new Date(ts);
  return `${d.getMonth() + 1}/${d.getDate()} ${fmtClock(ts)}`;
}

function fmtDur(ms) {
  const min = Math.max(1, Math.round(ms / 60000));
  if (min < 60) return `${min} 分钟`;
  const h = Math.floor(min / 60);
  return `${h} 小时 ${min % 60} 分`;
}

function fmtCountdown(ts) {
  const diff = ts - Date.now();
  if (diff <= 0) return '已截止';
  const min = Math.ceil(diff / 60000);
  return `${min} 分钟后截止`;
}

function avatar(user, size = 31) {
  return `<div class="avatar ${user.color}" style="width:${size}px;height:${size}px;font-size:${Math.round(size * 0.38)}px">${user.initials || user.name[0]}</div>`;
}

function deviceSummary(device) {
  const s = device.state || {};
  switch (device.type) {
    case 'light':
      return s.on ? `已开启 · 亮度 ${s.brightness}% · ${s.cct}` : '已关闭';
    case 'ac':
      return s.on ? `${s.temp}℃ · ${s.mode} · ${s.fan || ''}` : '已关闭';
    case 'curtain':
      return s.open > 0 ? `已打开 · 开合 ${s.open}%` : '已关闭 · 全遮光';
    case 'socket':
      return s.on ? `通电中 · ${s.power || 0} W` : '已断电';
    case 'speaker':
      return s.on ? `正在播放 · ${s.playing || '—'}` : '已静音';
    case 'vacuum':
      return s.on ? `清扫中 · 电量 ${s.battery}%` : `待机 · 电量 ${s.battery}%`;
    default:
      return s.on ? '运行中' : '已关闭';
  }
}

const isOn = (device) => (device.type === 'curtain' ? device.state.open > 0 : !!device.state.on);

function toast(text) {
  toastEl.textContent = text;
  toastEl.classList.add('show');
  clearTimeout(toast._t);
  toast._t = setTimeout(() => toastEl.classList.remove('show'), 1900);
}

function copyText(text) {
  if (navigator.clipboard) navigator.clipboard.writeText(text).catch(() => {});
  toast(`邀请码 ${text} 已复制`);
}

/* ---------------------------------------------------------- 标签 / 卡片 */

function tabbar(active) {
  const tabs = [
    ['home', 'home', '宿舍'],
    ['market', 'compass', '集市'],
    ['group', 'bag', '拼团'],
    ['vote', 'vote', '投票'],
    ['me', 'user', '我的'],
  ];
  return `<nav class="tabbar">${tabs
    .map(
      ([key, ic, label]) =>
        `<button class="tab ${active === key ? 'active' : ''}" data-act="go" data-route="${key}">${icon(ic)}<span>${label}</span><i class="tab-dot"></i></button>`
    )
    .join('')}</nav>`;
}

function sceneChip(scene, active = false) {
  const cover = COVER[scene.cover] || COVER.moon;
  return `<button class="scene-chip ${active ? 'active' : ''}" data-act="open-scene" data-id="${scene.id}">
    <div class="ic ${COLOR_TINT[(scene.cover === 'bolt' && 'amber') || 'indigo']}">${icon(cover.ic)}</div>
    <b>${scene.name}</b>
    <small>${scene.actions.length} 台设备联动</small>
  </button>`;
}

function deviceCard(device) {
  const meta = TYPE[device.type] || TYPE.light;
  const on = isOn(device);
  const slider =
    device.type === 'light' && device.state.on
      ? `<div class="mini-slider"><input type="range" min="0" max="100" value="${device.state.brightness}" data-act="brightness" data-id="${device.id}"></div>`
      : device.type === 'ac' && device.state.on
      ? `<div class="mini-slider"><input type="range" min="16" max="30" value="${device.state.temp}" data-act="temp" data-id="${device.id}"></div>`
      : device.type === 'curtain'
      ? `<div class="mini-slider"><input type="range" min="0" max="100" value="${device.state.open}" data-act="curtain" data-id="${device.id}"></div>`
      : '';
  return `<div class="device-card ${on ? 'on' : ''}" data-act="device" data-id="${device.id}">
    <div class="device-top">
      <div class="device-ic ${meta.tint}">${icon(meta.ic)}</div>
      <button class="switch ${isOn(device) ? 'on' : ''}" data-act="toggle" data-id="${device.id}" aria-label="开关"></button>
    </div>
    <div class="device-name">${device.name}</div>
    <div class="device-state ${on ? '' : 'off'}">${deviceSummary(device)}</div>
    ${slider}
  </div>`;
}

function goodsCard(p) {
  return `<button class="goods" data-act="open-product" data-id="${p.id}">
    <div class="thumb ${COLOR_TINT[p.color] || 'tint-amber'}">${icon(p.icon)}</div>
    <b>${p.name}</b>
    <div class="price">¥${p.groupPrice}<small>¥${p.price}</small></div>
    <div class="tiny muted" style="margin-top:3px">${p.minMembers} 人成团 · 已拼 ${p.sold} 件</div>
  </button>`;
}

/* ---------------------------------------------------------- 首页 */

function viewHome() {
  const { dorm, activeScene, scenes, me } = store.boot;
  const members = dorm.members.map((m) => Object.assign({}, userOf(m.userId), { role: m.role }));
  const running = !!activeScene;
  const elapsed = running ? fmtDur(Date.now() - dorm.sceneStartedAt) : '';
  const chips = [...scenes.mine, ...scenes.market.slice(0, 3)];

  return `<div class="screen">
  <div class="view">
    <section class="hero">
      ${statusbar('light')}
      <div class="hero-top">
        <div class="hero-head" style="margin:0">
          <div class="eyebrow">DORM LAB · 虚拟智慧宿舍</div>
          <h1>${dorm.name}</h1>
          <div class="hero-chips">
            <span class="glass-chip">${dorm.building} ${dorm.room}</span>
            <span class="glass-chip">${icon('users')}${dorm.members.length} 人</span>
            <span class="glass-chip" data-act="copy-code">邀请码 ${dorm.code} ${icon('copy')}</span>
          </div>
        </div>
        <div class="hero-nav">
          <button class="hero-ico-btn" data-act="go" data-route="market">${icon('compass')}</button>
        </div>
      </div>

      <div class="members-row">
        ${members.map((m) => `<div class="avatar ${m.color}" style="background:${avatarBg(m.color)}">${m.initials}<i class="online" style="opacity:${m.userId === 'u1' || m.userId === 'u2' || m.userId === 'u4' ? 1 : 0}"></i></div>`).join('')}
        <div class="members-meta">
          <b>${dorm.members.length} 人在舍</b> · 3 人正在使用<br>
          房主 ${me.name} · ${fmtRel(dorm.foundedAt)}建舍
        </div>
      </div>

      <div class="running-card">
        <div class="running-top">
          <span class="badge-live ${running ? '' : 'idle'}"><i class="pulse" ${running ? '' : 'style="background:#cfcbff"'}></i>${running ? '场景运行中' : '当前无场景'}</span>
          <span class="tiny" style="color:#c5c0ee">${running ? `${activeScene.actions.length} 台设备已联动` : '点击下方快捷场景启动'}</span>
        </div>
        <h2>${running ? activeScene.name : '宿舍待机'}</h2>
        <div class="running-sub">
          ${running ? `触发于「${dorm.lastTriggeredBy || '手动触发'}」` : '所有设备保持上一次状态'}
          <i></i>${running ? `已运行 ${elapsed}` : ''}
        </div>
        <div class="running-actions">
          <button class="btn-mini solid" data-act="open-scene" data-id="${running ? activeScene.id : ''}">${icon('play')}查看配方</button>
          <button class="btn-mini" data-act="stop-scene">${icon('stop')}停止</button>
          <button class="btn-mini" style="margin-left:auto" data-act="go" data-route="market">切换场景${icon('right')}</button>
        </div>
      </div>

      <div class="hero-stats">
        <div class="hero-stat"><b>${dorm.virtualStats.scenesRun}</b><span>本周场景执行</span></div>
        <div class="hero-stat"><b>${dorm.virtualStats.devicesLinked}</b><span>设备联动次数</span></div>
        <div class="hero-stat"><b>${(dorm.virtualStats.savedMinutes / 60).toFixed(1)}h</b><span>节省手动操作</span></div>
      </div>
    </section>

    <div class="pane">
      <div class="sec-head">
        <h3>快捷场景</h3>
        <span class="more" data-act="go" data-route="market">全部 ${scenes.market.length + scenes.mine.length}${icon('right')}</span>
      </div>
      <div class="scene-chips">
        ${chips.map((s) => sceneChip(s)).join('')}
        <button class="scene-chip" data-act="create-scene" style="display:grid;place-items:center;min-height:97px;border-style:dashed;color:#8a86b8">
          ${icon('plus')}<small style="margin-top:6px">新建场景</small>
        </button>
      </div>

      <div class="sec-head">
        <h3>虚拟设备 <span class="tiny muted" style="font-weight:400">· ${dorm.devices.length} 台</span></h3>
        <span class="more" data-act="device-lib">设备库${icon('right')}</span>
      </div>
      <div class="device-grid">${dorm.devices.map(deviceCard).join('')}</div>

      <div class="sec-head">
        <h3>宿舍动态</h3>
        <span class="more">${icon('clock')}刚刚</span>
      </div>
      <div class="log-list">
        ${dorm.logs.slice(0, 4).map(logItem).join('')}
      </div>
    </div>
  </div>
  ${tabbar('home')}
</div>`;
}

function avatarBg(color) {
  const map = {
    indigo: 'linear-gradient(135deg,#7c74ff,#5646d6)',
    mint: 'linear-gradient(135deg,#34d399,#0f9d76)',
    amber: 'linear-gradient(135deg,#fbbf24,#f08c00)',
    rose: 'linear-gradient(135deg,#fb7185,#e11d48)',
    sky: 'linear-gradient(135deg,#38bdf8,#0284c7)',
    violet: 'linear-gradient(135deg,#a78bfa,#7c3aed)',
  };
  return map[color] || map.indigo;
}

function logItem(entry) {
  const meta = entry.deviceType ? TYPE[entry.deviceType] : null;
  const ic = entry.kind === 'vote' ? 'vote' : entry.kind === 'group' ? 'bag' : meta ? meta.ic : 'bolt';
  const tint = entry.kind === 'vote' ? 'tint-indigo' : entry.kind === 'group' ? 'tint-amber' : meta ? meta.tint : 'tint-indigo';
  return `<div class="log-item">
    <div class="log-ic ${tint}">${icon(ic)}</div>
    <div class="log-body"><p>${entry.text}</p></div>
    <span class="log-time">${fmtRel(entry.ts)}</span>
  </div>`;
}

/* ---------------------------------------------------------- 场景集市 */

function viewMarket() {
  const { scenes } = store.boot;
  const all = [...scenes.market];
  const filters = ['全部', '归寝', '学习', '应急', '早起', '夏日', '周末'];
  const list = store.filter === '全部' ? all : all.filter((s) => s.tags.some((t) => t.includes(store.filter)) || s.name.includes(store.filter));
  const ranking = [...all].sort((a, b) => b.stats.imports - a.stats.imports).slice(0, 3);

  return `<div class="screen">
  <div class="view">
    ${statusbar()}
    <div class="pagehead" style="padding:8px 18px 6px">
      <div class="grow">
        <h1>场景集市</h1>
        <div class="sub">${all.length} 个场景配方 · 本周新增 38 个</div>
      </div>
      <button class="icon-btn" data-act="go" data-route="vote">${icon('vote')}</button>
    </div>
    <div class="searchbar">${icon('search')}<span class="grow">搜索「断电应急」「考试周」</span><span class="tag">热门</span></div>
    <div class="filter-row">
      ${filters.map((f) => `<button class="filter ${store.filter === f ? 'active' : ''}" data-act="filter" data-v="${f}">${f}</button>`).join('')}
    </div>

    <div class="pane" style="padding-top:12px">
      <div class="card rank-card" style="padding:10px 14px">
        <div class="row between" style="margin-bottom:4px">
          <b style="font-size:12.5px">${icon('flame')} 本周导入榜</b>
          <span class="tiny muted">按一键导入次数</span>
        </div>
        ${ranking
          .map(
            (s, i) => `<div class="rank-row">
            <span class="rank-no">${i + 1}</span>
            <div class="grow">
              <div class="rank-name">${s.name}</div>
              <div class="rank-meta">${s.authorName} · ${s.tags[0]}</div>
            </div>
            <div style="text-align:right">
              <div class="rank-name" style="font-size:12px">${s.stats.imports}</div>
              <div class="rank-meta">次导入</div>
            </div>
          </div>`
          )
          .join('')}
      </div>

      <div class="sec-head"><h3>为你推荐</h3><span class="more">按宿舍画像匹配</span></div>
      ${list.map(marketCard).join('') || `<div class="card muted tiny" style="text-align:center;padding:26px">没有匹配的场景，换个标签试试</div>`}
    </div>
  </div>
  ${tabbar('market')}
</div>`;
}

function marketCard(scene) {
  const cover = COVER[scene.cover] || COVER.moon;
  const imported = store.boot.scenes.mine.some((s) => s.importedFrom === scene.id);
  return `<div class="market-card">
    <div class="market-cover ${cover.cls}" data-act="open-scene" data-id="${scene.id}">
      <h4>${scene.name}</h4>
      <div class="who">${scene.authorName} · ${scene.authorDorm} · ${scene.actions.length} 台设备</div>
      <div class="watermark">${icon(cover.ic)}</div>
    </div>
    <div class="market-body">
      <p class="market-desc">${scene.description}</p>
      <div class="market-foot">
        <div>
          <span class="stat">${icon('heart')}${scene.stats.likes}</span>
          <span class="stat">${icon('star')}${scene.stats.favorites}</span>
          <span class="stat">${icon('download')}${scene.stats.imports}</span>
        </div>
        ${imported
          ? `<button class="import-btn done">${icon('check')}已导入</button>`
          : `<button class="import-btn" data-act="import" data-id="${scene.id}">${icon('download')}一键导入</button>`}
      </div>
    </div>
  </div>`;
}

/* ---------------------------------------------------------- 场景详情 */

function viewScene(id) {
  const scene = sceneOf(id);
  if (!scene) return viewNotFound('场景不存在');
  const cover = COVER[scene.cover] || COVER.moon;
  const mine = scene.authorId === store.boot.me.id && scene.dormId === store.boot.dorm.id;
  const liked = store.boot.likedScenes ? store.boot.likedScenes.includes(scene.id) : false;
  const faved = store.boot.favorites.some((s) => s.id === scene.id);
  const copy = store.boot.scenes.mine.find((s) => s.importedFrom === scene.id);
  const goods = store.boot.products.filter((p) => (p.sceneIds || []).includes(scene.id));
  const running = store.boot.dorm.currentSceneId === scene.id;

  return `<div class="screen">
  <div class="view">
    <section class="cover-lg ${cover.cls}">
      ${statusbar('light')}
      <div class="row between">
        <button class="back" data-act="back">${icon('left')}</button>
        <div class="row gap6">
          <span class="glass-chip" style="border-radius:9px" data-act="fav" data-id="${scene.id}">${icon('star')}${faved ? '已收藏' : '收藏'}</span>
        </div>
      </div>
      <h1>${scene.name}</h1>
      <div class="author">${avatar(userOf(scene.authorId), 20)} ${scene.authorName} · ${scene.authorDorm || (store.boot.dorm.building + ' ' + store.boot.dorm.room)} · ${fmtRel(scene.updatedAt)}更新</div>
      <div class="cover-tags">${scene.tags.map((t) => `<span># ${t}</span>`).join('')}</div>
      <div class="watermark">${icon(cover.ic)}</div>
    </section>

    <div class="pane" style="padding-top:14px">
      <div class="card" style="display:flex;padding:12px 4px;text-align:center">
        <div class="grow"><b style="font-size:15px">${scene.stats.runs}</b><div class="tiny muted">累计执行</div></div>
        <div class="grow"><b style="font-size:15px">${scene.stats.likes}</b><div class="tiny muted">点赞</div></div>
        <div class="grow"><b style="font-size:15px">${scene.stats.favorites}</b><div class="tiny muted">收藏</div></div>
        <div class="grow"><b style="font-size:15px">${scene.stats.imports}</b><div class="tiny muted">被导入</div></div>
      </div>

      <p class="tiny muted" style="line-height:1.7;margin:12px 2px 0">${scene.description}</p>

      <div class="sec-head"><h3>触发条件</h3><span class="more">${scene.trigger.type === 'manual' ? '手动' : '自动'}</span></div>
      <div class="trigger-box">
        ${icon(scene.trigger.type === 'manual' ? 'bolt' : 'clock')}
        <div>
          <b>${scene.trigger.label}</b>
          ${scene.conditions.map((c) => `<p>${c.label}</p>`).join('') || '<p>无额外限定条件</p>'}
        </div>
      </div>

      <div class="sec-head"><h3>设备配方</h3><span class="more">${scene.actions.length} 个动作</span></div>
      <div class="recipe">
        ${scene.actions
          .map((a) => {
            const meta = TYPE[a.deviceType] || TYPE.light;
            const dev = store.boot.dorm.devices.find((d) => d.type === a.deviceType);
            return `<div class="recipe-item">
              <div class="recipe-ic ${meta.tint}">${icon(meta.ic)}</div>
              <div class="recipe-body grow">
                <b>${dev ? dev.name : TYPE[a.deviceType] ? a.deviceType : '设备'}</b>
                <span>${a.label}</span>
              </div>
              <span class="tag">${dev ? '已添加' : '待添加'}</span>
            </div>`;
          })
          .join('')}
      </div>

      <div class="sec-head"><h3>场景同款 · 宿舍神器</h3><span class="more" data-act="go" data-route="group">去拼团${icon('right')}</span></div>
      <div class="goods-row">${(goods.length ? goods : store.boot.products.slice(0, 2)).map(goodsCard).join('')}</div>

      <div class="sec-head"><h3>宿舍成员怎么说</h3><span class="more">${scene.stats.likes > 800 ? '热门配方' : '最新'}</span></div>
      <div class="card" style="padding:12px 13px">
        <div class="row gap8">
          ${avatar(userOf('u4'), 26)}
          <div class="grow">
            <div style="font-size:11.5px;font-weight:600">赵敏 <span class="tag" style="margin-left:4px">6栋 402</span></div>
            <p class="tiny muted" style="margin:4px 0 0;line-height:1.6">照着这个配方改了下空调温度，回宿舍那一下真的舒服，不用再摸黑找开关。</p>
          </div>
        </div>
      </div>
    </div>
  </div>
  <div class="actionbar">
    <button class="btn btn-outline" data-act="fav" data-id="${scene.id}" style="flex:0 0 52px">${icon('star')}</button>
    <button class="btn btn-outline" data-act="like" data-id="${scene.id}" style="flex:0 0 52px">${icon('heart')}</button>
    ${
      mine
        ? `<button class="btn btn-primary wide" data-act="run" data-id="${scene.id}">${icon('play')}立即运行</button>`
        : copy
        ? `<button class="btn btn-primary wide" data-act="run" data-id="${copy.id}">${icon('play')}运行我的副本</button>`
        : `<button class="btn btn-primary wide" data-act="import" data-id="${scene.id}">${icon('download')}一键导入到我的宿舍</button>`
    }
  </div>
</div>`;
}

/* ---------------------------------------------------------- 场景编辑器 */

function viewEditor(id) {
  const scene = id ? sceneOf(id) : null;
  const devices = store.boot.dorm.devices;
  const name = scene ? scene.name : '雨夜自习模式';
  const triggerType = scene ? scene.trigger.type : 'member_arrive';
  const checked = scene ? scene.actions.map((a) => a.deviceType) : ['light', 'ac', 'speaker', 'socket'];

  return `<div class="screen">
  <div class="view">
    ${statusbar()}
    <div class="pagehead">
      <button class="icon-btn" data-act="back">${icon('left')}</button>
      <div class="grow"><h1>${scene ? '编辑场景' : '新建场景'}</h1><div class="sub">场景配方 = 触发条件 + 设备动作</div></div>
      <button class="btn btn-primary" style="height:34px;font-size:12px;padding:0 14px" data-act="save-scene" data-id="${id || ''}">保存</button>
    </div>

    <div class="pane" style="padding-top:4px">
      <div class="form-label"><span>场景名称</span><span class="muted">最多 24 字</span></div>
      <input class="input" id="sceneName" value="${name}" maxlength="24" />

      <div class="form-label"><span>一句话说明（显示在集市卡片）</span></div>
      <textarea class="input" id="sceneDesc" placeholder="例如：晚上十点回宿舍，主灯只留 30%，空调 26℃，音箱放雨声。">${scene ? scene.description : '下雨的晚上回宿舍，主灯只留 40% 的暖光，空调开除湿，音箱放一段雨声，插座给电脑续上电。'}</textarea>

      <div class="form-label"><span>触发方式</span><span class="muted">可多选条件</span></div>
      <div class="chip-select">
        ${[
          ['member_arrive', 'member', '成员回到宿舍'],
          ['schedule', 'clock', '定时开始'],
          ['manual', 'bolt', '手动一键'],
          ['voice', 'speaker', '语音口令'],
        ]
          .map(([v, ic, label]) => `<button class="chip-opt ${triggerType === v ? 'on' : ''}" data-act="trigger" data-v="${v}">${icon(ic)}${label}</button>`)
          .join('')}
      </div>

      <div class="form-label"><span>生效条件</span></div>
      <div class="chip-select">
        <button class="chip-opt on">${icon('clock')}工作日 18:00-23:30</button>
        <button class="chip-opt">${icon('user')}在寝人数 ≥ 1</button>
        <button class="chip-opt">${icon('plus')}添加</button>
      </div>

      <div class="form-label"><span>设备动作</span><span class="muted">已选 ${checked.length} / ${devices.length} 台</span></div>
      ${devices
        .map((d) => {
          const meta = TYPE[d.type];
          const on = checked.includes(d.type);
          return `<div class="action-row ${on ? '' : 'off'}" data-act="toggle-action" data-type="${d.type}">
            <div class="ic ${meta.tint}">${icon(meta.ic)}</div>
            <div class="txt"><b>${d.name}</b><span>${actionPreview(d)}</span></div>
            <button class="switch ${on ? 'on' : ''}"></button>
          </div>`;
        })
        .join('')}
      <button class="action-add" data-act="device-lib">${icon('plus')}从设备库添加动作</button>

      <div class="sec-head"><h3>发布设置</h3></div>
      <div class="card" style="display:flex;align-items:center;gap:10px">
        <div class="grow">
          <b style="font-size:12.5px">发布到场景集市</b>
          <div class="tiny muted" style="margin-top:3px;line-height:1.5">发布后其他人可以点赞、收藏和一键导入</div>
        </div>
        <button class="switch on" id="publishSwitch" data-act="toggle-publish"></button>
      </div>
      <div class="rule-note" style="margin-bottom:10px">
        ${icon('bolt')}
        <span>场景只描述“设备应该处于什么状态”，不需要任何硬件接入；导入时会自动跳过你的宿舍里没有的设备。</span>
      </div>
    </div>
  </div>
</div>`;
}

function actionPreview(device) {
  const s = device.state || {};
  switch (device.type) {
    case 'light':
      return `打开 · 亮度 40% · 暖光`;
    case 'ac':
      return `26℃ · 除湿 · 低风`;
    case 'curtain':
      return `关闭 · 全遮光`;
    case 'socket':
      return `保持通电 · 给电脑供电`;
    case 'speaker':
      return `播放雨声 · 音量 20`;
    case 'vacuum':
      return `静音待机`;
    default:
      return '保持当前状态';
  }
}

/* ---------------------------------------------------------- 投票 */

function viewVote() {
  const votes = store.boot.votes;
  const ongoing = votes.filter((v) => v.status === 'ongoing');
  const history = votes.filter((v) => v.status !== 'ongoing');
  const me = store.boot.me;

  return `<div class="screen">
  <div class="view">
    ${statusbar()}
    <div class="pagehead">
      <div class="grow"><h1>宿舍投票</h1><div class="sub">开关设备、改温度，都要大家说了算</div></div>
      <button class="icon-btn" data-act="new-vote">${icon('plus')}</button>
    </div>
    <div class="pane" style="padding-top:4px">
      <div class="rule-note">
        ${icon('vote')}
        <span>投票规则：参与人数 ≥ 全舍一半（${store.boot.meta.votesNeeded} 人），且赞成票多于反对票即通过；通过后自动执行对应设备动作，记录进宿舍动态。</span>
      </div>

      <div class="sec-head"><h3>进行中 <span class="tiny muted" style="font-weight:400">· ${ongoing.length}</span></h3><span class="more">共 ${store.boot.dorm.members.length} 人</span></div>
      ${ongoing.map((v) => voteCard(v, me)).join('') || '<div class="card tiny muted">暂无进行中的投票</div>'}

      <div class="sec-head"><h3>历史决议</h3><span class="more">已执行</span></div>
      ${history.map(historyRow).join('')}
    </div>
  </div>
  ${tabbar('vote')}
</div>`;
}

function voteCard(vote, me) {
  const proposer = userOf(vote.proposerId);
  const t = vote.tally || { yes: 0, no: 0, total: 0 };
  const total = Math.max(store.boot.dorm.members.length, 1);
  const pct = (n) => Math.round((n / total) * 100);
  const mine = vote.ballots.find((b) => b.userId === me.id);
  const meta = TYPE[vote.deviceType] || TYPE.light;
  const dev = store.boot.dorm.devices.find((d) => d.type === vote.deviceType);

  return `<div class="vote-card">
    <div class="vote-head">
      <div class="device-ic ${meta.tint}">${icon(meta.ic)}</div>
      <div class="grow">
        <p class="vote-title">${vote.title}</p>
        <p class="vote-reason">${proposer.name} 提议 · ${dev ? dev.name : ''} · ${vote.reason || ''}</p>
      </div>
    </div>
    <div class="tally">
      <i class="yes" style="width:${pct(t.yes)}%"></i>
      <i class="no" style="width:${pct(t.no)}%"></i>
      <i class="abs" style="width:${pct(total - t.yes - t.no)}%"></i>
    </div>
    <div class="tally-legend">
      <span><i style="background:#10b981"></i>赞成 ${t.yes}</span>
      <span><i style="background:#fca5a5"></i>反对 ${t.no}</span>
      <span><i style="background:#d9d9e8"></i>未投 ${Math.max(0, total - t.total)}</span>
    </div>
    <div class="vote-foot">
      <span class="vote-countdown">${icon('clock')}${fmtCountdown(vote.deadline)}</span>
      <div class="vote-btns">
        <button class="vbtn yes ${mine && mine.choice === 'yes' ? 'chosen' : ''}" data-act="ballot" data-id="${vote.id}" data-choice="yes">赞成</button>
        <button class="vbtn no ${mine && mine.choice === 'no' ? 'chosen' : ''}" data-act="ballot" data-id="${vote.id}" data-choice="no">反对</button>
        <button class="vbtn ${mine && mine.choice === 'abstain' ? 'chosen' : ''}" data-act="ballot" data-id="${vote.id}" data-choice="abstain">弃权</button>
      </div>
    </div>
  </div>`;
}

function historyRow(vote) {
  const dev = store.boot.dorm.devices.find((d) => d.type === vote.deviceType);
  const meta = TYPE[vote.deviceType] || TYPE.light;
  const passed = vote.status === 'passed';
  return `<div class="card" style="padding:11px 13px;margin-bottom:9px">
    <div class="row gap8">
      <div class="device-ic ${meta.tint}" style="width:28px;height:28px;border-radius:9px">${icon(meta.ic)}</div>
      <div class="grow">
        <div style="font-size:12px;font-weight:600">${vote.title}</div>
        <div class="tiny muted" style="margin-top:2px">${dev ? dev.name : ''} · 赞成 ${vote.tally.yes} / 反对 ${vote.tally.no} · ${fmtRel(vote.closedAt || vote.deadline)}</div>
      </div>
      <span class="status-pill ${passed ? 'pass' : 'reject'}">${passed ? '已通过' : '未通过'}</span>
    </div>
  </div>`;
}

/* ---------------------------------------------------------- 拼团 */

function viewGroup() {
  const groups = store.boot.groups;
  const products = store.boot.products;
  const ongoing = groups.filter((g) => g.status === 'ongoing');
  const success = groups.filter((g) => g.status === 'success');

  return `<div class="screen">
  <div class="view">
    ${statusbar()}
    <div class="pagehead">
      <div class="grow"><h1>宿舍拼团</h1><div class="sub">场景里挂的神器，凑够人就能成团</div></div>
      <button class="icon-btn" data-act="go" data-route="market">${icon('compass')}</button>
    </div>
    <div class="pane" style="padding-top:4px">
      <div class="card" style="background:linear-gradient(135deg,#fff6e6,#fffdf8);border-color:#ffe6bf">
        <div class="row gap8">
          <div class="device-ic tint-amber">${icon('bolt')}</div>
          <div class="grow">
            <b style="font-size:12.5px">场景同款一起买更便宜</b>
            <div class="tiny muted" style="margin-top:3px;line-height:1.5">商品只挂在场景里，不单独投广告；拼团成功后由平台统一发货。</div>
          </div>
        </div>
      </div>

      <div class="sec-head"><h3>我的拼团 <span class="tiny muted" style="font-weight:400">· ${ongoing.length} 个进行中</span></h3><span class="more">成团 ${success.length}</span></div>
      ${ongoing.map(groupCard).join('')}

      <div class="sec-head"><h3>已成团</h3><span class="more">查看订单</span></div>
      ${success.map(successRow).join('') || '<div class="card tiny muted">还没有成团的订单</div>'}

      <div class="sec-head"><h3>宿舍神器</h3><span class="more">按场景推荐</span></div>
      <div class="goods-row">${products.map(goodsCard).join('')}</div>
    </div>
  </div>
  ${tabbar('group')}
</div>`;
}

function groupCard(group) {
  const p = store.boot.products.find((x) => x.id === group.productId);
  const members = group.members.map(userOf);
  const left = p.minMembers - group.members.length;
  return `<div class="group-card">
    <div class="group-top">
      <div class="thumb-sq ${COLOR_TINT[p.color]}">${icon(p.icon)}</div>
      <div class="grow">
        <div class="group-name">${p.name}</div>
        <div class="group-sub">团长 ${userOf(group.leaderId).name} · ${left > 0 ? `还差 ${left} 人成团` : '已满员'}</div>
      </div>
      <div style="text-align:right">
        <div class="price-lg"><small>¥</small>${p.groupPrice}</div>
        <div class="group-sub" style="text-decoration:line-through">¥${p.price}</div>
      </div>
    </div>
    <div class="progress-line">
      <div class="slots">
        ${members.map((m) => `<div class="slot" style="background:${avatarBg(m.color)}">${m.initials}</div>`).join('')}
        ${Array.from({ length: Math.max(0, left) }).map(() => `<div class="slot empty">+</div>`).join('')}
      </div>
      <div class="progress-track"><i style="width:${Math.round((group.members.length / p.minMembers) * 100)}%"></i></div>
      <span class="tiny muted">${group.members.length}/${p.minMembers}</span>
    </div>
    <div class="row between" style="margin-top:10px">
      <span class="tiny muted">${icon('clock')} ${fmtRel(group.createdAt)}开团</span>
      ${group.members.includes(store.boot.me.id)
        ? `<span class="tiny muted">已参团</span>`
        : `<button class="import-btn" data-act="join" data-id="${p.id}" style="height:28px">${icon('plus')}参团</button>`}
    </div>
  </div>`;
}

function successRow(group) {
  const p = store.boot.products.find((x) => x.id === group.productId);
  return `<div class="card" style="padding:11px 13px;margin-bottom:9px">
    <div class="row gap10">
      <div class="thumb-sq ${COLOR_TINT[p.color]}" style="width:38px;height:38px;border-radius:11px">${icon(p.icon)}</div>
      <div class="grow">
        <div style="font-size:12px;font-weight:600">${p.name}</div>
        <div class="tiny muted" style="margin-top:2px">${group.members.length} 人成团 · 单价 ¥${p.groupPrice} · ${fmtRel(group.successAt)}</div>
      </div>
      <span class="status-pill pass">已成团</span>
    </div>
  </div>`;
}

/* ---------------------------------------------------------- 商品详情 */

function viewProduct(id) {
  const p = store.boot.products.find((x) => x.id === id) || store.boot.products[0];
  const groups = store.boot.groups.filter((g) => g.productId === p.id);
  const joined = groups.some((g) => g.members.includes(store.boot.me.id));
  const openGroup = groups.find((g) => g.status === 'ongoing');
  const members = openGroup ? openGroup.members.map(userOf) : [];
  const left = p.minMembers - members.length;
  const related = store.boot.scenes.market.filter((s) => (p.sceneIds || []).includes(s.id));

  return `<div class="screen">
  <div class="view">
    <section class="product-hero ${COLOR_TINT[p.color].replace('tint-', 'cover-')}">
      ${statusbar('light')}
      <div class="row between" style="position:absolute;top:0;left:0;right:0;padding:0 18px">
        <button class="back" style="width:30px;height:30px;border-radius:10px;display:grid;place-items:center;background:rgba(255,255,255,.18);border:1px solid rgba(255,255,255,.24);color:#fff;margin-top:46px" data-act="back">${icon('left')}</button>
      </div>
      <div class="glow"></div>
      ${icon(p.icon, 'big')}
    </section>

    <div class="pane" style="padding-top:16px">
      <div class="price-row">
        <span class="now"><small>¥</small>${p.groupPrice}</span>
        <span class="was">¥${p.price}</span>
        <span class="tag rose" style="margin-bottom:3px">${p.minMembers} 人成团</span>
      </div>
      <h2 style="font-size:16px;margin:10px 0 4px;letter-spacing:.2px">${p.name}</h2>
      <div class="tiny muted">${p.subtitle} · 已拼 ${p.sold} 件 · 好评 ${p.rating}</div>

      <div class="card" style="margin-top:14px">
        <div class="row between">
          <b style="font-size:12.5px">${openGroup ? '正在拼 · 还差 ' + left + ' 人' : '暂无进行中的团'}</b>
          <span class="tiny muted">${openGroup ? fmtCountdown(Date.now() + 2 * 3600e3) : '开团后 24 小时内成团'}</span>
        </div>
        <div class="progress-line" style="margin-top:10px">
          <div class="slots">
            ${members.map((m) => `<div class="slot" style="background:${avatarBg(m.color)}">${m.initials}</div>`).join('')}
            ${Array.from({ length: Math.max(0, left) }).map(() => `<div class="slot empty">+</div>`).join('')}
          </div>
          <div class="progress-track"><i style="width:${Math.round((members.length / p.minMembers) * 100)}%"></i></div>
          <span class="tiny muted">${members.length}/${p.minMembers}</span>
        </div>
        ${joined
          ? `<button class="btn btn-ghost btn-block" style="margin-top:14px" disabled>${icon('check')}你已参团</button>`
          : `<button class="btn btn-primary btn-block" style="margin-top:14px" data-act="join" data-id="${p.id}">${icon('bag')}立即参团 · 再省 ¥${p.price - p.groupPrice}</button>`}
        <div class="tiny muted" style="text-align:center;margin-top:8px">拼团失败自动退款 · 虚拟演示不做真实交易</div>
      </div>

      <div class="sec-head"><h3>商品说明</h3></div>
      <div class="card tiny" style="line-height:1.9;color:#4a4a63">
        · 尺寸：${p.icon === 'lamp' ? '灯头 18cm，夹口可夹 1-4cm 床架' : p.icon === 'rack' ? '宽 40cm × 深 15cm' : '通用宿舍尺寸'}<br>
        · 供电：${p.icon === 'lamp' ? 'USB-C 5V，可接充电宝' : '免供电'}<br>
        · 场景关联：在「${related.map((s) => s.name).join('」「') || '场景集市'}」中使用效果最好
      </div>

      <div class="sec-head"><h3>出现在这些场景里</h3><span class="more">${related.length} 个</span></div>
      <div class="scene-chips">${related.map((s) => sceneChip(s)).join('')}</div>
    </div>
  </div>
  ${tabbar('group')}
</div>`;
}

/* ---------------------------------------------------------- 我的 */

function viewMe() {
  const { me, dorm, scenes } = store.boot;
  const mine = scenes.mine;
  const groups = store.boot.groups.filter((g) => g.members.includes(me.id));

  return `<div class="screen">
  <div class="view">
    <section class="profile-hero">
      ${statusbar('light')}
      <div class="profile-row" style="margin-top:10px">
        <div class="profile-avatar">${me.initials}</div>
        <div class="grow">
          <div class="profile-name">${me.name}</div>
          <div class="profile-sub">${me.studentNo} · ${dorm.building} ${dorm.room} · ${me.role}</div>
        </div>
        <button class="hero-ico-btn" data-act="edit-profile">${icon('edit')}</button>
      </div>
      <div class="row gap6" style="margin-top:12px">
        <span class="glass-chip">${icon('star')}场景收藏 ${store.boot.favorites.length}</span>
        <span class="glass-chip">${icon('download')}导入 ${store.boot.scenes.mine.filter((s) => s.importedFrom).length}</span>
      </div>
    </section>

    <div class="pane" style="padding-top:0">
      <div class="stat-card">
        <div class="stat-cell"><b>${mine.length}</b><span>我的场景</span></div>
        <div class="stat-cell"><b>${groups.length}</b><span>拼团</span></div>
        <div class="stat-cell"><b>${store.boot.votes.filter((v) => v.ballots.some((b) => b.userId === me.id)).length}</b><span>参与投票</span></div>
      </div>

      <div class="sec-head"><h3>我的场景</h3><span class="more" data-act="create-scene">新建${icon('plus')}</span></div>
      ${mine
        .map(
          (s) => `<div class="card" style="padding:11px 13px;margin-bottom:9px" data-act="open-scene" data-id="${s.id}">
        <div class="row gap10">
          <div class="device-ic ${COVER[s.cover] ? 'tint-indigo' : 'tint-indigo'}">${icon(COVER[s.cover] ? COVER[s.cover].ic : 'moon')}</div>
          <div class="grow">
            <div style="font-size:12.5px;font-weight:600">${s.name}</div>
            <div class="tiny muted" style="margin-top:3px">${s.actions.length} 台设备 · ${s.published ? '已发布' : '草稿'} · ${fmtRel(s.updatedAt)}</div>
          </div>
          <span class="status-pill ${s.published ? 'pass' : 'reject'}">${s.published ? '已发布' : '草稿'}</span>
        </div>
      </div>`
        )
        .join('')}

      <div class="sec-head"><h3>宿舍</h3><span class="more">${dorm.members.length} 人</span></div>
      <div class="menu-card">
        <div class="menu-item" data-act="members"><div class="menu-ic tint-indigo">${icon('users')}</div><b>成员与邀请码</b><span class="chev">${icon('right')}</span></div>
        <div class="menu-item" data-act="device-lib"><div class="menu-ic tint-amber">${icon('grid')}</div><b>虚拟设备管理</b><span class="chev">${icon('right')}</span></div>
        <div class="menu-item" data-act="go" data-route="vote"><div class="menu-ic tint-mint">${icon('vote')}</div><b>投票与决议</b><span class="chev">${icon('right')}</span></div>
        <div class="menu-item" data-act="go" data-route="group"><div class="menu-ic tint-sky">${icon('bag')}</div><b>我的拼团</b><span class="chev">${icon('right')}</span></div>
      </div>

      <div class="sec-head"><h3>关于</h3><span class="more">v${store.boot.meta.version}</span></div>
      <div class="card tiny muted" style="line-height:1.8">
        宿舍智造局 · 纯软件的虚拟智慧宿舍。<br>
        设备、场景、商品均由用户自行创建或手动录入，不接入任何硬件，也不对接学校系统。
      </div>
      <div style="text-align:center;margin:18px 0 4px" class="tiny" style="color:#c3c2d4">码到成功小组 · 软件工程课程作业</div>
    </div>
  </div>
  ${tabbar('me')}
</div>`;
}

/* ---------------------------------------------------------- 设备库 */

function viewDeviceLib() {
  const devices = store.boot.dorm.devices;
  const catalog = [
    ['light', '智能灯', '吸顶灯 / 台灯 / 灯带'],
    ['ac', '空调', '挂机 / 柜机 / 风扇'],
    ['curtain', '窗帘', '电动窗帘 / 卷帘'],
    ['socket', '插座', '桌面插座 / 排插'],
    ['speaker', '音箱', '蓝牙音箱 / 智能音箱'],
    ['vacuum', '扫地机', '扫地机器人 / 吸尘器'],
  ];
  return `<div class="screen">
  <div class="view">
    ${statusbar()}
    <div class="pagehead">
      <button class="icon-btn" data-act="back">${icon('left')}</button>
      <div class="grow"><h1>虚拟设备</h1><div class="sub">手动添加，不需要真的买一台</div></div>
    </div>
    <div class="pane" style="padding-top:6px">
      <div class="sec-head"><h3>已添加 ${devices.length} 台</h3><span class="more">可在场景中联动</span></div>
      <div class="device-grid">${devices.map(deviceCard).join('')}</div>

      <div class="sec-head"><h3>设备库</h3><span class="more">点一下添加</span></div>
      <div class="menu-card">
        ${catalog
          .map(([type, name, desc]) => {
            const meta = TYPE[type];
            const exists = devices.some((d) => d.type === type);
            return `<div class="menu-item" ${exists ? '' : `data-act="add-device" data-type="${type}"`}>
              <div class="menu-ic ${meta.tint}">${icon(meta.ic)}</div>
              <div class="grow"><b>${name}</b><div class="tiny muted" style="margin-top:2px">${desc}</div></div>
              <span class="tag ${exists ? '' : 'mint'}">${exists ? '已添加' : '添加'}</span>
            </div>`;
          })
          .join('')}
      </div>
      <div class="rule-note">${icon('bolt')}<span>设备只存在于这台手机里，状态由你和室友手动维护；场景执行时会按配方自动改写这些虚拟状态。</span></div>
    </div>
  </div>
</div>`;
}

function viewNotFound(msg) {
  return `<div class="screen"><div class="view" style="display:grid;place-items:center">
    <div style="text-align:center"><div class="tiny muted">${msg}</div>
    <button class="btn btn-ghost" style="margin-top:12px" data-act="go" data-route="home">回到宿舍</button></div>
  </div></div>`;
}

/* ---------------------------------------------------------- 渲染与路由 */

const routes = [
  [/^#?\/?$/, () => viewHome()],
  [/^#\/home$/, () => viewHome()],
  [/^#\/market$/, () => viewMarket()],
  [/^#\/scene\/([\w-]+)$/, (id) => viewScene(id)],
  [/^#\/edit\/?([\w-]*)$/, (id) => viewEditor(id || '')],
  [/^#\/vote$/, () => viewVote()],
  [/^#\/group$/, () => viewGroup()],
  [/^#\/product\/([\w-]+)$/, (id) => viewProduct(id)],
  [/^#\/me$/, () => viewMe()],
  [/^#\/devices$/, () => viewDeviceLib()],
];

function render() {
  const hash = location.hash || '#/home';
  const matched = routes.find(([re]) => re.test(hash));
  const html = matched ? matched[1](...(hash.match(matched[0]) || []).slice(1)) : viewHome();
  appEl.innerHTML = html;
  const view = appEl.querySelector('.view');
  if (view) {
    const scroll = Number(new URLSearchParams(location.search).get('scroll') || 0);
    view.scrollTop = scroll;
  }
  appEl.querySelector('.screen')?.classList.add('fade-in');
}

function go(route) {
  location.hash = '#/' + route;
}

async function boot() {
  const params = new URLSearchParams(location.search);
  if (params.has('capture')) {
    document.body.classList.add('capture');
    const h = Number(params.get('h') || 0);
    if (h > 0) document.documentElement.style.setProperty('--phone-h', h + 'px');
  }
  /* 把弹层移入手机容器 */
  const phone = $('#phone');
  [toastEl, maskEl, sheetEl].forEach((el) => phone.appendChild(el));
  maskEl.addEventListener('click', closeSheet);
  await refresh();
  render();
  window.addEventListener('hashchange', render);
}

/* ---------------------------------------------------------- 交互 */

const actions = {
  go: (el) => go(el.dataset.route),
  back: () => history.back(),
  'open-scene': (el) => el.dataset.id && go('scene/' + el.dataset.id),
  'create-scene': () => go('edit'),
  'device-lib': () => go('devices'),
  'open-product': (el) => go('product/' + el.dataset.id),
  filter: (el) => { store.filter = el.dataset.v; render(); },
  'copy-code': () => copyText(store.boot.dorm.code),

  async toggle(el) {
    const device = deviceOf(el.dataset.id);
    if (!device) return;
    const on = !(device.state.on || (device.type === 'curtain' && device.state.open > 0));
    const state = { on };
    if (device.type === 'curtain') state.open = on ? 60 : 0;
    if (device.type === 'speaker') state.playing = on ? device.state.playing || '晚风自习室' : '';
    await api(`/api/devices/${device.id}`, { body: { state } });
    await refresh(); render();
    toast(`${device.name}已${on ? '开启' : '关闭'}`);
  },

  async brightness(el) {
    const device = deviceOf(el.dataset.id);
    el.addEventListener('change', async () => {
      await api(`/api/devices/${device.id}`, { body: { state: { brightness: Number(el.value) } } });
      await refresh(); render();
    });
  },

  async temp(el) {
    const device = deviceOf(el.dataset.id);
    el.addEventListener('change', async () => {
      await api(`/api/devices/${device.id}`, { body: { state: { temp: Number(el.value) } } });
      await refresh(); render();
    });
  },

  async 'stop-scene'() {
    await api('/api/dorm/stop', { body: {} });
    await refresh(); render();
    toast('已停止当前场景');
  },

  async run(el) {
    const scene = sceneOf(el.dataset.id);
    await api(`/api/scenes/${scene.id}/run`, { body: {} });
    await refresh(); render();
    toast(`「${scene.name}」已执行，设备状态同步完成`);
  },

  async import(el) {
    try {
      const scene = await api(`/api/scenes/${el.dataset.id}/import`, { body: {} });
      await refresh();
      go('scene/' + scene.id);
      render();
      toast(`已导入「${scene.name}」，可以直接运行`);
    } catch (e) {
      toast(e.message);
    }
  },

  async like(el) {
    try {
      const r = await api(`/api/scenes/${el.dataset.id}/like`, { body: {} });
      await refresh(); render();
      toast(r.active ? '已点赞' : '已取消点赞');
    } catch (e) { toast(e.message); }
  },

  async fav(el) {
    const r = await api(`/api/scenes/${el.dataset.id}/favorite`, { body: {} });
    await refresh(); render();
    toast(r.active ? '已收藏，可在「我的」里找到' : '已取消收藏');
  },

  async ballot(el) {
    await api(`/api/votes/${el.dataset.id}/ballot`, { body: { choice: el.dataset.choice } });
    await refresh(); render();
    toast('已投票，结果实时同步给室友');
  },

  async join(el) {
    try {
      const g = await api(`/api/products/${el.dataset.id}/join`, { body: {} });
      await refresh(); render();
      const prod = store.boot.products.find((x) => x.id === el.dataset.id);
      const left = prod ? Math.max(0, prod.minMembers - g.members.length) : 0;
      toast(g.status === 'success' ? '拼团成功，已生成订单' : `已参团，还差 ${left} 人成团`);
    } catch (e) { toast(e.message); }
  },

  async 'save-scene'(el) {
    const name = document.getElementById('sceneName').value.trim();
    const desc = document.getElementById('sceneDesc').value.trim();
    const devices = store.boot.dorm.devices;
    try {
      const TRIGGERS = {
        member_arrive: '任一成员回到宿舍',
        schedule: '定时开始',
        manual: '手动一键触发',
        voice: '语音口令触发',
      };
      const picked = document.querySelector('.chip-opt.on[data-v]');
      const tkey = picked ? picked.dataset.v : 'member_arrive';
      const enabled = Array.from(document.querySelectorAll('.action-row:not(.off)'))
        .map((row) => row.dataset.type);
      const choosen = devices.filter((d) => enabled.includes(d.type));
      const body = {
        name,
        description: desc,
        tags: ['自习', '雨夜'],
        cover: 'pen',
        trigger: { type: tkey, label: TRIGGERS[tkey] || '手动触发' },
        conditions: [{ type: 'time', label: '工作日 18:00 - 23:30' }],
        actions: (choosen.length ? choosen : devices).map((d) => ({
          deviceType: d.type, state: d.state, label: actionPreview(d),
        })),
      };
      let saved;
      if (el.dataset.id) saved = await api(`/api/scenes/${el.dataset.id}`, { method: 'PATCH', body });
      else saved = await api('/api/scenes', { body });
      const pub = document.getElementById('publishSwitch');
      if (pub && pub.classList.contains('on') && !saved.published) {
        await api(`/api/scenes/${saved.id}/publish`, { body: {} });
      }
      await refresh();
      go('me');
      toast('场景已保存' + (pub && pub.classList.contains('on') ? '并发布到集市' : ''));
    } catch (e) { toast(e.message); }
  },

  'toggle-action'(el) {
    const sw = el.querySelector('.switch');
    sw.classList.toggle('on');
    el.classList.toggle('off', !sw.classList.contains('on'));
  },

  'pick-vote-device'(el) {
    el.parentNode.querySelectorAll('.chip-opt').forEach((b) => b.classList.remove('on'));
    el.classList.add('on');
  },

  async 'submit-vote'() {
    const title = (document.getElementById('voteTitle') || {}).value || '';
    if (!title.trim()) { toast('请先填写提案内容'); return; }
    const dev = document.querySelector('#voteDevice .chip-opt.on');
    const type = dev ? dev.dataset.v : 'light';
    const devName = (dev ? dev.textContent : '灯').trim();
    const device = store.boot.dorm.devices.find((d) => d.type === type);
    try {
      await api('/api/votes', {
        body: {
          title: title.trim(),
          deviceType: type,
          action: Object.assign({ on: true }, device ? device.state : {}),
          reason: `由 ${store.boot.me.name} 发起，针对${devName}`,
          durationMinutes: 30,
        },
      });
      closeSheet();
      await refresh(); render();
      toast('投票已发布，等室友来投');
    } catch (e) { toast(e.message); }
  },

  'toggle-publish'(el) {
    el.classList.toggle('on');
  },

  trigger(el) {
    el.parentNode.querySelectorAll('.chip-opt').forEach((b) => b.classList.remove('on'));
    el.classList.add('on');
  },

  async 'add-device'(el) {
    try {
      await api('/api/devices', { body: { type: el.dataset.type, name: el.querySelector('b').textContent } });
      await refresh(); render();
      toast('设备已添加');
    } catch (e) { toast(e.message); }
  },

  device(el) {
    if (el.dataset.act !== 'device') return;
    openDeviceSheet(el.dataset.id);
  },

  members() { openSheet(membersSheet()); },
  'new-vote'() { openSheet(newVoteSheet()); },
  'edit-profile'() { toast('个人资料编辑（演示）'); },
};

/* 事件委托 */
document.addEventListener('click', async (e) => {
  const el = e.target.closest('[data-act]');
  if (!el) return;
  const act = el.dataset.act;
  const target = el.closest('.device-card') || el;
  const fn = actions[act];
  if (!fn) return;
  e.stopPropagation();
  if (act === 'device') return openDeviceSheet(el.dataset.id);
  if (act === 'brightness' || act === 'temp' || act === 'curtain') return;
  try {
    await fn(el, e);
  } catch (err) {
    toast(err.message || '操作失败');
  }
});

/* 滑块单独绑定 */
document.addEventListener('input', (e) => {
  const el = e.target;
  if (el.dataset && /brightness|temp|curtain/.test(el.dataset.act || '')) {
    el.dataset.pending = el.value;
  }
});
document.addEventListener('change', async (e) => {
  const el = e.target;
  const act = el.dataset && el.dataset.act;
  if (!act || !/brightness|temp|curtain/.test(act)) return;
  const device = deviceOf(el.dataset.id);
  const state = act === 'brightness' ? { brightness: Number(el.value) } : act === 'temp' ? { temp: Number(el.value) } : { open: Number(el.value) };
  await api(`/api/devices/${device.id}`, { body: { state } });
  await refresh(); render();
});

/* ---------------------------------------------------------- 底部弹层 */

function openSheet(html) {
  sheetEl.innerHTML = `<div class="sheet-grab"></div>${html}`;
  maskEl.classList.add('show');
  sheetEl.classList.add('show');
}
function closeSheet() {
  maskEl.classList.remove('show');
  sheetEl.classList.remove('show');
}

function openDeviceSheet(id) {
  const d = deviceOf(id);
  if (!d) return;
  const meta = TYPE[d.type];
  const controls = {
    light: `<div class="form-label"><span>亮度</span><span id="valView">${d.state.brightness}%</span></div>
      <input type="range" min="0" max="100" value="${d.state.brightness}" data-act="brightness" data-id="${d.id}" style="width:100%">
      <div class="chip-select" style="margin-top:12px">
        ${['暖光', '中性', '冷白'].map((c) => `<button class="chip-opt ${d.state.cct === c ? 'on' : ''}">${c}</button>`).join('')}
      </div>`,
    ac: `<div class="form-label"><span>温度</span><span>${d.state.temp}℃</span></div>
      <input type="range" min="16" max="30" value="${d.state.temp}" data-act="temp" data-id="${d.id}" style="width:100%">
      <div class="chip-select" style="margin-top:12px">
        ${['制冷', '制热', '除湿'].map((c) => `<button class="chip-opt ${d.state.mode === c ? 'on' : ''}">${c}</button>`).join('')}
      </div>`,
    curtain: `<div class="form-label"><span>开合度</span><span>${d.state.open}%</span></div>
      <input type="range" min="0" max="100" value="${d.state.open}" data-act="curtain" data-id="${d.id}" style="width:100%">`,
    socket: `<div class="form-label"><span>当前功率</span><span>${d.state.power || 0} W</span></div>
      <div class="tiny muted">插座只记录功率数值，不做真实计量。</div>`,
    speaker: `<div class="form-label"><span>音量</span><span>${d.state.volume}</span></div>
      <input type="range" min="0" max="100" value="${d.state.volume}" style="width:100%">
      <div class="chip-select" style="margin-top:12px">${['晚风自习室', '雨声白噪音', '免打扰'].map((c) => `<button class="chip-opt ${d.state.playing === c ? 'on' : ''}">${c}</button>`).join('')}</div>`,
    vacuum: `<div class="form-label"><span>电量</span><span>${d.state.battery}%</span></div>
      <div class="tiny muted">模式：${d.state.mode}</div>`,
  };
  openSheet(`<div class="row gap10" style="margin-bottom:12px">
      <div class="device-ic ${meta.tint}" style="width:40px;height:40px;border-radius:12px">${icon(meta.ic)}</div>
      <div class="grow"><b style="font-size:15px">${d.name}</b><div class="tiny muted" style="margin-top:3px">${d.room} · 最后操作 ${fmtRel(d.updatedAt)}</div></div>
      <button class="switch ${isOn(d) ? 'on' : ''}" data-act="toggle" data-id="${d.id}"></button>
    </div>
    <div class="card" style="box-shadow:none;background:#fafafd">
      ${controls[d.type] || ''}
    </div>
    <div class="row gap8" style="margin-top:12px">
      <button class="btn btn-ghost grow" data-act="close-sheet">关闭</button>
      <button class="btn btn-primary grow" data-act="close-sheet">保存</button>
    </div>`);
}

function membersSheet() {
  const { dorm, me } = store.boot;
  return `<b style="font-size:15px">宿舍成员</b>
    <div class="tiny muted" style="margin:6px 0 14px">邀请码 <b style="color:#5c5ce0">${dorm.code}</b> · 同宿舍的人输入邀请码即可加入</div>
    ${dorm.members
      .map((m) => {
        const u = userOf(m.userId);
        return `<div class="row gap10" style="padding:9px 0;border-bottom:1px solid #f4f4fa">
          ${avatar(u, 32)}
          <div class="grow"><b style="font-size:12.5px">${u.name}${u.id === me.id ? '（我）' : ''}</b>
            <div class="tiny muted" style="margin-top:2px">${u.studentNo} · ${u.role}</div></div>
          <span class="tag ${u.id === 'u1' ? 'amber' : ''}">${u.id === 'u1' ? '房主' : '成员'}</span>
        </div>`;
      })
      .join('')}
    <button class="btn btn-primary btn-block" style="margin-top:14px" data-act="copy-code">复制邀请码 ${dorm.code}</button>`;
}

function newVoteSheet() {
  const opts = [['light', '灯'], ['ac', '空调'], ['curtain', '窗帘'], ['socket', '插座'], ['speaker', '音箱'], ['vacuum', '扫地机']];
  return `<b style="font-size:15px">发起投票</b>
    <div class="tiny muted" style="margin:6px 0 12px">投票通过后会自动执行对应设备动作</div>
    <input class="input" id="voteTitle" placeholder="提案内容，例如：23:00 后空调调至 27℃" />
    <div class="chip-select" style="margin-top:10px" id="voteDevice">
      ${opts.map(([v, label], i) => `<button class="chip-opt ${i === 0 ? 'on' : ''}" data-v="${v}" data-act="pick-vote-device">${label}</button>`).join('')}
    </div>
    <div class="row gap8" style="margin-top:14px">
      <button class="btn btn-ghost grow" data-act="close-sheet">取消</button>
      <button class="btn btn-primary grow" data-act="submit-vote">发布投票</button>
    </div>`;
}

/* 让弹层内的 data-act 也走委托 */
document.addEventListener('click', (e) => {
  const el = e.target.closest('[data-act="close-sheet"]');
  if (el) closeSheet();
});

boot();
