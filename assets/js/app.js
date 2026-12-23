/* 꿀템공략 링크 페이지 — 상품 검색/필터 로직
 *
 * 상품은 data/products.json 하나만 고치면 됩니다. (README.md 참고)
 * 필드: code(제품번호) · title(이름) · category(it|living|car) · summary(한줄평)
 *       price(가격대) · image(썸네일 경로, 선택) · url(쿠팡 링크) · tags(검색 키워드, 선택)
 *       channels(채널별 쿠팡 링크, 선택: instagram|threads|tiktok — 없으면 url로 연결)
 */
(function () {
  'use strict';

  var CAT_LABEL = { it: '디지털·IT', living: '생활·수납', car: '차량·캠핑', toy: '완구·퍼즐', fitness: '운동·홈트', kitchen: '요리·양념' };
  var CAT_EMOJI = { it: '💡', living: '🧺', car: '🚗', toy: '🧩', fitness: '💪', kitchen: '🍳' };

  var state = { all: [], q: '', cat: 'all' };

  var $q = document.getElementById('q');
  var $clear = document.getElementById('clear');
  var $list = document.getElementById('list');
  var $count = document.getElementById('count');
  var $empty = document.getElementById('empty');
  var $notice = document.getElementById('notice');
  var $loading = document.getElementById('loading');
  var $toast = document.getElementById('toast');
  var $quick = document.getElementById('quickpicks');
  var catButtons = Array.prototype.slice.call(document.querySelectorAll('.cat'));

  /* ── 유틸 ───────────────────────────── */
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  function pad(code) {
    return String(code == null ? '' : code).trim().padStart(3, '0');
  }

  /* ── 유입·클릭 추적 (GoatCounter) ───── */
  // SNS 링크에 붙이는 유입 꼬리표. syncUrl()이 주소를 다시 쓸 때 지우지 않는다.
  var TRACK_KEYS = ['utm_source', 'utm_medium', 'utm_campaign', 'utm_content', 'utm_term', 'ref', 'src', 'source'];

  function track(vars) {
    var g = window.goatcounter;
    if (!g || typeof g.count !== 'function') return;
    try { g.count(vars); } catch (e) { /* 추적 실패가 화면 동작을 막지 않게 */ }
  }

  // count.js(async)가 아직 안 왔으면 잠깐 기다렸다 보낸다.
  function trackWhenReady(vars, tries) {
    if (window.goatcounter && typeof window.goatcounter.count === 'function') return track(vars);
    tries = tries || 0;
    if (tries < 20) setTimeout(function () { trackWhenReady(vars, tries + 1); }, 250);
  }

  /* ── 채널별 쿠팡 링크 분기 ─────────── */
  // SNS 링크의 utm_source(또는 ref/src/source)로 이 방문의 채널을 정하고,
  // 그 채널의 쿠팡 파트너스 링크(채널 아이디)로 보낸다. 없으면 기본 url을 쓴다.
  var CHANNEL_ALIAS = {
    instagram: 'instagram', insta: 'instagram', ig: 'instagram',
    threads: 'threads', thread: 'threads', th: 'threads',
    tiktok: 'tiktok', 'tik-tok': 'tiktok', tt: 'tiktok'
  };

  function channelFromUrl() {
    var p = new URLSearchParams(window.location.search);
    var raw = (p.get('utm_source') || p.get('ref') || p.get('src') || p.get('source') || '').trim().toLowerCase();
    return CHANNEL_ALIAS[raw] || '';
  }

  function linkFor(product) {
    var ch = channelFromUrl();
    var byChannel = product && product.channels ? product.channels[ch] : '';
    if (ch && typeof byChannel === 'string' && /^https?:\/\//i.test(byChannel)) return byChannel;
    return product ? product.url : '';
  }

  function byCode(code) {
    for (var i = 0; i < state.all.length; i++) {
      if (pad(state.all[i].code) === code) return state.all[i];
    }
    return null;
  }

  function norm(s) {
    return String(s == null ? '' : s).toLowerCase().replace(/\s+/g, '');
  }

  /* 검색어를 제목에 하이라이트 (이스케이프 후 안전하게) */
  function highlight(text, q) {
    var safe = esc(text);
    if (!q || /^\d+$/.test(q)) return safe;
    var needle = esc(q).replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
    if (!needle) return safe;
    try {
      return safe.replace(new RegExp('(' + needle + ')', 'ig'), '<mark>$1</mark>');
    } catch (e) {
      return safe;
    }
  }

  /* ── 필터 ───────────────────────────── */
  function matches(p, rawQ) {
    var q = norm(rawQ);
    if (!q) return true;
    var code = pad(p.code);

    // 숫자만 입력하면 제품번호로만 찾는다 (가격·수량에 잘못 걸리지 않도록)
    if (/^\d+$/.test(q)) {
      return code.indexOf(q.padStart(3, '0')) !== -1 || code.indexOf(q) !== -1;
    }
    var hay = [
      code, p.title, p.summary, p.price, p.category,
      CAT_LABEL[p.category] || '', (p.tags || []).join(' ')
    ].map(norm).join(' ');
    return hay.indexOf(q) !== -1;
  }

  function filtered() {
    return state.all.filter(function (p) {
      if (state.cat !== 'all' && p.category !== state.cat) return false;
      if (p.hidden) return false;
      return matches(p, state.q);
    });
  }

  /* ── 렌더 ───────────────────────────── */
  function cardHTML(p) {
    var code = pad(p.code);
    var cat = CAT_LABEL[p.category] || '기타';
    var url = linkFor(p);
    var hasUrl = typeof url === 'string' && /^https?:\/\//i.test(url);
    var thumb = p.image
      ? '<img src="' + esc(p.image) + '" alt="" loading="lazy" decoding="async">'
      : '<span class="thumb-emoji">' + esc(p.emoji || CAT_EMOJI[p.category] || '🛍️') + '</span>';

    var inner =
      '<div class="thumb">' + thumb + '<span class="thumb-code">' + esc(code) + '</span></div>' +
      '<div class="body">' +
        '<div class="meta">' +
          '<span class="tag-cat">' + esc(cat) + '</span>' +
        '</div>' +
        '<h2 class="title">' + highlight(p.title || '', state.q) + '</h2>' +
        (p.summary ? '<p class="summary">' + esc(p.summary) + '</p>' : '') +
        (p.price ? '<span class="price">' + esc(p.price) + '</span>' : '') +
      '</div>' +
      '<span class="go" aria-hidden="true">' +
        '<svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"><path d="M9 5l7 7-7 7"/></svg>' +
      '</span>';

    if (hasUrl) {
      return '<a class="card" href="' + esc(url) + '" target="_blank" rel="noopener noreferrer sponsored"' +
        ' data-code="' + esc(code) + '" aria-label="' + esc(code + ' ' + (p.title || '') + ' 쿠팡에서 보기') + '">' +
        inner + '</a>';
    }
    return '<article class="card" role="button" tabindex="0" data-code="' + esc(code) + '"' +
      ' aria-label="' + esc(code + ' ' + (p.title || '') + ' — 링크 준비 중') + '">' + inner + '</article>';
  }

  function render() {
    var rows = filtered();
    $list.innerHTML = rows.map(cardHTML).join('');
    $empty.hidden = rows.length !== 0;
    $list.hidden = rows.length === 0;

    // 검색·카테고리 필터로 목록을 좁혔을 때는 첫 화면 추천 카드를 숨긴다 (기본 화면에서만 보임)
    if ($quick) $quick.hidden = !!(state.q || state.cat !== 'all');

    var label;
    if (state.q) {
      label = '<b>' + rows.length + '</b>개 · <span class="q-word">‘' + esc(state.q) + '’</span> 검색 결과';
    } else if (state.cat !== 'all') {
      label = CAT_LABEL[state.cat] + ' · <b>' + rows.length + '</b>개';
    } else {
      label = '전체 <b>' + rows.length + '</b>개 상품';
    }
    $count.innerHTML = label;
  }

  function renderCatCounts() {
    catButtons.forEach(function (b) {
      var cat = b.getAttribute('data-cat');
      var n = state.all.filter(function (p) {
        return !p.hidden && (cat === 'all' || p.category === cat);
      }).length;
      var span = b.querySelector('.cat-n');
      if (span) span.textContent = n ? n : '';
      // 상품이 하나도 없는 카테고리는 칩을 감춘다. (그 카테고리 상품이 추가되면 자동으로 다시 나타남)
      b.hidden = n === 0;
    });
  }

  /* ── 상태 변경 ──────────────────────── */
  function setCat(cat) {
    state.cat = cat;
    catButtons.forEach(function (b) {
      var on = b.getAttribute('data-cat') === cat;
      b.classList.toggle('is-on', on);
      b.setAttribute('aria-pressed', on ? 'true' : 'false');
    });
  }

  function syncUrl() {
    if (!window.history || !window.history.replaceState) return;
    var cur = new URLSearchParams(window.location.search);
    var params = new URLSearchParams();
    if (state.q) params.set('q', state.q);
    if (state.cat !== 'all') params.set('cat', state.cat);
    // SNS에서 들어온 유입 꼬리표는 검색·카테고리를 눌러도 유지한다.
    TRACK_KEYS.forEach(function (k) {
      var v = cur.get(k);
      if (v) params.set(k, v);
    });
    var qs = params.toString();
    try {
      history.replaceState(null, '', window.location.pathname + (qs ? '?' + qs : '') + window.location.hash);
    } catch (e) { /* file:// 등에서는 무시 */ }
  }

  function setQuery(v) {
    state.q = v;
    $clear.hidden = !v;
    render();
    syncUrl();
  }

  /* ── 토스트 ─────────────────────────── */
  var toastTimer = null;
  function toast(msg) {
    $toast.textContent = msg;
    $toast.classList.add('on');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { $toast.classList.remove('on'); }, 2600);
  }

  /* ── 이벤트 ─────────────────────────── */
  var composing = false;
  $q.addEventListener('compositionstart', function () { composing = true; });
  $q.addEventListener('compositionend', function () { composing = false; setQuery($q.value); });
  $q.addEventListener('input', function () {
    if (composing) return;
    setQuery($q.value);
  });
  $q.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') { $q.value = ''; setQuery(''); }
  });

  $clear.addEventListener('click', function () {
    $q.value = '';
    setQuery('');
    $q.focus();
  });

  catButtons.forEach(function (b) {
    b.addEventListener('click', function () {
      setCat(b.getAttribute('data-cat'));
      render();
      syncUrl();
    });
  });

  document.getElementById('reset').addEventListener('click', function () {
    $q.value = '';
    state.q = '';
    $clear.hidden = true;
    setCat('all');
    render();
    syncUrl();
    window.scrollTo({ top: 0, behavior: 'smooth' });
  });

  $list.addEventListener('click', function (e) {
    var card = e.target.closest('.card');
    if (!card) return;
    if (card.tagName === 'A') {
      // 쿠팡 이동은 그대로 두고 클릭 이벤트만 보낸다 (sendBeacon이라 이동에 영향 없음)
      var code = card.getAttribute('data-code') || '';
      var item = byCode(code);
      var ch = channelFromUrl();
      track({
        path: 'click-' + code,
        title: '상품클릭 ' + code + (ch ? ' [' + ch + ']' : '') + (item && item.title ? ' ' + item.title : ''),
        event: true
      });
      return;
    }
    // 링크가 아직 없는 카드: 준비 중 안내
    e.preventDefault();
    toast('🔧 이 상품의 쿠팡 링크를 준비 중이에요. 곧 연결됩니다!');
  });
  $list.addEventListener('keydown', function (e) {
    if (e.key !== 'Enter' && e.key !== ' ' && e.key !== 'Spacebar') return;
    var card = e.target.closest('.card');
    if (!card || card.tagName === 'A') return;
    e.preventDefault();
    toast('🔧 이 상품의 쿠팡 링크를 준비 중이에요. 곧 연결됩니다!');
  });

  /* ── 첫 화면 추천 카드 (build_seo.py가 정적 HTML로 생성) ──
     채널별 쿠팡 링크(?ref=instagram 등)를 같은 규칙으로 바꾸고 클릭을 센다. */
  function updateQuickPicks() {
    if (!$quick) return;
    var links = $quick.querySelectorAll('a.qp[data-code]');
    Array.prototype.forEach.call(links, function (a) {
      var item = byCode(a.getAttribute('data-code') || '');
      if (!item) { a.hidden = true; return; }
      var url = linkFor(item);
      if (typeof url === 'string' && /^https?:\/\//i.test(url)) {
        a.setAttribute('href', url);
        a.setAttribute('target', '_blank');
        a.setAttribute('rel', 'sponsored noopener noreferrer');
      }
    });
  }

  if ($quick) {
    $quick.addEventListener('click', function (e) {
      var a = e.target.closest('a.qp');
      if (!a) return;
      var code = a.getAttribute('data-code') || '';
      var item = byCode(code);
      var ch = channelFromUrl();
      track({
        path: 'click-' + code,
        title: '상품클릭 ' + code + (ch ? ' [' + ch + ']' : '') + (item && item.title ? ' ' + item.title : ''),
        event: true
      });
    });
  }

  /* ── 시작 ───────────────────────────── */
  function fromUrl() {
    var params = new URLSearchParams(window.location.search);
    var q = params.get('q') || '';
    var cat = params.get('cat') || 'all';
    if (q) { $q.value = q; state.q = q; $clear.hidden = false; }
    if (['all', 'it', 'living', 'car', 'toy', 'fitness', 'kitchen'].indexOf(cat) !== -1) setCat(cat);
    // ?q=001 처럼 특정 상품으로 들어온 방문은 따로 남긴다 (유입 채널별 관심 상품 파악용)
    if (/^\d+$/.test(q.trim())) {
      var code = pad(q.trim());
      trackWhenReady({ path: 'view-' + code, title: '상품 딥링크 ' + code, event: true });
    }
  }

  function boot() {
    fromUrl();
    fetch('data/products.json', { cache: 'no-store' })
      .then(function (r) {
        if (!r.ok) throw new Error('HTTP ' + r.status);
        return r.json();
      })
      .then(function (data) {
        state.all = (data.products || []).slice().sort(function (a, b) {
          return pad(a.code).localeCompare(pad(b.code));
        });
        $notice.hidden = state.all.length === 0;
        $loading.remove();
        renderCatCounts();
        updateQuickPicks();
        // 상품이 없는 카테고리로 들어온 옛 링크(?cat=living 등)는 전체로 돌린다
        if (state.cat !== 'all' && !state.all.some(function (p) { return !p.hidden && p.category === state.cat; })) {
          setCat('all');
        }
        render();
      })
      .catch(function (err) {
        $loading.remove();
        $count.textContent = '';
        $empty.hidden = false;
        $empty.innerHTML =
          '<p class="empty-title">상품 목록을 불러오지 못했어요</p>' +
          '<p class="empty-sub">잠시 후 새로고침 해 주세요. (' + esc(err.message) + ')</p>';
      });
  }

  boot();
})();
