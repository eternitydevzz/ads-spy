/*! Código MaestrIA — intro tipo Matrix en azul eléctrico. Sin dependencias. */
(function () {
  'use strict';

  if (window.CMIntro) return;

  var DEFAULTS = {
    brand: 'Código Maestr',
    brandAccent: 'IA',
    labelBusy: 'Descifrando',
    labelReady: 'Acceso concedido',
    glyphs: '0123456789',
    upRatio: 0.4, // proporción de columnas que suben en vez de bajar
    rainMs: 900, // lluvia sola antes de que aparezca la marca
    charMs: 60, // retardo entre letras al descifrar la marca
    holdMs: 1000, // marca ya descifrada, antes de salir
    fadeMs: 800,
    oncePerSession: true,
    storageKey: 'cm_intro_seen'
  };

  var BG = '#02061a';
  var FADE = 'rgba(2, 6, 26, 0.08)';
  var BODY_COLORS = ['#1f6bff', '#3d8bff'];
  var HEAD_COLOR = '#eaf4ff';
  var GLOW_COLOR = '#3d8bff';
  var MONO = '"JetBrains Mono", ui-monospace, "SF Mono", Menlo, Consolas, monospace';
  var SANS = '"Inter", system-ui, -apple-system, "Segoe UI", Roboto, sans-serif';
  var CHECK_ICON =
    '<svg viewBox="0 0 16 16" width="16" height="16" aria-hidden="true">' +
    '<circle cx="8" cy="8" r="8" fill="#1f6bff"/>' +
    '<path d="M4.4 8.3l2.3 2.3 4.9-5" fill="none" stroke="#fff" stroke-width="1.9" ' +
    'stroke-linecap="round" stroke-linejoin="round"/></svg>';
  var TICK_MS = 33;
  var WARMUP_TICKS = 60;
  var ROWS_PER_DROP = 40; // en pantallas altas cada columna lleva más de una gota
  var MAX_FRAME_MS = 100;
  var RESIZE_DEBOUNCE_MS = 150;
  var MAX_TICKS_PER_FRAME = 3;
  var SCRAMBLE_EVERY = 2; // los dígitos de la marca cambian cada N ticks
  var DECODE_DELAY_MS = 300;
  var DECODE_JITTER_MS = 160;
  var CSS = [
    'html.cm-intro-lock,html.cm-intro-lock body{overflow:hidden!important}',
    '#cm-intro{position:fixed;inset:0;z-index:2147483647;overflow:hidden;background:' + BG + ';',
    'color:#fff;font-family:' + SANS + ';cursor:pointer;opacity:1;',
    '-webkit-tap-highlight-color:transparent;-webkit-font-smoothing:antialiased;',
    'transition:opacity var(--cm-fade) cubic-bezier(.16,1,.3,1)}',
    '#cm-intro *{box-sizing:border-box}',
    '#cm-intro.is-out{opacity:0;pointer-events:none}',
    '#cm-intro canvas{position:absolute;inset:0;width:100%;height:100%;display:block}',

    '#cm-intro .cm-intro__veil{position:absolute;inset:0;pointer-events:none;',
    'background:radial-gradient(ellipse 85% 55% at 50% 108%,rgba(31,107,255,.4) 0%,rgba(31,107,255,0) 70%),',
    'radial-gradient(ellipse at center,rgba(1,3,12,0) 50%,rgba(1,3,12,.9) 100%)}',
    '#cm-intro .cm-intro__center{position:absolute;inset:0;display:flex;align-items:center;',
    'justify-content:center;padding:0 16px;pointer-events:none}',
    '#cm-intro .cm-intro__card{display:flex;flex-direction:column;align-items:center;gap:1.1rem;',
    'max-width:100%;padding:clamp(1.5rem,1rem + 2.4vw,2.6rem) clamp(1.25rem,.7rem + 3vw,3.2rem);',
    'border:1.5px solid rgba(96,165,255,.9);border-radius:22px;',
    'background:linear-gradient(160deg,rgba(24,70,190,.38) 0%,rgba(3,8,32,.86) 55%,rgba(3,8,32,.9) 100%);',
    'box-shadow:0 0 0 1px rgba(31,107,255,.35),0 0 28px rgba(31,107,255,.6),0 0 96px rgba(31,107,255,.38),',
    'inset 0 0 30px rgba(31,107,255,.24);-webkit-backdrop-filter:blur(6px);backdrop-filter:blur(6px);',
    'opacity:0;transform:translateY(10px) scale(.97);',
    'transition:opacity .4s ease,transform .6s cubic-bezier(.16,1,.3,1),box-shadow .5s ease}',
    '#cm-intro.is-brand .cm-intro__card{opacity:1;transform:none}',
    '#cm-intro.is-ready .cm-intro__card{box-shadow:0 0 0 1px rgba(96,165,255,.6),0 0 36px rgba(31,107,255,.85),',
    '0 0 130px rgba(31,107,255,.55),inset 0 0 34px rgba(31,107,255,.3)}',

    '#cm-intro .cm-intro__brand{margin:0;white-space:nowrap;font:900 clamp(1.7rem,.7rem + 5.4vw,4.2rem)/1 ' + SANS + ';',
    'letter-spacing:-.035em;color:#fff;text-shadow:0 0 18px rgba(255,255,255,.35),0 0 44px rgba(61,139,255,.65)}',
    '#cm-intro .cm-intro__ch{position:relative;display:inline-block}',
    '#cm-intro .cm-intro__ch.is-space{width:.26em}',
    '#cm-intro .cm-intro__ch.is-accent{color:#2f7bff;text-shadow:0 0 18px rgba(47,123,255,.9),0 0 44px rgba(31,107,255,.7)}',
    '#cm-intro .cm-intro__final{opacity:0;transition:opacity .18s ease}',
    '#cm-intro .cm-intro__num{position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);',
    'font:500 .62em/1 ' + MONO + ';letter-spacing:0;color:#4d9bff;text-shadow:0 0 10px rgba(31,107,255,.9)}',
    '#cm-intro .cm-intro__ch.is-set .cm-intro__final{opacity:1}',
    '#cm-intro .cm-intro__ch.is-set .cm-intro__num{display:none}',

    '#cm-intro .cm-intro__chip{display:inline-flex;align-items:center;gap:.5em;padding:.5em 1em;',
    'border:1.5px solid rgba(96,165,255,.55);border-radius:999px;background:rgba(2,6,26,.6);',
    'color:#c9dcff;font:600 .82rem/1 ' + SANS + ';transition:color .3s ease,border-color .3s ease,box-shadow .3s ease}',
    '#cm-intro .cm-intro__icon{display:none;line-height:0}',
    '#cm-intro.is-ready .cm-intro__icon{display:inline-block}',
    '#cm-intro.is-ready .cm-intro__chip{color:#fff;border-color:rgba(96,165,255,.95);',
    'box-shadow:0 0 16px rgba(31,107,255,.6),inset 0 0 10px rgba(31,107,255,.3)}',

    '@media print{#cm-intro{display:none}}'
  ].join('');

  function assign(target, source) {
    var out = {};
    var key;
    for (key in target) if (Object.prototype.hasOwnProperty.call(target, key)) out[key] = target[key];
    for (key in source) if (Object.prototype.hasOwnProperty.call(source, key)) out[key] = source[key];
    return out;
  }

  function pick(list) {
    return list[Math.floor(Math.random() * list.length)];
  }

  function el(tag, className, text) {
    var node = document.createElement(tag);
    if (className) node.className = className;
    if (text) node.textContent = text;
    return node;
  }

  function urlFlag() {
    var match = /[?&]intro=([01])(?:&|$)/.exec(window.location.search);
    return match ? match[1] : null;
  }

  function alreadySeen(key) {
    try {
      return window.sessionStorage.getItem(key) === '1';
    } catch (err) {
      return false;
    }
  }

  function markSeen(key) {
    try {
      window.sessionStorage.setItem(key, '1');
    } catch (err) {
      // Almacenamiento bloqueado (modo privado): la intro simplemente se repite.
    }
  }

  function prefersReducedMotion() {
    return !!(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches);
  }

  function shouldAutoPlay(cfg) {
    var flag = urlFlag();
    if (flag === '0') return false;
    if (prefersReducedMotion()) return false;
    if (flag === '1') return true;
    return !(cfg.oncePerSession && alreadySeen(cfg.storageKey));
  }

  function whenBodyReady(callback) {
    if (document.body) {
      callback();
      return;
    }
    var observer = new MutationObserver(function () {
      if (!document.body) return;
      observer.disconnect();
      callback();
    });
    observer.observe(document.documentElement, { childList: true });
  }

  function injectStyles() {
    if (document.getElementById('cm-intro-css')) return;
    var style = el('style');
    style.id = 'cm-intro-css';
    style.textContent = CSS;
    (document.head || document.documentElement).appendChild(style);
  }

  function play(cfg) {
    var canvas = el('canvas');
    var ctx = canvas.getContext && canvas.getContext('2d');
    if (!ctx) return false;

    var root = document.documentElement;
    var overlay = el('div');
    var center = el('div', 'cm-intro__center');
    var card = el('div', 'cm-intro__card');
    var brand = el('div', 'cm-intro__brand');
    var chip = el('div', 'cm-intro__chip');
    var icon = el('span', 'cm-intro__icon');
    var label = el('span', '', cfg.labelBusy + '…');

    var target = cfg.brand + cfg.brandAccent;
    var chars = [];
    var decodeEnd = 0;
    var width = 0;
    var height = 0;
    var cell = 18;
    var rows = 0;
    var drops = [];
    var raf = 0;
    var resizeTimer = 0;
    var last = 0;
    var acc = 0;
    var elapsed = 0;
    var ticks = 0;
    var phase = 'rain';
    var finished = false;
    var removed = false;

    function randomDigit() {
      return cfg.glyphs.charAt(Math.floor(Math.random() * cfg.glyphs.length));
    }

    function buildBrand() {
      var start = cfg.rainMs + DECODE_DELAY_MS;
      decodeEnd = start + (target.length - 1) * cfg.charMs + DECODE_JITTER_MS;
      for (var i = 0; i < target.length; i++) {
        var ch = target.charAt(i);
        var node = el('span', 'cm-intro__ch');
        node.setAttribute('aria-hidden', 'true');
        brand.appendChild(node);
        if (ch === ' ') {
          node.className += ' is-space';
          continue;
        }
        if (i >= cfg.brand.length) node.className += ' is-accent';
        var num = el('span', 'cm-intro__num', randomDigit());
        node.appendChild(el('span', 'cm-intro__final', ch));
        node.appendChild(num);
        var settleAt = start + i * cfg.charMs + Math.random() * DECODE_JITTER_MS;
        chars.push({ node: node, num: num, settleAt: settleAt, settled: false });
      }
    }

    function renderBrand() {
      for (var i = 0; i < chars.length; i++) {
        var ch = chars[i];
        if (ch.settled) continue;
        if (elapsed >= ch.settleAt) {
          ch.settled = true;
          ch.node.className += ' is-set';
        } else {
          ch.num.textContent = randomDigit();
        }
      }
    }

    function newDrop(index, seeded) {
      var up = Math.random() < cfg.upRatio;
      var offscreen = Math.random() * 10;
      return {
        index: index,
        x: index * cell + cell / 2,
        up: up,
        speed: 0.35 + Math.random() * 0.65,
        pos: seeded ? Math.random() * rows : up ? rows + offscreen : -offscreen,
        row: null,
        glyph: '',
        alpha: 0.3 + Math.random() * 0.7,
        color: pick(BODY_COLORS)
      };
    }

    function drawGlyph(column, isHead) {
      ctx.globalAlpha = isHead ? Math.min(1, column.alpha + 0.25) : column.alpha;
      ctx.fillStyle = isHead ? HEAD_COLOR : column.color;
      ctx.shadowBlur = isHead ? 10 : 0;
      ctx.fillText(column.glyph, column.x, column.row * cell);
    }

    function tick() {
      ticks++;
      ctx.globalAlpha = 1;
      ctx.shadowBlur = 0;
      ctx.fillStyle = FADE;
      ctx.fillRect(0, 0, width, height);

      for (var i = 0; i < drops.length; i++) {
        var column = drops[i];
        column.pos += column.up ? -column.speed : column.speed;
        var row = Math.floor(column.pos);
        if (row !== column.row) {
          if (column.glyph) drawGlyph(column, false);
          column.row = row;
          column.glyph = randomDigit();
          drawGlyph(column, true);
        }
        if (column.up ? row < -1 : row > rows) drops[i] = newDrop(column.index, false);
      }
    }

    function setupCanvas() {
      var dpr = Math.min(window.devicePixelRatio || 1, 2);
      width = window.innerWidth;
      height = window.innerHeight;
      cell = width < 640 ? 14 : 18;
      rows = Math.ceil(height / cell) + 1;
      canvas.width = Math.round(width * dpr);
      canvas.height = Math.round(height * dpr);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.font = '500 ' + (cell - 2) + 'px ' + MONO;
      ctx.textAlign = 'center';
      ctx.textBaseline = 'top';
      ctx.shadowColor = GLOW_COLOR;
      ctx.fillStyle = BG;
      ctx.fillRect(0, 0, width, height);

      var perColumn = Math.max(1, Math.round(rows / ROWS_PER_DROP));
      drops = [];
      for (var i = 0; i < Math.ceil(width / cell); i++) {
        for (var d = 0; d < perColumn; d++) drops.push(newDrop(i, true));
      }
      // Precalienta las estelas para que el primer fotograma ya sea lluvia completa.
      for (var t = 0; t < WARMUP_TICKS; t++) tick();
    }

    function advanceTimeline() {
      if (phase === 'rain' && elapsed >= cfg.rainMs) {
        phase = 'decode';
        overlay.classList.add('is-brand');
      }
      if (phase === 'decode') {
        if (ticks % SCRAMBLE_EVERY === 0 || elapsed >= decodeEnd) renderBrand();
        if (elapsed >= decodeEnd) {
          phase = 'hold';
          label.textContent = cfg.labelReady;
          overlay.classList.add('is-ready');
        }
      }
      if (phase === 'hold' && elapsed >= decodeEnd + cfg.holdMs) finish();
    }

    function remove() {
      if (removed) return;
      removed = true;
      window.cancelAnimationFrame(raf);
      window.clearTimeout(resizeTimer);
      window.removeEventListener('resize', onResize);
      window.removeEventListener('keydown', onKey, true);
      root.classList.remove('cm-intro-lock');
      if (overlay.parentNode) overlay.parentNode.removeChild(overlay);
      CMIntro.playing = false;
      window.dispatchEvent(new CustomEvent('cm-intro:done'));
    }

    function finish() {
      if (finished) return;
      finished = true;
      phase = 'out';
      overlay.classList.add('is-out');
      root.classList.remove('cm-intro-lock');
      window.setTimeout(remove, cfg.fadeMs + 50);
    }

    function frame(now) {
      if (removed) return;
      try {
        // Un framework que rehidrata el documento puede descolgar el overlay.
        if (!overlay.isConnected) document.body.appendChild(overlay);
        var delta = Math.min(now - last, MAX_FRAME_MS);
        last = now;
        elapsed += delta;
        acc += delta;
        for (var n = 0; acc >= TICK_MS && n < MAX_TICKS_PER_FRAME; n++) {
          tick();
          acc -= TICK_MS;
        }
        if (acc > TICK_MS) acc = 0;
        advanceTimeline();
        raf = window.requestAnimationFrame(frame);
      } catch (err) {
        if (window.console) console.error('[cm-intro]', err);
        remove();
      }
    }

    function onResize() {
      window.clearTimeout(resizeTimer);
      resizeTimer = window.setTimeout(function () {
        // En móvil la barra del navegador cambia el alto al hacer scroll: no se reinicia por eso.
        if (!removed && (window.innerWidth !== width || window.innerHeight > height)) setupCanvas();
      }, RESIZE_DEBOUNCE_MS);
    }

    function onKey(event) {
      if (event.metaKey || event.ctrlKey || event.altKey) return;
      if (event.key === 'Escape' || event.key === 'Enter' || event.key === ' ') {
        event.preventDefault();
        finish();
      }
    }

    injectStyles();
    overlay.id = 'cm-intro';
    overlay.style.setProperty('--cm-fade', cfg.fadeMs + 'ms');
    canvas.setAttribute('aria-hidden', 'true');
    brand.setAttribute('role', 'img');
    brand.setAttribute('aria-label', target);
    icon.innerHTML = CHECK_ICON;

    chip.appendChild(icon);
    chip.appendChild(label);
    card.appendChild(brand);
    card.appendChild(chip);
    center.appendChild(card);
    overlay.appendChild(canvas);
    overlay.appendChild(el('div', 'cm-intro__veil'));
    overlay.appendChild(center);

    buildBrand();
    setupCanvas();

    root.classList.add('cm-intro-lock');
    document.body.appendChild(overlay);
    overlay.addEventListener('click', finish);
    window.addEventListener('keydown', onKey, true);
    window.addEventListener('resize', onResize);

    last = window.performance.now();
    raf = window.requestAnimationFrame(frame);
    return true;
  }

  var CMIntro = {
    playing: false,
    /** Lanza la intro a mano (ignora "una vez por sesión"). */
    play: function (overrides) {
      if (CMIntro.playing || !document.body) return false;
      var cfg = assign(assign(DEFAULTS, window.CM_INTRO_CONFIG || {}), overrides || {});
      CMIntro.playing = play(cfg);
      return CMIntro.playing;
    }
  };

  window.CMIntro = CMIntro;

  var config = assign(DEFAULTS, window.CM_INTRO_CONFIG || {});
  var autoPlay = shouldAutoPlay(config);
  if (autoPlay) markSeen(config.storageKey);
  whenBodyReady(function () {
    if (autoPlay) CMIntro.play();
  });
})();
