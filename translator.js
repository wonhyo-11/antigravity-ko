
// ==== Antigravity 한글 패치 (antigravity-ko) ====
;(() => {
  try {
    if (typeof window === 'undefined' || typeof document === 'undefined') return;
    const host = location.hostname;
    if (host !== '127.0.0.1' && host !== 'localhost') return;

    const DICT = /*__KO_DICT__*/{};

    const norm = (s) => s.replace(/[‘’]/g, "'").replace(/…/g, '...').replace(/\s+/g, ' ').trim();
    const MAP = new Map();
    for (const k of Object.keys(DICT)) MAP.set(norm(k), DICT[k]);

    const SKIP_TAGS = new Set(['SCRIPT', 'STYLE', 'TEXTAREA', 'INPUT', 'CODE', 'PRE', 'KBD', 'SAMP', 'NOSCRIPT', 'SVG']);
    // 대화 내용(마크다운), 코드 편집기, 터미널, 입력 영역은 번역하지 않음
    const SKIP_SELECTOR = '[data-markdown-block-index],.xterm,.monaco-editor,[contenteditable="true"],[contenteditable=""],[data-ko-skip]';
    const ATTRS = ['placeholder', 'title', 'aria-label'];

    const skipCache = new WeakMap();
    function skipped(el) {
      if (!el) return true;
      if (skipCache.has(el)) return skipCache.get(el);
      let r = false;
      if (SKIP_TAGS.has(el.tagName)) r = true;
      else if (el.closest && el.closest(SKIP_SELECTOR)) r = true;
      skipCache.set(el, r);
      return r;
    }

    const PATTERNS = (/*__KO_PATTERNS__*/[]).map(([re, rep]) => [new RegExp(re), rep]);
    const dur = (s) => s
      .replace(/(\d+)\s*days?/g, '$1일').replace(/(\d+)\s*hours?/g, '$1시간')
      .replace(/(\d+)\s*minutes?/g, '$1분').replace(/(\d+)\s*seconds?/g, '$1초')
      .replace(/,\s*/g, ' ');

    function lookup(text) {
      if (!text || text.length > 400) return null;
      const t = norm(text);
      if (!t) return null;
      const v = MAP.get(t);
      if (v !== undefined) return v;
      for (const [re, rep] of PATTERNS) {
        const m = t.match(re);
        if (m) {
          return rep.replace(/\{dur:\$(\d)\}/g, (_, i) => dur(m[+i] || ''))
                    .replace(/\$(\d)/g, (_, i) => m[+i] || '');
        }
      }
      return null;
    }

    function doText(node) {
      const p = node.parentElement;
      if (!p || skipped(p)) return;
      const raw = node.nodeValue;
      const v = lookup(raw);
      if (v === null) return;
      const lead = raw.match(/^\s*/)[0];
      const trail = raw.match(/\s*$/)[0];
      const next = lead + v + trail;
      if (raw !== next) node.nodeValue = next;
    }

    function doAttrs(el) {
      if (skipped(el) && el.tagName !== 'INPUT' && el.tagName !== 'TEXTAREA') return;
      for (const a of ATTRS) {
        const raw = el.getAttribute(a);
        if (!raw) continue;
        const v = lookup(raw);
        if (v !== null && v !== raw) el.setAttribute(a, v);
      }
    }

    function walk(root) {
      if (root.nodeType === 3) { doText(root); return; }
      if (root.nodeType !== 1 && root.nodeType !== 11) return;
      if (root.nodeType === 1) {
        doAttrs(root);
        if (skipped(root)) return;
      }
      const tw = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT | NodeFilter.SHOW_TEXT, {
        acceptNode(n) {
          if (n.nodeType === 1) return skipped(n) && n.tagName !== 'INPUT' && n.tagName !== 'TEXTAREA' ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT;
          return NodeFilter.FILTER_ACCEPT;
        },
      });
      let n;
      while ((n = tw.nextNode())) {
        if (n.nodeType === 3) doText(n);
        else doAttrs(n);
      }
    }

    let pending = new Set();
    let scheduled = false;
    function flush() {
      scheduled = false;
      const batch = pending;
      pending = new Set();
      for (const n of batch) {
        if (n.isConnected) walk(n);
      }
    }
    function queue(n) {
      pending.add(n);
      if (!scheduled) { scheduled = true; requestAnimationFrame(flush); }
    }

    function start() {
      walk(document.body || document.documentElement);
      new MutationObserver((muts) => {
        for (const m of muts) {
          if (m.type === 'childList') m.addedNodes.forEach(queue);
          else if (m.type === 'characterData') queue(m.target);
          else if (m.type === 'attributes') queue(m.target);
        }
      }).observe(document.documentElement, {
        childList: true, subtree: true, characterData: true,
        attributes: true, attributeFilter: ATTRS,
      });
    }

    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start, { once: true });
    else start();
  } catch (e) {
    try { console.warn('[antigravity-ko] disabled:', e); } catch (_) {}
  }
})();
// ==== /Antigravity 한글 패치 ====
