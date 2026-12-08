(() => {
  'use strict';
  const API = '/api/snapshot';
  const $ = (selector) => document.querySelector(selector);
  const escText = (node, value) => {
    node.textContent = value == null ? '' : String(value);
  };
  const trustedUrl = (raw) => {
    try {
      const url = new URL(raw);
      return url.protocol === 'https:' ? url.href : '';
    } catch (_) {
      return '';
    }
  };
  const dateFmt = (value, withTime = false) => {
    if (!value) return '时间未提供';
    const date = new Date(value);
    if (Number.isNaN(date.getTime())) return '时间格式未知';
    return new Intl.DateTimeFormat(
      'zh-CN',
      withTime
        ? {
            year: 'numeric',
            month: '2-digit',
            day: '2-digit',
            hour: '2-digit',
            minute: '2-digit',
            timeZone: 'Asia/Shanghai',
          }
        : { year: 'numeric', month: '2-digit', day: '2-digit', timeZone: 'Asia/Shanghai' },
    ).format(date);
  };
  const safeAnchor = (url, label) => {
    const href = trustedUrl(url);
    if (!href) return document.createTextNode(label || '来源链接不可用');
    const a = document.createElement('a');
    a.href = href;
    a.target = '_blank';
    a.rel = 'noopener noreferrer';
    a.textContent = label || '查看原始来源';
    return a;
  };
  const clear = (el) => {
    el.replaceChildren();
  };
  const showEmpty = (el, message) => {
    clear(el);
    el.className = 'empty-state';
    escText(el, message);
  };
  function renderFilings(items) {
    const root = $('#filings');
    $('#filing-count').textContent = String(items.length);
    if (!items.length)
      return showEmpty(
        root,
        '暂无已确认的最新文件。连接快照后，此处会显示文件标题与原始披露链接。',
      );
    root.className = 'item-list';
    clear(root);
    items.forEach((item) => {
      const row = document.createElement('div');
      row.className = 'data-item';
      const main = document.createElement('div');
      main.className = 'item-main';
      const link = safeAnchor(
        item.document_url || item.url,
        item.title || item.form || '未命名披露',
      );
      main.append(link);
      const sub = document.createElement('div');
      sub.className = 'item-sub';
      sub.textContent = `${item.form || 'SEC 文件'} · 提交 ${dateFmt(item.filed_at)}${item.report_date ? ` · 报告期 ${dateFmt(item.report_date)}` : ''}`;
      main.append(sub);
      row.append(main);
      row.append(safeAnchor(item.url, 'SEC'));
      root.append(row);
    });
  }
  function renderFinancials(items, sourceStatus = 'unavailable') {
    const root = $('#financials');
    $('#financial-count').textContent = String(items.length);
    if (!items.length) return showEmpty(root, '暂无已确认的财务指标。不会以估算值填补空缺。');
    root.className = 'item-list';
    clear(root);
    items.forEach((item) => {
      const row = document.createElement('div');
      row.className = 'data-item';
      const main = document.createElement('div');
      main.className = 'item-main';
      main.append(safeAnchor(item.url, item.label || '未命名指标'));
      const sub = document.createElement('div');
      sub.className = 'item-sub';
      sub.textContent = `${item.period || '期间未提供'}${item.period_end ? ` · 截至 ${dateFmt(item.period_end)}` : ''}${item.duration ? ` · ${item.duration}` : ''}${item.basis ? ` · ${item.basis}` : ''}`;
      const label = String(item.label || '').toLowerCase();
      if ((sourceStatus === 'live' || sourceStatus === 'seed') && /expense|成本|费用/.test(label)) {
        const revenue = items.find(
          (candidate) =>
            /revenue|收入/.test(String(candidate.label || '').toLowerCase()) &&
            candidate.period === item.period &&
            candidate.period_end === item.period_end &&
            candidate.basis === item.basis &&
            candidate.value != null &&
            Number(candidate.value) !== 0,
        );
        if (revenue && item.value != null)
          sub.textContent += ` · 同期费用/收入 ${((Number(item.value) / Number(revenue.value)) * 100).toFixed(1)}%`;
      }
      main.append(sub);
      const val = document.createElement('div');
      val.className = 'item-value';
      const amount = item.value == null || item.value === '' ? NaN : Number(item.value);
      const unit = String(item.unit || '');
      const display = Number.isFinite(amount)
        ? unit === 'USD' || unit === '美元'
          ? `${new Intl.NumberFormat('zh-CN', { maximumFractionDigits: 2 }).format(amount / 1e8)} 亿美元`
          : `${new Intl.NumberFormat('zh-CN', { maximumFractionDigits: 2 }).format(amount)} ${unit}`
        : '数值不可用';
      val.textContent = display;
      row.append(main, val);
      root.append(row);
    });
  }
  const categoryLabels = {
    ipo_sale: 'IPO 出售',
    sale: '已发生出售',
    tax_withholding: '税务扣缴',
    proposed_sale: '拟议出售',
    prospectus_sale: '招股书计划',
    other: '其他申报',
  };
  function isIntent(item) {
    return ['proposed_sale', 'prospectus_sale'].includes(item.category);
  }
  function isActualSale(item) {
    return ['sale', 'ipo_sale'].includes(item.category);
  }
  function renderOwnership(items, filter = 'all') {
    const root = $('#ownership');
    $('#ownership-count').textContent = String(items.length);
    const shown = items.filter(
      (item) =>
        filter === 'all' ||
        (filter === 'actual' && isActualSale(item)) ||
        (filter === 'intent' && isIntent(item)),
    );
    if (!shown.length)
      return showEmpty(root, items.length ? '此筛选下暂无申报。' : '暂无已确认的持有人申报。');
    root.className = 'item-list';
    clear(root);
    shown.forEach((item) => {
      const row = document.createElement('div');
      row.className = 'data-item';
      const main = document.createElement('div');
      main.className = 'item-main';
      const name = document.createElement('div');
      name.append(
        safeAnchor(item.url, `${item.name || '未具名持有人'}${item.role ? ` · ${item.role}` : ''}`),
      );
      main.append(name);
      const sub = document.createElement('div');
      sub.className = 'item-sub';
      const tradeDate = item.trade_date || item.transaction_date || item.date;
      sub.textContent = `${categoryLabels[item.category] || '类别未标注'} · ${item.code || '代码未知'}${tradeDate ? ` · 交易日 ${dateFmt(tradeDate)}` : ''}${item.filed_at ? ` · 披露日 ${dateFmt(item.filed_at)}` : ''}`;
      if (item.shares != null)
        sub.textContent += ` · ${new Intl.NumberFormat('zh-CN').format(item.shares)} 股`;
      if (item.amount_usd != null || item.amount != null) {
        const amount = item.amount_usd ?? item.amount;
        sub.textContent += ` · ${new Intl.NumberFormat('zh-CN', { maximumFractionDigits: 2 }).format(Number(amount))} 美元`;
      }
      if (item.note) sub.textContent += ` · ${item.note}`;
      main.append(sub);
      const badge = document.createElement('span');
      badge.className = `badge ${isIntent(item) ? 'intent' : 'actual'}`;
      badge.textContent = isIntent(item)
        ? '拟议 / 计划'
        : isActualSale(item)
          ? '已披露售股'
          : '其他申报';
      row.append(main, badge);
      root.append(row);
    });
  }
  function renderCommunity(data) {
    const root = $('#community');
    const items = Array.isArray(data?.community) ? data.community : [];
    const src = data?.sources?.community || {};
    const state = src.status || 'unavailable';
    const labels = { live: '已同步', stale: '数据较旧', seed: '种子数据', unavailable: '不可用' };
    $('#community-state').textContent = labels[state] || '状态未知';
    $('#community-meta').textContent =
      `状态：${labels[state] || state}${src.last_success ? ` · 最近成功 ${dateFmt(src.last_success, true)}` : ''}${src.last_attempt ? ` · 最近尝试 ${dateFmt(src.last_attempt, true)}` : ''}${src.detail ? ` · ${src.detail}` : ''}`;
    if (!items.length)
      return showEmpty(
        root,
        state === 'unavailable' ? '社区源当前不可用，暂无可验证条目。' : '暂无可验证的社区条目。',
      );
    root.className = 'item-list';
    clear(root);
    items.forEach((item) => {
      const row = document.createElement('div');
      row.className = 'data-item';
      const main = document.createElement('div');
      main.className = 'item-main';
      main.append(safeAnchor(item.url, item.title || '社区讨论'));
      const sub = document.createElement('div');
      sub.className = 'item-sub';
      sub.textContent = `${dateFmt(item.created_at, true)} · ${Number(item.comments) || 0} 条评论 · ${Number(item.points) || 0} 赞`;
      main.append(sub);
      row.append(main);
      root.append(row);
    });
  }
  function renderSourceStatus(data) {
    let box = $('#source-status');
    if (!box) {
      box = document.createElement('div');
      box.id = 'source-status';
      box.className = 'source-status';
      $('.statusline').after(box);
    }
    const sources = data?.sources || {};
    const labels = { filings: '文件', financials: '财务', ownership: '持股', community: '社区' };
    box.replaceChildren();
    Object.keys(labels).forEach((key) => {
      const src = sources[key] || {};
      const label = document.createElement('span');
      const status = src.status || 'unavailable';
      const names = {
        live: '已同步',
        stale: '上次成功数据',
        seed: '历史资料',
        unavailable: '暂不可用',
      };
      const time = status === 'live' ? src.last_success : src.last_attempt;
      const blocked = status !== 'live' && /HTTP 403/.test(src.detail || '');
      label.textContent = `${labels[key]} · ${names[status] || status}${blocked ? '（源站 403）' : ''}${time ? ` · ${dateFmt(time, true)}` : ''}`;
      if (src.detail) label.title = src.detail;
      box.append(label);
    });
  }
  function initChart() {
    const fallback = $('#chart-fallback');
    const container = fallback.parentElement;
    const chart = $('#tradingview_chart');
    const check = () => {
      const available = Boolean(chart.querySelector('iframe'));
      fallback.hidden = available;
      container.classList.toggle('chart-unavailable', !available);
      if (!available) fallback.querySelector('strong').textContent = '行情图暂不可用';
    };
    const script = document.createElement('script');
    script.src = 'https://s3.tradingview.com/external-embedding/embed-widget-advanced-chart.js';
    script.async = true;
    script.type = 'text/javascript';
    script.text = JSON.stringify({
      autosize: true,
      symbol: 'NASDAQ:ANT',
      interval: 'D',
      timezone: 'America/New_York',
      theme: 'light',
      style: '1',
      locale: 'zh_CN',
      allow_symbol_change: false,
      calendar: false,
      support_host: 'https://www.tradingview.com',
    });
    script.onload = () => setTimeout(check, 1200);
    script.onerror = check;
    chart.append(script);
    setTimeout(check, 7000);
  }
  let snapshot = null,
    fetching = false;
  async function refresh() {
    if (fetching) return;
    fetching = true;
    const btn = $('#refresh');
    btn.disabled = true;
    $('#fetch-status').textContent = '正在读取最新快照…';
    try {
      const response = await fetch(API, {
        method: 'GET',
        headers: { Accept: 'application/json' },
        cache: 'no-store',
      });
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      const data = await response.json();
      snapshot = data;
      $('#fetch-status').textContent = '已读取本地数据';
      $('#generated').textContent = dateFmt(data.generated_at, true);
      renderFilings(Array.isArray(data.filings) ? data.filings : []);
      renderFinancials(
        Array.isArray(data.financials) ? data.financials : [],
        data.sources?.financials?.status,
      );
      renderOwnership(
        Array.isArray(data.ownership) ? data.ownership : [],
        $('.filter.active')?.dataset.filter || 'all',
      );
      renderCommunity(data);
      renderSourceStatus(data);
    } catch (error) {
      const forbidden = /HTTP 403/.test(error.message);
      $('#fetch-status').textContent = forbidden
        ? '数据接口拒绝访问（403）'
        : `暂时无法读取最新快照${snapshot ? ' · 保留上次显示' : ''}`;
      if (!snapshot) $('#generated').textContent = '等待可用快照';
    } finally {
      fetching = false;
      btn.disabled = false;
    }
  }
  document.querySelectorAll('.filter').forEach((button) => {
    if (button.dataset.filter === 'actual') button.textContent = '已披露售股';
    button.setAttribute('aria-pressed', button.classList.contains('active') ? 'true' : 'false');
    button.addEventListener('click', () => {
      document.querySelectorAll('.filter').forEach((b) => {
        b.classList.toggle('active', b === button);
        b.setAttribute('aria-pressed', b === button ? 'true' : 'false');
      });
      if (snapshot)
        renderOwnership(
          Array.isArray(snapshot.ownership) ? snapshot.ownership : [],
          button.dataset.filter,
        );
    });
  });
  $('#refresh').addEventListener('click', refresh);
  $('#today').textContent = new Intl.DateTimeFormat('zh-CN', {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
  }).format(new Date());
  initChart();
  refresh();
  window.setInterval(refresh, 60000);
})();
