/* ==========================================================================
   临汾一中 2522 班 · 动效引擎 Motion Engine
   在 <head> 中同步加载：立即给 <html> 加 .js，DOM 相关工作推迟到就绪后。
   ========================================================================== */
(function (w, d) {
  'use strict';

  var root = d.documentElement;
  var M = w.Motion = {};

  M.reduce = w.matchMedia('(prefers-reduced-motion: reduce)').matches;
  M.fine = w.matchMedia('(hover: hover) and (pointer: fine)').matches;
  root.classList.add('js');

  /* 本次会话的第一个落地页（首页据此决定是否播放开场） */
  try {
    M.firstLanding = !w.sessionStorage.getItem('c2522-visited');
    w.sessionStorage.setItem('c2522-visited', '1');
  } catch (e) { M.firstLanding = false; }

  var slice = Array.prototype.slice;
  M.$$ = function (sel, scope) { return slice.call((scope || d).querySelectorAll(sel)); };
  M.ready = function (fn) {
    if (d.readyState !== 'loading') fn();
    else d.addEventListener('DOMContentLoaded', fn);
  };
  M.raf2 = function (fn) { requestAnimationFrame(function () { requestAnimationFrame(fn); }); };
  M.clamp = function (v, a, b) { return v < a ? a : v > b ? b : v; };

  /* ------------------------------------------------------------------
     拆字：汉字逐字、英文/数字成词；保留 <strong>/<br> 等结构
     mode 'chars' → <span.sx><span.sx-i>字</span></span>（遮罩上升）
     mode 'ink'   → <span.ink-c>字</span>（行内，逐字晕开，不破坏断行）
     读屏器读到的是一份完整的隐藏文本，视觉拆分部分 aria-hidden。
     ------------------------------------------------------------------ */
  var TOKEN = /(\s+)|([A-Za-z0-9][A-Za-z0-9.,:'’\-+\/&]*)|([\s\S])/g;

  M.split = function (el, mode) {
    if (!el || el.classList.contains('is-split')) return el;
    mode = mode || 'chars';
    var plain = el.textContent.replace(/\s+/g, ' ').trim();
    var vis = d.createElement('span');
    vis.className = 'split-vis';
    vis.setAttribute('aria-hidden', 'true');
    while (el.firstChild) vis.appendChild(el.firstChild);

    var n = 0;
    (function walk(node) {
      var kids = slice.call(node.childNodes);
      for (var k = 0; k < kids.length; k++) {
        var c = kids[k];
        if (c.nodeType === 3) {
          var s = c.nodeValue, frag = d.createDocumentFragment(), m;
          TOKEN.lastIndex = 0;
          while ((m = TOKEN.exec(s))) {
            if (m[1]) { frag.appendChild(d.createTextNode(m[1])); continue; }
            var sp = d.createElement('span');
            if (mode === 'ink') {
              sp.className = 'ink-c';
              sp.textContent = m[0];
            } else {
              sp.className = 'sx';
              var inner = d.createElement('span');
              inner.className = 'sx-i';
              inner.textContent = m[0];
              sp.appendChild(inner);
            }
            sp.style.setProperty('--ci', n++);
            frag.appendChild(sp);
          }
          node.replaceChild(frag, c);
        } else if (c.nodeType === 1 && c.tagName !== 'BR') {
          walk(c);
        }
      }
    })(vis);

    var sr = d.createElement('span');
    sr.className = 'sr-only';
    sr.textContent = plain;
    el.appendChild(sr);
    el.appendChild(vis);
    el.style.setProperty('--cn', n);
    el.classList.add('is-split');
    return el;
  };

  /* 预处理：拆字 + 给错峰容器的子元素编号 */
  M.prep = function (scope) {
    M.$$('[data-rv=chars],[data-split=chars]', scope).forEach(function (el) { M.split(el, 'chars'); });
    M.$$('[data-rv=ink],[data-split=ink]', scope).forEach(function (el) { M.split(el, 'ink'); });
    M.$$('[data-rv-stagger]', scope).forEach(function (box) {
      slice.call(box.children).forEach(function (ch, i) { ch.style.setProperty('--i', i); });
    });
  };

  /* ------------------------------------------------------------------
     滚动触发：只观察"最外层"的揭示元素，内层跟随祖先一起触发
     ------------------------------------------------------------------ */
  M.observe = function (scope) {
    var els = M.$$('[data-rv],[data-rv-stagger]', scope).filter(function (el) {
      var p = el.parentElement;
      return !(p && p.closest('[data-rv],[data-rv-stagger]'));
    });
    if (M.reduce || !('IntersectionObserver' in w)) {
      els.forEach(function (el) { el.classList.add('is-in'); });
      return;
    }
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (!en.isIntersecting) return;
        en.target.classList.add('is-in');
        io.unobserve(en.target);
        if (en.target.__onIn) en.target.__onIn();
      });
    }, { threshold: 0.14, rootMargin: '0px 0px -6% 0px' });
    els.forEach(function (el) { io.observe(el); });
  };

  /* ------------------------------------------------------------------
     数字滚轮：每一位是一条 [空, 0-9, 0-9] 的竖带，滚到目标位置
     spin:true  先滚过一整圈再落位（适合"计数"）
     spin:false 只走最短距离（适合页码）
     ------------------------------------------------------------------ */
  var LH = 1.2; // 每格高度（em）

  function Odometer(el, opt) {
    opt = opt || {};
    this.el = el;
    this.spin = opt.spin !== false;
    this.cols = [];
    this.suffix = opt.suffix || '';
    el.classList.add('odo');
    el.textContent = '';
    this.sr = d.createElement('span');
    this.sr.className = 'sr-only';
    this.box = d.createElement('span');
    this.box.className = 'odo-box';
    this.box.setAttribute('aria-hidden', 'true');
    el.appendChild(this.sr);
    el.appendChild(this.box);
    if (this.suffix) {
      this.sfx = d.createElement('span');
      this.sfx.className = 'odo-sfx';
      this.sfx.setAttribute('aria-hidden', 'true');
      this.sfx.textContent = this.suffix;
      el.appendChild(this.sfx);
    }
    this.build(opt.digits || 1);
    if (opt.initial != null) this.set(opt.initial, { instant: true, pad: opt.pad });
  }
  Odometer.prototype.build = function (n) {
    while (this.cols.length < n) {
      var c = d.createElement('span');
      c.className = 'odo-c';
      var ph = d.createElement('span');
      ph.className = 'odo-ph';
      ph.textContent = '0';
      var s = d.createElement('span');
      s.className = 'odo-s';
      var html = '<i></i>';
      for (var r = 0; r < 2; r++) for (var k = 0; k < 10; k++) html += '<i>' + k + '</i>';
      s.innerHTML = html;
      c.appendChild(ph);
      c.appendChild(s);
      this.box.insertBefore(c, this.box.firstChild);
      this.cols.unshift({ c: c, s: s });
    }
  };
  Odometer.prototype.set = function (v, o) {
    o = o || {};
    var str = String(v);
    if (o.pad) while (str.length < o.pad) str = '0' + str;
    this.build(str.length);
    var n = this.cols.length, off = n - str.length;
    var instant = o.instant || M.reduce;
    var dur = o.dur || 1.25, delay = o.delay || 0;
    for (var i = 0; i < n; i++) {
      var ch = str.charAt(i - off), s = this.cols[i].s;
      var idx = (i < off || ch === '') ? 0 : (this.spin ? 11 + (+ch) : 1 + (+ch));
      s.style.transition = instant ? 'none'
        : 'transform ' + (dur + i * 0.1).toFixed(2) + 's cubic-bezier(.2,.85,.12,1) ' + (delay + i * 0.06).toFixed(2) + 's';
      s.style.transform = 'translate3d(0,' + (-idx * LH) + 'em,0)';
    }
    if (this.sfx) {
      this.sfx.style.transitionDelay = instant ? '0s' : (delay + dur * 0.6).toFixed(2) + 's';
      this.sfx.classList.add('on');
    }
    this.sr.textContent = str + this.suffix;
    this.value = v;
  };
  Odometer.prototype.reset = function () {
    this.cols.forEach(function (col) {
      col.s.style.transition = 'none';
      col.s.style.transform = 'translate3d(0,0,0)';
    });
    if (this.sfx) { this.sfx.style.transitionDelay = '0s'; this.sfx.classList.remove('on'); }
  };
  M.Odometer = Odometer;

  /* ------------------------------------------------------------------
     磁吸：指针靠近时元素被轻轻"吸"过去，离开时弹回（rAF 插值）
     用 translate 属性，与 :active 的 transform:scale 互不干扰
     ------------------------------------------------------------------ */
  M.magnetic = function (sel, strength) {
    if (!M.fine || M.reduce) return;
    M.$$(sel).forEach(function (el) {
      if (el.__mag) return;
      el.__mag = true;
      var k = strength || 0.3, x = 0, y = 0, tx = 0, ty = 0, raf = 0;
      function loop() {
        x += (tx - x) * 0.18; y += (ty - y) * 0.18;
        if (Math.abs(tx - x) < 0.04 && Math.abs(ty - y) < 0.04) {
          x = tx; y = ty; raf = 0;
          el.style.translate = (x || y) ? x.toFixed(2) + 'px ' + y.toFixed(2) + 'px' : '';
          return;
        }
        el.style.translate = x.toFixed(2) + 'px ' + y.toFixed(2) + 'px';
        raf = requestAnimationFrame(loop);
      }
      function kick() { if (!raf) raf = requestAnimationFrame(loop); }
      el.addEventListener('pointermove', function (e) {
        if (e.pointerType !== 'mouse') return;
        var r = el.getBoundingClientRect();
        tx = (e.clientX - (r.left - x + r.width / 2)) * k;
        ty = (e.clientY - (r.top - y + r.height / 2)) * k;
        kick();
      });
      el.addEventListener('pointerleave', function () { tx = ty = 0; kick(); });
    });
  };

  /* ------------------------------------------------------------------
     指针追踪 + 倾斜：写入 --mx/--my 给聚光用；可选 3D 微倾
     ------------------------------------------------------------------ */
  M.track = function (sel, opt) {
    opt = opt || {};
    var tilt = opt.tilt && M.fine && !M.reduce;
    var max = opt.max || 5;
    var cls = opt.glare ? 'has-glare' : 'has-spot';
    M.$$(sel).forEach(function (el) {
      if (el.__trk) return;
      el.__trk = true;
      el.classList.add(cls);
      if (!M.fine) return;
      var rx = 0, ry = 0, trx = 0, tryy = 0, raf = 0;
      function loop() {
        rx += (trx - rx) * 0.12; ry += (tryy - ry) * 0.12;
        if (Math.abs(trx - rx) < 0.01 && Math.abs(tryy - ry) < 0.01) {
          rx = trx; ry = tryy; raf = 0;
          el.style.transform = (rx || ry) ? 'perspective(1100px) rotateX(' + rx.toFixed(3) + 'deg) rotateY(' + ry.toFixed(3) + 'deg)' : '';
          return;
        }
        el.style.transform = 'perspective(1100px) rotateX(' + rx.toFixed(3) + 'deg) rotateY(' + ry.toFixed(3) + 'deg)';
        raf = requestAnimationFrame(loop);
      }
      el.addEventListener('pointermove', function (e) {
        if (e.pointerType !== 'mouse') return;
        var r = el.getBoundingClientRect();
        var px = (e.clientX - r.left) / r.width, py = (e.clientY - r.top) / r.height;
        el.style.setProperty('--mx', (px * 100).toFixed(1) + '%');
        el.style.setProperty('--my', (py * 100).toFixed(1) + '%');
        if (tilt) {
          trx = (0.5 - py) * max; tryy = (px - 0.5) * max;
          if (!raf) raf = requestAnimationFrame(loop);
        }
      });
      el.addEventListener('pointerleave', function () {
        if (!tilt) return;
        trx = tryy = 0;
        if (!raf) raf = requestAnimationFrame(loop);
      });
    });
  };

  /* ------------------------------------------------------------------
     按压涟漪
     ------------------------------------------------------------------ */
  M.ripple = function (sel) {
    if (M.reduce) return;
    M.$$(sel).forEach(function (el) {
      if (el.__rip) return;
      el.__rip = true;
      el.classList.add('has-ripple');
      el.addEventListener('pointerdown', function (e) {
        if (el.disabled) return;
        var r = el.getBoundingClientRect();
        var size = Math.hypot(r.width, r.height) * 2;
        var dot = d.createElement('span');
        dot.className = 'm-ripple';
        dot.style.setProperty('--rs', size + 'px');
        dot.style.setProperty('--rx', (e.clientX - r.left) + 'px');
        dot.style.setProperty('--ry', (e.clientY - r.top) + 'px');
        el.appendChild(dot);
        setTimeout(function () { dot.remove(); }, 800);
      });
    });
  };

  /* ------------------------------------------------------------------
     子页面公共框架：顶栏滚动进度、底栏墨线指示、下拉菜单错峰
     ------------------------------------------------------------------ */
  M.chrome = function () {
    var nav = d.querySelector('body > nav');
    if (nav) {
      var bar = d.createElement('i');
      bar.className = 'nav-prog';
      bar.setAttribute('aria-hidden', 'true');
      nav.appendChild(bar);
      var ticking = false;
      var upd = function () {
        ticking = false;
        var h = root.scrollHeight - w.innerHeight;
        var p = h > 0 ? M.clamp(w.scrollY / h, 0, 1) : 0;
        bar.style.transform = 'scaleX(' + p.toFixed(4) + ')';
        nav.classList.toggle('is-scrolled', w.scrollY > 8);
      };
      w.addEventListener('scroll', function () {
        if (!ticking) { ticking = true; requestAnimationFrame(upd); }
      }, { passive: true });
      w.addEventListener('resize', upd, { passive: true });
      upd();
    }

    var menu = d.querySelector('.bb-menu');
    if (menu) {
      var ink = d.createElement('li');
      ink.className = 'bb-ink';
      ink.setAttribute('aria-hidden', 'true');
      menu.appendChild(ink);
      var items = M.$$('.bb-item', menu);
      var cur = menu.querySelector('.bb-item.current');
      var first = true;
      var moveTo = function (it) {
        if (!it) { ink.style.opacity = '0'; return; }
        var a = it.firstElementChild;
        var pad = parseFloat(getComputedStyle(a).paddingLeft) || 0;
        if (first) { ink.style.transition = 'none'; }
        ink.style.opacity = '1';
        ink.style.width = Math.max(0, a.offsetWidth - pad * 2) + 'px';
        ink.style.transform = 'translateX(' + (it.offsetLeft + pad) + 'px)';
        if (first) { void ink.offsetWidth; ink.style.transition = ''; first = false; }
      };
      items.forEach(function (it) {
        it.addEventListener('mouseenter', function () { moveTo(it); });
        it.addEventListener('focusin', function () { moveTo(it); });
      });
      menu.addEventListener('mouseleave', function () { moveTo(cur); });
      w.addEventListener('resize', function () { moveTo(cur); }, { passive: true });
      if (d.fonts && d.fonts.ready) d.fonts.ready.then(function () { first = true; moveTo(cur); });
      moveTo(cur);
    }
    M.$$('.bb-drop').forEach(function (drop) {
      slice.call(drop.children).forEach(function (c, i) { c.style.setProperty('--i', i); });
    });
  };

  /* 子页面一键初始化 */
  M.page = function (opt) {
    opt = opt || {};
    M.prep();
    M.chrome();
    M.observe();
    if (opt.magnetic) M.magnetic(opt.magnetic, opt.magStrength);
    if (opt.tilt) M.track(opt.tilt, { tilt: true, max: opt.tiltMax || 4 });
    if (opt.spot) M.track(opt.spot);
    if (opt.ripple) M.ripple(opt.ripple);
  };
})(window, document);
