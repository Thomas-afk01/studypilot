/* StudyPilot frontend — vanilla JS, hash router, no build step, no external resources. */
(function () {
  "use strict";

  /* ------------------------------------------------------------------ *
   * Static trusted SVG icons (inline, no external assets)
   * ------------------------------------------------------------------ */

  var ICONS = {
    check: '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12.5l4.2 4.2L19 7"/></svg>',
    x: '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round"><path d="M6 6l12 12M18 6L6 18"/></svg>',
    alert: '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M12 4l9 15.5H3L12 4z"/><path d="M12 10v4.2"/><circle cx="12" cy="17.1" r=".7" fill="currentColor" stroke="none"/></svg>',
    info: '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="8.5"/><path d="M12 11v5"/><circle cx="12" cy="7.8" r=".7" fill="currentColor" stroke="none"/></svg>',
    send: '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4.5 12L20 5l-5 15-3.2-6.3L4.5 12z"/></svg>',
    plus: '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round"><path d="M12 5v14M5 12h14"/></svg>',
    clock: '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="8.5"/><path d="M12 7.5V12l3 2"/></svg>',
    refresh: '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M20 11a8 8 0 1 0-2.3 6"/><path d="M20 5v6h-6"/></svg>',
    upload: '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M12 16V5"/><path d="M7.5 9.5L12 5l4.5 4.5"/><path d="M4.5 16.5v2A1.5 1.5 0 0 0 6 20h12a1.5 1.5 0 0 0 1.5-1.5v-2"/></svg>',
    trash: '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M4.5 7h15M9.5 7V4.8h5V7M6.5 7l.9 12.2A1.5 1.5 0 0 0 8.9 20.5h6.2a1.5 1.5 0 0 0 1.5-1.3L17.5 7"/></svg>',
    flame: '<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3.5c1 3.5 5.5 5 5.5 10a5.5 5.5 0 0 1-11 0c0-2.2 1.1-4 2.6-5.3.2 1.7.9 2.6 1.7 3 .1-2.8.5-5.6 1.2-7.7z"/></svg>',
    sparkles: '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M11 4l1.6 4.4L17 10l-4.4 1.6L11 16l-1.6-4.4L5 10l4.4-1.6L11 4z"/><path d="M18 14.5l.8 2.2 2.2.8-2.2.8-.8 2.2-.8-2.2-2.2-.8 2.2-.8.8-2.2z"/></svg>',
    chat: '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M5 5.5h14A1.5 1.5 0 0 1 20.5 7v8.5A1.5 1.5 0 0 1 19 17H10l-4.5 3.2V17H5a1.5 1.5 0 0 1-1.5-1.5V7A1.5 1.5 0 0 1 5 5.5z"/></svg>',
    shield: '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3.5l7 2.8v5.2c0 4.2-2.8 7.4-7 9.2-4.2-1.8-7-5-7-9.2V6.3l7-2.8z"/><path d="M8.8 12.2l2.2 2.2 4.2-4.4"/></svg>',
    arrowRight: '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4.5 12h15M13.5 6l6 6-6 6"/></svg>',
    file: '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M6.5 3.5h7l4 4v13h-11v-17z"/><path d="M13.5 3.5v4h4"/></svg>',
    compass: '<svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round"><path d="M4.5 19.5L10 6l9.5-1.5L15 18l-10.5 1.5z"/><circle cx="12.2" cy="12" r="1.4" fill="currentColor" stroke="none"/></svg>',
    zap: '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M13 3L5.5 13.5H12L11 21l7.5-10.5H12L13 3z"/></svg>',
    sun: '<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="4"/><path d="M12 2.5v2.2M12 19.3v2.2M2.5 12h2.2M19.3 12h2.2M5.3 5.3l1.6 1.6M17.1 17.1l1.6 1.6M18.7 5.3l-1.6 1.6M6.9 17.1l-1.6 1.6"/></svg>',
    moon: '<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M20 14.5A8.5 8.5 0 0 1 9.5 4a8.5 8.5 0 1 0 10.5 10.5z"/></svg>',
    link: '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1"/><path d="M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1"/></svg>'
  };

  /* ------------------------------------------------------------------ *
   * Small helpers
   * ------------------------------------------------------------------ */

  function $(sel, root) { return (root || document).querySelector(sel); }

  function iconEl(name) {
    var span = document.createElement("span");
    span.className = "ico";
    span.setAttribute("aria-hidden", "true");
    span.innerHTML = ICONS[name] || "";
    return span;
  }

  /* DOM builder. Text children always become text nodes. The `html` attribute is
     reserved for trusted static strings (ICONS) and the output of renderMarkdown. */
  function h(tag, attrs) {
    var node = document.createElement(tag);
    if (attrs) {
      Object.keys(attrs).forEach(function (k) {
        var v = attrs[k];
        if (v === null || v === undefined || v === false) return;
        if (k === "class") node.className = v;
        else if (k === "dataset") Object.assign(node.dataset, v);
        else if (k === "style" && typeof v === "object") Object.assign(node.style, v);
        else if (k === "html") node.innerHTML = v;
        else if (k === "value") node.value = v;
        else if (k.indexOf("on") === 0 && typeof v === "function") node.addEventListener(k.slice(2).toLowerCase(), v);
        else if (v === true) node.setAttribute(k, "");
        else node.setAttribute(k, String(v));
      });
    }
    for (var i = 2; i < arguments.length; i++) appendChild(node, arguments[i]);
    return node;
  }

  function appendChild(node, child) {
    if (child === null || child === undefined || child === false) return;
    if (Array.isArray(child)) { child.forEach(function (c) { appendChild(node, c); }); return; }
    if (child instanceof Node) { node.appendChild(child); return; }
    node.appendChild(document.createTextNode(String(child)));
  }

  function lsGet(key) { try { return localStorage.getItem(key); } catch (e) { return null; } }
  function lsSet(key, value) { try { localStorage.setItem(key, value); } catch (e) { /* ignore */ } }

  function escapeHtml(value) {
    return String(value).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }

  /* ------------------------------------------------------------------ *
   * Safe markdown renderer (escapes first, then whitelisted HTML only)
   * ------------------------------------------------------------------ */

  function inlineMd(text) {
    var codes = [];
    var t = String(text).replace(/`([^`]+)`/g, function (m, code) {
      codes.push(code);
      return "\u0002C" + (codes.length - 1) + "\u0002";
    });
    t = t.replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>");
    t = t.replace(/__([^_]+)__/g, "<strong>$1</strong>");
    t = t.replace(/(^|[\s(&gt;])\*([^*\s][^*]*?)\*(?=$|[\s).,;:!?&lt;])/g, "$1<em>$2</em>");
    t = t.replace(/(^|[\s(&gt;])_([^_\s][^_]*?)_(?=$|[\s).,;:!?&lt;])/g, "$1<em>$2</em>");
    t = t.replace(/\u0002C(\d+)\u0002/g, function (m, idx) {
      return "<code>" + codes[Number(idx)] + "</code>";
    });
    return t;
  }

  function splitTableRow(line) {
    var s = line.trim();
    if (s.charAt(0) === "|") s = s.slice(1);
    if (s.charAt(s.length - 1) === "|") s = s.slice(0, -1);
    return s.split("|").map(function (c) { return c.trim(); });
  }

  function renderMarkdown(source) {
    if (source === null || source === undefined) return "";
    var text = String(source).replace(/\r\n?/g, "\n");
    var fences = [];
    var withTokens = text.replace(/```([^\n`]*)\n([\s\S]*?)```/g, function (m, lang, code) {
      fences.push({ lang: String(lang || "").trim(), code: code.replace(/\n$/, "") });
      return "\n\u0001FENCE" + (fences.length - 1) + "\u0001\n";
    });
    var lines = escapeHtml(withTokens).split("\n");
    var out = [];
    var para = [];
    var list = null;
    var quote = [];

    function flushPara() {
      if (para.length) { out.push("<p>" + para.map(inlineMd).join(" ") + "</p>"); para = []; }
    }
    function flushList() {
      if (list) {
        out.push("<" + list.type + ">" + list.items.map(function (it) {
          return "<li>" + inlineMd(it) + "</li>";
        }).join("") + "</" + list.type + ">");
        list = null;
      }
    }
    function flushQuote() {
      if (quote.length) { out.push("<blockquote><p>" + quote.map(inlineMd).join(" ") + "</p></blockquote>"); quote = []; }
    }
    function flush() { flushPara(); flushList(); flushQuote(); }

    var i = 0;
    while (i < lines.length) {
      var raw = lines[i];
      var line = raw.trim();
      if (!line) { flush(); i++; continue; }

      var fenceMatch = line.match(/^\u0001FENCE(\d+)\u0001$/);
      if (fenceMatch) {
        flush();
        var f = fences[Number(fenceMatch[1])];
        if (f) {
          var lang = f.lang.replace(/[^a-zA-Z0-9+#_-]/g, "");
          out.push("<pre><code" + (lang ? ' class="lang-' + lang + '"' : "") + ">" + escapeHtml(f.code) + "</code></pre>");
        }
        i++; continue;
      }
      if (line === "&lt;details&gt;") { flush(); out.push("<details>"); i++; continue; }
      if (line === "&lt;/details&gt;") { flush(); out.push("</details>"); i++; continue; }
      var sumMatch = line.match(/^&lt;summary&gt;([\s\S]*?)&lt;\/summary&gt;$/);
      if (sumMatch) { flush(); out.push("<summary>" + inlineMd(sumMatch[1]) + "</summary>"); i++; continue; }

      var hMatch = line.match(/^(#{1,4})\s+(.+?)\s*#*$/);
      if (hMatch) {
        flush();
        var lvl = hMatch[1].length;
        var tag = lvl === 1 ? "h2" : "h" + lvl;
        out.push("<" + tag + ">" + inlineMd(hMatch[2]) + "</" + tag + ">");
        i++; continue;
      }
      if (/^(?:-{3,}|\*{3,}|_{3,})$/.test(line)) { flush(); out.push("<hr>"); i++; continue; }

      if (line.indexOf("|") !== -1 && i + 1 < lines.length &&
          /^\s*\|?\s*:?-{2,}:?\s*(?:\|\s*:?-{2,}:?\s*)+\|?\s*$/.test(lines[i + 1])) {
        flush();
        var header = splitTableRow(lines[i]);
        i += 2;
        var rows = [];
        while (i < lines.length && lines[i].trim() && lines[i].indexOf("|") !== -1) {
          rows.push(splitTableRow(lines[i]));
          i++;
        }
        var table = '<div class="table-wrap"><table><thead><tr>' + header.map(function (c) {
          return "<th>" + inlineMd(c) + "</th>";
        }).join("") + "</tr></thead><tbody>";
        rows.forEach(function (r) {
          table += "<tr>" + header.map(function (_, idx) {
            return "<td>" + inlineMd(r[idx] || "") + "</td>";
          }).join("") + "</tr>";
        });
        table += "</tbody></table></div>";
        out.push(table);
        continue;
      }

      if (/^&gt;\s?/.test(line)) {
        flushPara(); flushList();
        quote.push(line.replace(/^&gt;\s?/, ""));
        i++; continue;
      }

      var listMatch = raw.match(/^(\s*)([-*+]|\d+[.)])\s+(.*)$/);
      if (listMatch) {
        flushPara(); flushQuote();
        var type = /^\d/.test(listMatch[2]) ? "ol" : "ul";
        if (!list || list.type !== type) { flushList(); list = { type: type, items: [] }; }
        var itemText = listMatch[3].replace(/^\[( |x|X)\]\s+/, function (m, c) {
          return c === " " ? "\u2610 " : "\u2611 ";
        });
        list.items.push(itemText);
        i++; continue;
      }
      if (list && /^\s{2,}\S/.test(raw)) {
        list.items[list.items.length - 1] += " " + line;
        i++; continue;
      }

      flushList(); flushQuote();
      para.push(line);
      i++;
    }
    flush();
    return out.join("\n");
  }

  /* ------------------------------------------------------------------ *
   * Formatting helpers (Italian)
   * ------------------------------------------------------------------ */

  var MONTHS_SHORT = ["gen", "feb", "mar", "apr", "mag", "giu", "lug", "ago", "set", "ott", "nov", "dic"];
  var WEEKDAYS = ["D", "L", "M", "M", "G", "V", "S"];
  var STATUS_GLYPH = { todo: "\u25cb", in_progress: "\u25d0", done: "\u25cf" };
  var STATUS_LABELS = { todo: "Da fare", in_progress: "In corso", done: "Completata" };
  var SOURCE_LABELS = {
    plan_md: "Piano Markdown",
    goal_ai: "Obiettivo (AI)",
    goal_template: "Obiettivo (template offline)"
  };
  var SOURCE_PILL = { plan_md: "pill-accent", goal_ai: "pill-ok", goal_template: "pill-muted" };

  function parseDateValue(value) {
    if (!value) return null;
    var s = String(value);
    if (/^\d{4}-\d{2}-\d{2}$/.test(s)) s += "T12:00:00";
    var d = new Date(s);
    return isNaN(d.getTime()) ? null : d;
  }

  function fmtDate(value, opts) {
    var d = parseDateValue(value);
    if (!d) return "—";
    var showYear = !(opts && opts.year === false);
    return String(d.getDate()) + " " + MONTHS_SHORT[d.getMonth()] + (showYear ? " " + d.getFullYear() : "");
  }

  function relTime(value) {
    var d = parseDateValue(value);
    if (!d) return "";
    var diff = Math.max(0, Date.now() - d.getTime());
    var mins = Math.floor(diff / 60000);
    if (mins < 1) return "adesso";
    if (mins < 60) return mins + " min fa";
    var hours = Math.floor(mins / 60);
    if (hours < 24) return hours + " h fa";
    var days = Math.floor(hours / 24);
    if (days === 1) return "ieri";
    if (days < 7) return days + " g fa";
    return fmtDate(value, { year: d.getFullYear() !== new Date().getFullYear() });
  }

  function fmtMinutes(mins) {
    var m = Math.max(0, Math.round(Number(mins) || 0));
    if (m < 60) return m + " min";
    var hh = Math.floor(m / 60);
    var mm = m % 60;
    return hh + " h" + (mm ? " " + mm + " min" : "");
  }

  function fmtInt(n) {
    try { return Number(n || 0).toLocaleString("it-IT"); } catch (e) { return String(n || 0); }
  }

  function nextDueLabel(iso) {
    if (!iso) return "Nessun ripasso programmato";
    var due = parseDateValue(iso);
    if (!due) return "—";
    var now = new Date();
    var d0 = new Date(now.getFullYear(), now.getMonth(), now.getDate());
    var d1 = new Date(due.getFullYear(), due.getMonth(), due.getDate());
    var diff = Math.round((d1 - d0) / 86400000);
    if (diff < 0) return "in scadenza";
    if (diff === 0) return "oggi";
    if (diff === 1) return "domani";
    return fmtDate(iso, { year: due.getFullYear() !== now.getFullYear() });
  }

  /* ------------------------------------------------------------------ *
   * API client
   * ------------------------------------------------------------------ */

  function ApiError(status, detail) {
    this.name = "ApiError";
    this.status = status;
    this.detail = detail || ("Errore " + status);
    this.message = this.detail;
  }
  ApiError.prototype = Object.create(Error.prototype);

  function api(method, path, body) {
    var init = { method: method, headers: {} };
    if (body instanceof FormData) {
      init.body = body;
    } else if (body !== undefined) {
      init.headers["Content-Type"] = "application/json";
      init.body = JSON.stringify(body);
    }
    return fetch(path, init).then(function (res) {
      return res.text().then(function (text) {
        var data = null;
        if (text) { try { data = JSON.parse(text); } catch (e) { data = null; } }
        if (!res.ok) {
          var detail = null;
          if (data && typeof data.detail === "string") detail = data.detail;
          else if (data && Array.isArray(data.detail) && data.detail[0] && data.detail[0].msg) detail = data.detail[0].msg;
          throw new ApiError(res.status, detail || ("Errore " + res.status));
        }
        return data;
      });
    }, function () {
      throw new ApiError(0, "Impossibile contattare il server. Controlla che StudyPilot sia avviato e riprova.");
    });
  }

  function humanError(err) {
    if (!err) return "Errore imprevisto.";
    if (err instanceof ApiError) {
      if (err.status === 0) return err.detail;
      var map = {
        "AI provider not configured": "Serve un provider AI: configuralo in Impostazioni.",
        "Path not found": "Percorso non trovato.",
        "Lesson not found": "Lezione non trovata.",
        "Source not found": "Fonte non trovata.",
        "Quiz not found": "Quiz non trovato."
      };
      return map[err.detail] || err.detail || "Errore del server.";
    }
    return err.message || "Errore imprevisto.";
  }

  function errorBanner(text) {
    return h("div", { class: "banner banner-error", role: "alert" }, iconEl("alert"), h("span", null, text));
  }

  function toast(message, kind) {
    var stack = document.getElementById("toasts");
    if (!stack) return;
    var isError = kind === "error";
    var node = h("div", { class: "toast " + (isError ? "toast-error" : "toast-ok"), role: "status" },
      iconEl(isError ? "alert" : "check"),
      h("span", null, message)
    );
    while (stack.children.length >= 4) stack.removeChild(stack.firstChild);
    stack.appendChild(node);
    setTimeout(function () {
      node.classList.add("toast-out");
      setTimeout(function () { if (node.parentNode) node.parentNode.removeChild(node); }, 230);
    }, 3500);
  }

  /* ------------------------------------------------------------------ *
   * State
   * ------------------------------------------------------------------ */

  var state = {
    health: null,
    settings: null,
    paths: [],
    currentPathId: null,
    currentPath: null,
    lastPath: (function () {
      var n = Number(lsGet("studypilot_last_path"));
      return Number.isInteger(n) && n > 0 ? n : null;
    })(),
    routeToken: 0,
    routeName: "",
    routePathId: null,
    currentChatInput: null
  };

  var activeModal = null;
  var lastRoute = { hash: null, pathId: null };
  var routeScroll = new Map();

  function stale(token) { return token !== state.routeToken; }

  function setPageTitle(sub) {
    document.title = sub ? sub + " · StudyPilot" : "StudyPilot";
  }

  function saveLastPath(id) {
    if (!id) return;
    state.lastPath = id;
    lsSet("studypilot_last_path", String(id));
  }

  /* ------------------------------------------------------------------ *
   * Shell: theme, sidebar, AI pill, path selector, routing
   * ------------------------------------------------------------------ */

  function applyTheme(theme) {
    document.documentElement.setAttribute("data-theme", theme);
    document.documentElement.style.colorScheme = theme;
    var btn = document.getElementById("theme-toggle");
    if (btn) {
      btn.textContent = "";
      btn.appendChild(iconEl(theme === "dark" ? "sun" : "moon"));
      btn.appendChild(h("span", null, theme === "dark" ? "Tema chiaro" : "Tema scuro"));
      btn.setAttribute("aria-label", theme === "dark" ? "Passa al tema chiaro" : "Passa al tema scuro");
      btn.title = theme === "dark" ? "Passa al tema chiaro" : "Passa al tema scuro";
    }
  }

  function initTheme() {
    var current = document.documentElement.getAttribute("data-theme");
    if (current !== "light" && current !== "dark") {
      current = window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
    }
    applyTheme(current);
    var btn = document.getElementById("theme-toggle");
    if (btn) {
      btn.addEventListener("click", function () {
        var next = document.documentElement.getAttribute("data-theme") === "dark" ? "light" : "dark";
        lsSet("studypilot_theme", next);
        applyTheme(next);
      });
    }
  }

  function updateAiPill() {
    var ai = state.health && state.health.ai;
    var configured = !!(ai && ai.configured);
    var tooltip = configured
      ? "Provider AI configurato (" + (ai.provider === "ollama" ? "Ollama" : "OpenAI-compatibile") + ", " + ai.model + ")."
      : "Nessun provider AI configurato: StudyPilot funziona in modalità offline.";
    var side = document.getElementById("ai-pill");
    if (side) {
      side.className = "pill " + (configured ? "pill-ok" : "pill-muted");
      side.textContent = "";
      side.appendChild(h("span", { class: "dot", "aria-hidden": "true" }));
      side.appendChild(h("span", { class: "pill-text" }, configured ? "AI attiva · " + (ai.model || "modello") : "Modalità offline"));
      side.title = tooltip;
    }
    var mobile = document.getElementById("ai-pill-mobile");
    if (mobile) {
      mobile.className = "pill " + (configured ? "pill-ok" : "pill-muted");
      mobile.textContent = "";
      mobile.appendChild(h("span", { class: "dot", "aria-hidden": "true" }));
      mobile.appendChild(h("span", { class: "pill-text" }, configured ? "AI" : "Offline"));
      mobile.title = tooltip;
    }
  }

  function refreshHealth() {
    return api("GET", "/api/health").then(function (data) {
      state.health = data;
      updateAiPill();
      return data;
    }, function () {
      state.health = null;
      updateAiPill();
      return null;
    });
  }

  function updateNav() {
    var pid = state.currentPathId;
    var links = [
      ["nav-path", "#/path/" + pid],
      ["nav-notebook", "#/notebook/" + pid],
      ["nav-dashboard", "#/dashboard/" + pid]
    ];
    links.forEach(function (pair) {
      var el = document.getElementById(pair[0]);
      if (!el) return;
      if (pid) { el.hidden = false; el.href = pair[1]; }
      else { el.hidden = true; el.href = "#/"; }
    });
    var activeName = state.routeName === "lesson" ? "path" : state.routeName;
    var navLinks = document.querySelectorAll(".nav-link");
    for (var i = 0; i < navLinks.length; i++) {
      var a = navLinks[i];
      var active = a.getAttribute("data-nav") === activeName;
      a.classList.toggle("active", active);
      if (active) a.setAttribute("aria-current", "page");
      else a.removeAttribute("aria-current");
    }
  }

  function updatePathSelector() {
    var group = document.getElementById("path-picker-group");
    var select = document.getElementById("path-select");
    if (!group || !select) return;
    var has = state.paths.length > 0;
    group.hidden = !has;
    if (!has) { select.textContent = ""; return; }
    var current = state.currentPathId;
    if (!current || !state.paths.some(function (p) { return p.id === current; })) {
      current = state.paths.some(function (p) { return p.id === state.lastPath; }) ? state.lastPath : state.paths[0].id;
    }
    select.textContent = "";
    state.paths.forEach(function (p) {
      select.appendChild(h("option", { value: String(p.id) }, p.title));
    });
    select.value = String(current);
  }

  function reconcileCurrentPath() {
    var exists = function (id) { return state.paths.some(function (p) { return p.id === id; }); };
    if (state.currentPathId && !exists(state.currentPathId)) state.currentPathId = null;
    if (!state.currentPathId && state.paths.length) {
      state.currentPathId = exists(state.lastPath) ? state.lastPath : state.paths[0].id;
    }
    updatePathSelector();
    updateNav();
  }

  function refreshPaths() {
    return api("GET", "/api/paths").then(function (data) {
      state.paths = (data && data.paths) || [];
      reconcileCurrentPath();
      return state.paths;
    }, function () {
      reconcileCurrentPath();
      return state.paths;
    });
  }

  function setPathContext(id) {
    state.currentPathId = id || null;
    state.routePathId = id || null;
    if (id) saveLastPath(id);
    updatePathSelector();
    updateNav();
  }

  function navigate(hash) {
    if (location.hash === hash) handleRoute();
    else location.hash = hash;
  }

  function openDrawer() {
    var sb = document.getElementById("sidebar");
    var bd = document.getElementById("sidebar-backdrop");
    var hm = document.getElementById("hamburger");
    if (sb) sb.classList.add("open");
    if (bd) bd.hidden = false;
    if (hm) hm.setAttribute("aria-expanded", "true");
  }

  function closeDrawer() {
    var sb = document.getElementById("sidebar");
    var bd = document.getElementById("sidebar-backdrop");
    var hm = document.getElementById("hamburger");
    var wasOpen = sb && sb.classList.contains("open");
    if (sb) sb.classList.remove("open");
    if (bd) bd.hidden = true;
    if (hm) hm.setAttribute("aria-expanded", "false");
    if (hm && wasOpen) hm.focus({ preventScroll: true });
  }

  function drawerOpen() {
    var sb = document.getElementById("sidebar");
    return !!(sb && sb.classList.contains("open"));
  }

  function openModal(builder) {
    closeModal();
    var prevFocus = document.activeElement;
    var root = document.getElementById("modal-root");
    if (!root) return null;
    var backdrop = h("div", { class: "modal-backdrop" });
    var panel = h("div", { class: "modal card", role: "dialog", "aria-modal": "true", tabindex: "-1" });
    backdrop.appendChild(panel);
    function onKey(ev) {
      if (ev.key === "Escape") {
        ev.preventDefault();
        ev.stopPropagation();
        closeModal();
        return;
      }
      if (ev.key === "Tab") {
        var nodes = panel.querySelectorAll('a[href], button:not([disabled]):not([hidden]), input:not([disabled]):not([type="hidden"]), textarea:not([disabled]), select:not([disabled]), [tabindex]:not([tabindex="-1"])');
        var focusables = [];
        for (var i = 0; i < nodes.length; i++) {
          if (nodes[i].offsetParent !== null) focusables.push(nodes[i]);
        }
        if (!focusables.length) { ev.preventDefault(); panel.focus(); return; }
        var first = focusables[0];
        var last = focusables[focusables.length - 1];
        if (ev.shiftKey && (document.activeElement === first || document.activeElement === panel)) {
          ev.preventDefault(); last.focus();
        } else if (!ev.shiftKey && document.activeElement === last) {
          ev.preventDefault(); first.focus();
        }
      }
    }
    backdrop.addEventListener("mousedown", function (ev) {
      if (ev.target === backdrop) closeModal();
    });
    root.appendChild(backdrop);
    document.addEventListener("keydown", onKey, true);
    document.body.classList.add("modal-open");
    activeModal = { backdrop: backdrop, panel: panel, onKey: onKey, prevFocus: prevFocus };
    builder(panel, closeModal);
    var auto = panel.querySelector("[data-autofocus]") || panel;
    if (auto && auto.focus) auto.focus();
    return panel;
  }

  function closeModal() {
    if (!activeModal) return;
    var modal = activeModal;
    activeModal = null;
    document.removeEventListener("keydown", modal.onKey, true);
    if (modal.backdrop.parentNode) modal.backdrop.parentNode.removeChild(modal.backdrop);
    document.body.classList.remove("modal-open");
    if (modal.prevFocus && typeof modal.prevFocus.focus === "function" && document.contains(modal.prevFocus)) {
      modal.prevFocus.focus({ preventScroll: true });
    }
  }

  function bindShell() {
    var hamburger = document.getElementById("hamburger");
    if (hamburger) hamburger.addEventListener("click", openDrawer);
    var closeBtn = document.getElementById("sidebar-close");
    if (closeBtn) closeBtn.addEventListener("click", closeDrawer);
    var backdrop = document.getElementById("sidebar-backdrop");
    if (backdrop) backdrop.addEventListener("click", closeDrawer);
    var select = document.getElementById("path-select");
    if (select) {
      select.addEventListener("change", function () {
        var id = Number(select.value);
        if (!id) return;
        setPathContext(id);
        navigate("#/path/" + id);
      });
    }
    document.addEventListener("keydown", function (ev) {
      if (ev.key === "Escape") {
        if (activeModal) return;
        if (drawerOpen()) closeDrawer();
        return;
      }
      if (ev.key === "/" && !ev.ctrlKey && !ev.metaKey && !ev.altKey && !activeModal) {
        var t = ev.target;
        var typing = t && (t.tagName === "INPUT" || t.tagName === "TEXTAREA" || t.tagName === "SELECT" || t.isContentEditable);
        if (!typing && state.routeName === "lesson" && state.currentChatInput && document.contains(state.currentChatInput)) {
          ev.preventDefault();
          state.currentChatInput.focus();
        }
      }
    });
  }

  /* ------------------------------------------------------------------ *
   * Router
   * ------------------------------------------------------------------ */

  function parseRoute() {
    var raw = (location.hash || "").replace(/^#/, "") || "/";
    var parts = raw.split("/").filter(Boolean);
    if (!parts.length) return { name: "home" };
    var head = parts[0];
    if (head === "settings" && parts.length === 1) return { name: "settings" };
    if ((head === "path" || head === "lesson" || head === "notebook" || head === "dashboard") &&
        parts.length === 2 && /^\d+$/.test(parts[1])) {
      return { name: head, id: Number(parts[1]) };
    }
    return { name: "unknown" };
  }

  async function handleRoute() {
    var hash = location.hash || "#/";
    if (lastRoute.hash && lastRoute.hash !== hash) {
      routeScroll.set(lastRoute.hash, { y: window.scrollY, pathId: state.routePathId });
    }
    var restore = routeScroll.get(hash) || null;
    var route = parseRoute();
    if (route.name === "unknown") {
      location.hash = "#/";
      return;
    }
    var token = ++state.routeToken;
    state.currentChatInput = null;
    state.routeName = route.name;
    state.routePathId = null;
    closeModal();
    closeDrawer();
    updateNav();
    var view = document.getElementById("view");
    view.textContent = "";
    window.scrollTo(0, 0);

    if (route.name === "home") await renderHome(view, token);
    else if (route.name === "path") await renderPath(view, route.id, token);
    else if (route.name === "lesson") await renderLesson(view, route.id, token);
    else if (route.name === "notebook") await renderNotebook(view, route.id, token);
    else if (route.name === "dashboard") await renderDashboard(view, route.id, token);
    else if (route.name === "settings") await renderSettings(view, token);

    if (stale(token)) return;
    if (restore && restore.pathId === state.routePathId) {
      window.scrollTo(0, restore.y);
    }
    lastRoute = { hash: hash, pathId: state.routePathId };
  }

  /* ------------------------------------------------------------------ *
   * Shared view fragments
   * ------------------------------------------------------------------ */

  function progressBar(pct, extraClass, label) {
    var p = Math.max(0, Math.min(100, Number(pct) || 0));
    return h("div", {
      class: "bar" + (extraClass ? " " + extraClass : ""),
      role: "progressbar",
      "aria-valuemin": "0",
      "aria-valuemax": "100",
      "aria-valuenow": String(p),
      "aria-label": label || "Progresso"
    }, h("span", { class: "bar-fill", style: { width: p + "%" } }));
  }

  function sourceBadge(sourceType) {
    return h("span", { class: "pill " + (SOURCE_PILL[sourceType] || "pill-muted") },
      SOURCE_LABELS[sourceType] || sourceType || "Percorso");
  }

  function skeletonTitle() {
    return [
      h("div", { class: "skel skel-title" }),
      h("div", { class: "skel skel-sub" })
    ];
  }

  function skeletonLines(count, note) {
    var wrap = h("div", { class: "card", style: { display: "flex", flexDirection: "column", gap: "12px" } });
    for (var i = 0; i < count; i++) {
      wrap.appendChild(h("div", { class: "skel skel-line" + (i === count - 1 ? " short" : "") }));
    }
    if (note) wrap.appendChild(h("p", { class: "skel-note" }, h("span", { class: "spinner", "aria-hidden": "true" }), note));
    return wrap;
  }

  function renderLoadError(view, err, notFoundTitle) {
    view.textContent = "";
    if (err && err.status === 404) {
      view.appendChild(h("div", { class: "card empty-state not-found" },
        h("div", { class: "empty-icon" }, iconEl("compass")),
        h("h1", null, notFoundTitle || "Non trovato"),
        h("p", null, "Questo elemento non esiste o è stato eliminato."),
        h("div", { class: "empty-actions" }, h("a", { class: "btn btn-primary", href: "#/" }, "Torna ai percorsi"))
      ));
      return;
    }
    view.appendChild(h("div", { class: "card empty-state not-found" },
      h("div", { class: "empty-icon" }, iconEl("alert")),
      h("h1", null, "Qualcosa non ha funzionato"),
      h("p", null, humanError(err)),
      h("div", { class: "empty-actions" },
        h("button", { class: "btn btn-primary", type: "button", onclick: function () { handleRoute(); } }, "Riprova"))
    ));
  }

  function nextCta(next, path) {
    var lesson = next && next.lesson;
    var reason = next && next.reason;
    if (reason === "all_done") {
      var first = null;
      if (path && path.modules && path.modules.length) {
        for (var i = 0; i < path.modules.length && !first; i++) {
          if (path.modules[i].lessons && path.modules[i].lessons.length) first = path.modules[i].lessons[0];
        }
      }
      if (first) {
        return {
          label: "Tutto completato — ripassa le lezioni",
          href: "#/lesson/" + first.id,
          tone: "soft",
          hint: "Hai completato tutte le lezioni del percorso."
        };
      }
      return { label: "Tutto completato", href: null, tone: "soft", hint: "Hai completato tutte le lezioni del percorso." };
    }
    if (!lesson) return null;
    if (reason === "review_due") {
      return {
        label: "Ripassa: " + lesson.title,
        href: "#/lesson/" + lesson.id,
        tone: "warn",
        hint: "Ripasso in scadenza"
      };
    }
    return {
      label: "Continua: " + lesson.title,
      href: "#/lesson/" + lesson.id,
      tone: "primary",
      hint: reason === "in_progress" ? "Lezione in corso" : "Prossima lezione"
    };
  }

  function ctaClass(tone) {
    if (tone === "warn") return "btn-warn";
    if (tone === "soft") return "btn-soft";
    return "btn-primary";
  }

  /* ------------------------------------------------------------------ *
   * Home — #/  (Percorsi)
   * ------------------------------------------------------------------ */

  async function renderHome(view, token) {
    setPageTitle("Percorsi");
    updateNav();
    var skel = h("div", { class: "skeleton", "aria-busy": "true", "aria-label": "Caricamento dei percorsi" });
    skeletonTitle().forEach(function (n) { skel.appendChild(n); });
    skel.appendChild(h("div", { class: "skel-grid" },
      h("div", { class: "skel skel-card" }), h("div", { class: "skel skel-card" })
    ));
    view.appendChild(skel);

    var paths;
    try {
      var data = await api("GET", "/api/paths");
      paths = (data && data.paths) || [];
    } catch (err) {
      if (stale(token)) return;
      renderLoadError(view, err);
      return;
    }
    if (stale(token)) return;
    state.paths = paths;
    reconcileCurrentPath();

    var details = await Promise.all(paths.map(function (p) {
      return api("GET", "/api/paths/" + p.id).catch(function () { return null; });
    }));
    if (stale(token)) return;

    view.textContent = "";
    var head = h("div", { class: "page-head" },
      h("div", null,
        h("h1", null, "I tuoi percorsi"),
        h("p", { class: "page-sub" }, "Scegli un percorso e riprendi da dove avevi lasciato.")
      ),
      h("button", { class: "btn btn-primary", type: "button", id: "new-path-btn", onclick: function () { openNewPathModal("markdown"); } },
        iconEl("plus"), "+ Nuovo percorso")
    );
    view.appendChild(head);

    if (!paths.length) {
      view.appendChild(h("div", { class: "card empty-state" },
        h("div", { class: "empty-icon" }, iconEl("compass")),
        h("h2", null, "Da dove vuoi iniziare?"),
        h("p", null, "Hai già un piano di studio in Markdown? Incollalo e StudyPilot lo trasforma in moduli e lezioni. Oppure scrivi un obiettivo: costruisco il piano con l'AI, o con un template pronto se lavori offline."),
        h("div", { class: "empty-actions" },
          h("button", { class: "btn btn-primary", type: "button", onclick: function () { openNewPathModal("markdown"); } }, "Crea da piano Markdown"),
          h("button", { class: "btn btn-ghost", type: "button", onclick: function () { openNewPathModal("goal"); } }, "Parti da un obiettivo")
        )
      ));
      return;
    }

    var grid = h("div", { class: "path-grid" });
    paths.forEach(function (p, idx) {
      var detail = details[idx];
      var description = (detail && detail.description) || p.goal || "Percorso di studio";
      var est = detail && detail.progress ? detail.progress.est_minutes : null;
      var card = h("article", { class: "card path-card" },
        h("div", { class: "path-card-top" },
          h("h3", { class: "path-card-title" }, p.title),
          sourceBadge(p.source_type)
        ),
        h("p", { class: "path-goal clamp-2" }, description),
        h("div", { class: "path-progress" },
          progressBar(p.pct, "", "Progresso di " + p.title),
          h("div", { class: "path-progress-meta" },
            h("span", null, p.done_count + " di " + p.lesson_count + " lezioni · " + p.pct + "%"),
            est !== null ? h("span", { class: "muted" }, fmtMinutes(est)) : null
          )
        ),
        h("div", { class: "path-card-foot" },
          h("span", { class: "muted small" }, "Creato il " + fmtDate(p.created_at)),
          h("div", { class: "row gap-8" },
            h("a", { class: "btn btn-primary btn-sm", href: "#/path/" + p.id }, "Apri"),
            h("button", { class: "btn btn-danger-ghost btn-sm", type: "button", onclick: function () { deletePath(p); } }, "Elimina")
          )
        )
      );
      grid.appendChild(card);
    });
    view.appendChild(grid);
  }

  async function deletePath(p) {
    if (!window.confirm('Eliminare il percorso "' + p.title + '"? Le lezioni, il notebook e i progressi collegati verranno rimossi.')) return;
    try {
      await api("DELETE", "/api/paths/" + p.id);
      if (state.currentPathId === p.id) {
        state.currentPathId = null;
        if (state.lastPath === p.id) { state.lastPath = null; try { localStorage.removeItem("studypilot_last_path"); } catch (e) { /* ignore */ } }
      }
      await refreshPaths();
      toast("Percorso eliminato");
      handleRoute();
    } catch (err) {
      toast("Impossibile eliminare il percorso: " + humanError(err), "error");
    }
  }

  function openNewPathModal(initialTab) {
    openModal(function (panel) {
      var activeTab = initialTab === "goal" ? "goal" : "markdown";
      var titleId = "new-path-title";
      panel.setAttribute("aria-labelledby", titleId);

      var mdTitle = h("input", { class: "input", type: "text", id: "np-title", placeholder: "Es. Operations & Payroll Automation", "data-autofocus": "" });
      var mdText = h("textarea", {
        class: "textarea mono",
        id: "np-md",
        rows: "12",
        placeholder: "# Il mio piano di studio\n\n## Modulo 1: Fondamenti\n### Lezione 1: Introduzione\nNote e obiettivo della lezione (20 min)\n### Lezione 2: Primi passi\n...\n\n## Modulo 2: Pratica\n### Esercizio guidato\n..."
      });
      var mdError = h("div", { class: "banner banner-error", role: "alert", hidden: true });
      var mdSubmit = h("button", { class: "btn btn-primary", type: "submit", value: "md" }, "Crea percorso");

      var goalText = h("textarea", { class: "textarea", id: "np-goal", rows: "3", placeholder: "Es. voglio imparare SQL per analisi operativa" });
      var aiReady = !!(state.health && state.health.ai && state.health.ai.configured);
      var aiCheck = h("input", { type: "checkbox", id: "np-ai" });
      aiCheck.checked = aiReady;
      aiCheck.disabled = !aiReady;
      var goalError = h("div", { class: "banner banner-error", role: "alert", hidden: true });
      var goalSubmit = h("button", { class: "btn btn-primary", type: "submit", value: "goal" }, "Crea percorso");

      var tabMdBtn = h("button", { class: "tab", type: "button", role: "tab", id: "tab-md", "aria-controls": "panel-md" }, "Da piano Markdown");
      var tabGoalBtn = h("button", { class: "tab", type: "button", role: "tab", id: "tab-goal", "aria-controls": "panel-goal" }, "Da obiettivo");

      var mdForm = h("form", { class: "tab-panel", id: "panel-md", role: "tabpanel", "aria-labelledby": "tab-md" },
        h("div", { class: "field" },
          h("label", { for: "np-title" }, "Titolo (facoltativo)"),
          mdTitle
        ),
        h("div", { class: "field" },
          h("label", { for: "np-md" }, "Piano di studio in Markdown"),
          mdText,
          h("span", { class: "field-hint" }, "I titoli ## diventano moduli, i ### diventano lezioni. Sotto ogni lezione puoi scrivere note, elenchi e minuti stimati (es. «25 min»).")
        ),
        mdError,
        h("div", { class: "modal-foot" },
          h("button", { class: "btn btn-ghost", type: "button", onclick: function () { closeModal(); } }, "Annulla"),
          mdSubmit
        )
      );

      var goalForm = h("form", { class: "tab-panel", id: "panel-goal", role: "tabpanel", "aria-labelledby": "tab-goal", hidden: true },
        h("div", { class: "field" },
          h("label", { for: "np-goal" }, "Obiettivo di studio"),
          goalText,
          h("span", { class: "field-hint" }, "Scrivi cosa vuoi imparare e a cosa ti serve: più è concreto, meglio è.")
        ),
        h("label", { class: "checkbox-field" + (aiReady ? "" : " disabled") },
          aiCheck,
          h("span", { class: "checkbox-text" },
            "Genera il piano con l'AI",
            h("small", null, aiReady
              ? "L'AI propone moduli e lezioni su misura. Senza AI creo un piano template deterministico."
              : "Nessun provider AI configurato: creo un piano template. Per usare l'AI configura OpenAI o Ollama in Impostazioni.")
          )
        ),
        goalError,
        h("div", { class: "modal-foot" },
          h("button", { class: "btn btn-ghost", type: "button", onclick: function () { closeModal(); } }, "Annulla"),
          goalSubmit
        )
      );

      function selectTab(tab) {
        activeTab = tab;
        var isMd = tab === "markdown";
        mdForm.hidden = !isMd;
        goalForm.hidden = isMd;
        tabMdBtn.classList.toggle("active", isMd);
        tabGoalBtn.classList.toggle("active", !isMd);
        tabMdBtn.setAttribute("aria-selected", isMd ? "true" : "false");
        tabGoalBtn.setAttribute("aria-selected", !isMd ? "true" : "false");
        if (!isMd) goalText.focus();
      }
      tabMdBtn.addEventListener("click", function () { selectTab("markdown"); });
      tabGoalBtn.addEventListener("click", function () { selectTab("goal"); });

      function setError(box, msg) {
        box.textContent = "";
        if (msg) {
          box.appendChild(iconEl("alert"));
          box.appendChild(h("span", null, msg));
          box.hidden = false;
        } else {
          box.hidden = true;
        }
      }

      function setLoading(btn, loading, idleLabel) {
        btn.disabled = loading;
        btn.textContent = "";
        if (loading) btn.appendChild(h("span", { class: "spinner", "aria-hidden": "true" }));
        btn.appendChild(h("span", null, loading ? "Creazione…" : idleLabel));
      }

      async function createPath(payload, errorBox, submitBtn) {
        setError(errorBox, null);
        setLoading(submitBtn, true, "Crea percorso");
        try {
          var created = await api("POST", "/api/paths", payload);
          closeModal();
          await refreshPaths();
          setPathContext(created.id);
          toast("Percorso creato");
          navigate("#/path/" + created.id);
        } catch (err) {
          setLoading(submitBtn, false, "Crea percorso");
          if (err instanceof ApiError && err.status === 0) setError(errorBox, err.detail);
          else setError(errorBox, humanError(err));
        }
      }

      mdForm.addEventListener("submit", function (ev) {
        ev.preventDefault();
        var plan = mdText.value.trim();
        if (!plan) { setError(mdError, "Incolla un piano in Markdown per creare il percorso."); mdText.focus(); return; }
        var payload = { plan_markdown: plan };
        if (mdTitle.value.trim()) payload.title = mdTitle.value.trim();
        createPath(payload, mdError, mdSubmit);
      });

      goalForm.addEventListener("submit", function (ev) {
        ev.preventDefault();
        var goal = goalText.value.trim();
        if (!goal) { setError(goalError, "Scrivi un obiettivo, anche breve (es. «imparare SQL per l'analisi operativa»)."); goalText.focus(); return; }
        createPath({ goal: goal, use_ai: !!(aiCheck.checked && aiReady) }, goalError, goalSubmit);
      });

      panel.appendChild(h("div", { class: "modal-head" },
        h("h2", { id: titleId }, "Nuovo percorso"),
        h("button", { class: "icon-btn", type: "button", "aria-label": "Chiudi", onclick: function () { closeModal(); } }, iconEl("x"))
      ));
      panel.appendChild(h("div", { class: "modal-body" },
        h("div", { class: "tabs", role: "tablist", "aria-label": "Tipo di percorso" }, tabMdBtn, tabGoalBtn),
        mdForm,
        goalForm
      ));
      selectTab(activeTab);
      if (activeTab === "markdown") mdText.focus();
    });
  }

  /* ------------------------------------------------------------------ *
   * Path overview — #/path/{id}
   * ------------------------------------------------------------------ */

  async function renderPath(view, id, token) {
    setPageTitle("Percorso");
    var skel = h("div", { class: "skeleton", "aria-busy": "true", "aria-label": "Caricamento del percorso" });
    skeletonTitle().forEach(function (n) { skel.appendChild(n); });
    skel.appendChild(h("div", { class: "skel skel-big" }));
    skel.appendChild(h("div", { class: "skel skel-card" }));
    view.appendChild(skel);

    var path, next, due;
    try {
      var results = await Promise.all([
        api("GET", "/api/paths/" + id),
        api("GET", "/api/paths/" + id + "/next"),
        api("GET", "/api/paths/" + id + "/reviews/due").catch(function () { return { due: [] }; })
      ]);
      path = results[0]; next = results[1]; due = (results[2] && results[2].due) || [];
    } catch (err) {
      if (stale(token)) return;
      renderLoadError(view, err, "Percorso non trovato");
      return;
    }
    if (stale(token)) return;
    state.currentPath = path;
    setPathContext(id);
    setPageTitle(path.title);
    renderPathView(view, path, next, due);
  }

  function renderPathView(view, path, next, due) {
    view.textContent = "";
    var prog = path.progress || { done: 0, total: 0, pct: 0, est_minutes: 0 };
    var minutesDone = 0;
    (path.modules || []).forEach(function (m) {
      (m.lessons || []).forEach(function (l) { if (l.status === "done") minutesDone += Number(l.est_minutes) || 0; });
    });

    view.appendChild(h("nav", { class: "breadcrumb", "aria-label": "Breadcrumb" },
      h("a", { href: "#/" }, "Percorsi"),
      h("span", { "aria-hidden": "true" }, "/"),
      h("span", null, path.title)
    ));

    view.appendChild(h("div", { class: "path-head" },
      h("h1", null, path.title),
      path.goal || path.description ? h("p", { class: "path-goal" }, path.description || path.goal) : null,
      h("div", { class: "badge-row" },
        sourceBadge(path.source_type),
        h("span", { class: "pill pill-muted" }, path.modules.length + " moduli · " + prog.total + " lezioni"),
        h("span", { class: "pill pill-muted" }, fmtMinutes(prog.est_minutes) + " stimati"),
        h("span", { class: "muted small" }, "Creato il " + fmtDate(path.created_at))
      )
    ));

    var cta = nextCta(next, path);
    var hero = h("section", { class: "card hero", "aria-label": "Progresso del percorso" },
      h("div", { class: "hero-main" },
        h("span", { class: "hero-eyebrow" }, "Progresso"),
        h("div", { class: "hero-title-row" },
          h("span", { class: "hero-pct" }, prog.pct + "%"),
          h("span", { class: "hero-count" }, prog.done + " di " + prog.total + " lezioni completate")
        ),
        progressBar(prog.pct, "", "Progresso del percorso"),
        h("span", { class: "hero-min" }, fmtMinutes(minutesDone) + " studiati di " + fmtMinutes(prog.est_minutes) + " stimati")
      ),
      cta ? h("div", { class: "hero-cta" },
        cta.href
          ? h("a", { class: "btn " + ctaClass(cta.tone), href: cta.href }, cta.label)
          : h("span", { class: "btn " + ctaClass(cta.tone), "aria-disabled": "true" }, cta.label),
        cta.hint ? h("span", { class: "hero-cta-hint" + (cta.tone === "warn" ? " warn" : "") }, cta.hint) : null
      ) : null
    );
    view.appendChild(hero);

    if (next && next.review_due_count > 0) {
      var dueBanner = h("div", { class: "banner banner-warn due-banner", role: "status" },
        h("div", null,
          h("div", { class: "due-title" }, iconEl("clock"),
            "Hai " + next.review_due_count + " " + (next.review_due_count === 1 ? "lezione" : "lezioni") + " da ripassare"),
          due.length ? h("div", { class: "due-list" }, due.map(function (r) {
            return h("a", { class: "review-link", href: "#/lesson/" + r.lesson_id }, r.title);
          })) : null
        )
      );
      view.appendChild(dueBanner);
    }

    var sectionHead = h("div", { class: "section-head" },
      h("h2", null, "Moduli e lezioni"),
      h("span", { class: "muted small" }, path.modules.length + " moduli")
    );
    view.appendChild(sectionHead);

    var list = h("div", { class: "module-list" });
    (path.modules || []).forEach(function (mod, idx) {
      var lessons = mod.lessons || [];
      var done = lessons.filter(function (l) { return l.status === "done"; }).length;
      var pct = lessons.length ? Math.round(100 * done / lessons.length) : 0;
      var rows = h("div", { class: "module-lessons" });
      lessons.forEach(function (l) {
        rows.appendChild(h("a", { class: "lesson-row " + l.status, href: "#/lesson/" + l.id },
          h("span", {
            class: "status-glyph status-" + l.status,
            role: "img",
            "aria-label": STATUS_LABELS[l.status] || l.status,
            title: STATUS_LABELS[l.status] || l.status
          }, STATUS_GLYPH[l.status] || "\u25cb"),
          h("span", { class: "lesson-row-main" },
            h("span", { class: "lesson-row-title" }, l.title),
            l.objective ? h("span", { class: "lesson-row-objective clamp-1" }, l.objective) : null
          ),
          l.status === "done" ? h("span", { class: "lesson-check", title: "Completata" }, iconEl("check")) : null,
          h("span", { class: "lesson-row-min" }, l.est_minutes + " min")
        ));
      });
      list.appendChild(h("article", { class: "card module-card" },
        h("div", { class: "module-head" },
          h("div", { class: "module-top" },
            h("span", { class: "module-num" }, String(idx + 1).padStart(2, "0")),
            h("div", { class: "module-info" },
              h("h2", { class: "module-title" }, mod.title),
              mod.description ? h("p", { class: "module-desc" }, mod.description) : null,
              h("div", { class: "module-meta" },
                h("span", null, lessons.length + " " + (lessons.length === 1 ? "lezione" : "lezioni") + " · " + done + " completate"),
                h("span", null, fmtMinutes(mod.est_minutes || 0)),
                h("span", { class: "bar bar-thin", "aria-hidden": "true" }, h("span", { class: "bar-fill", style: { width: pct + "%" } }))
              )
            )
          )
        ),
        rows
      ));
    });
    view.appendChild(list);

    view.appendChild(h("div", { class: "page-foot-link" },
      h("a", { class: "btn btn-ghost", href: "#/notebook/" + path.id }, iconEl("file"), "Aggiungi fonti al notebook")
    ));
  }

  /* ------------------------------------------------------------------ *
   * Lesson — #/lesson/{id}
   * ------------------------------------------------------------------ */

  function autosizeInput(el) {
    el.style.height = "auto";
    el.style.height = Math.min(el.scrollHeight || 40, 120) + "px";
  }

  function scoreRing(pct, passed) {
    var ns = "http://www.w3.org/2000/svg";
    var r = 34;
    var c = 2 * Math.PI * r;
    var wrap = h("div", { class: "score-ring", role: "img", "aria-label": pct + "%" });
    var svg = document.createElementNS(ns, "svg");
    svg.setAttribute("viewBox", "0 0 84 84");
    svg.setAttribute("width", "84");
    svg.setAttribute("height", "84");
    svg.setAttribute("aria-hidden", "true");
    var bg = document.createElementNS(ns, "circle");
    bg.setAttribute("cx", "42"); bg.setAttribute("cy", "42"); bg.setAttribute("r", String(r));
    bg.setAttribute("fill", "none"); bg.setAttribute("stroke", "var(--border)"); bg.setAttribute("stroke-width", "7");
    var fg = document.createElementNS(ns, "circle");
    fg.setAttribute("cx", "42"); fg.setAttribute("cy", "42"); fg.setAttribute("r", String(r));
    fg.setAttribute("fill", "none");
    fg.setAttribute("stroke", passed ? "var(--ok)" : "var(--warn)");
    fg.setAttribute("stroke-width", "7");
    fg.setAttribute("stroke-linecap", "round");
    fg.setAttribute("stroke-dasharray", c.toFixed(2));
    var clamped = Math.max(0, Math.min(100, Number(pct) || 0));
    fg.setAttribute("stroke-dashoffset", (c * (1 - clamped / 100)).toFixed(2));
    fg.setAttribute("transform", "rotate(-90 42 42)");
    svg.appendChild(bg);
    svg.appendChild(fg);
    wrap.appendChild(svg);
    wrap.appendChild(h("span", null, clamped + "%"));
    return wrap;
  }

  function buildTutorPanel(lesson, token) {
    var panel = h("aside", { class: "tutor-panel", "aria-label": "Tutor AI" });
    var enginePill = h("span", { class: "pill" });
    var messagesEl = h("div", { class: "tutor-messages", role: "log", "aria-live": "polite", "aria-label": "Conversazione con il tutor" });
    var errorBox = h("div", { class: "banner banner-error tutor-error", role: "alert", hidden: true });
    var input = h("textarea", { class: "tutor-input", rows: "1", placeholder: "Chiedi al tutor…", "aria-label": "Messaggio per il tutor" });
    var sendBtn = h("button", { class: "send-btn", type: "button", "aria-label": "Invia messaggio" }, iconEl("send"));
    var messages = (lesson.messages || []).slice();
    var sending = false;

    function inferEngine() {
      return state.health && state.health.ai && state.health.ai.configured ? "ai" : "offline";
    }
    var currentEngine = inferEngine();

    function paintEngine() {
      var isAi = currentEngine === "ai";
      enginePill.className = "pill " + (isAi ? "pill-accent" : "pill-muted");
      enginePill.textContent = isAi ? "AI" : "Offline";
      enginePill.title = isAi
        ? "Risposte generate dal provider AI configurato."
        : "Nessun provider AI configurato: il tutor risponde con estratti dalle tue fonti.";
    }
    paintEngine();

    function makeMessageNode(msg) {
      if (msg.role === "user") {
        return h("div", { class: "msg msg-user" }, msg.content || "");
      }
      var bubble = h("div", { class: "msg msg-assistant" });
      bubble.appendChild(h("div", { class: "md md-compact", html: renderMarkdown(msg.content || "") }));
      var citations = msg.citations || [];
      if (citations.length) {
        var chips = h("div", { class: "cite-chips" });
        citations.forEach(function (cit) {
          var label = "[fonte: " + (cit.title || "Fonte") + (cit.heading ? " \u00a7 " + cit.heading : "") + "]";
          var pop = h("div", { class: "cite-pop", hidden: true },
            h("div", { class: "cite-pop-title" }, (cit.title || "Fonte") + (cit.heading ? " \u00a7 " + cit.heading : "")),
            h("div", { class: "cite-pop-snippet" }, cit.snippet || "Nessun estratto disponibile.")
          );
          var chip = h("button", { class: "cite-chip", type: "button", "aria-expanded": "false", title: "Mostra l'estratto della fonte" }, label);
          chip.addEventListener("click", function () {
            var willOpen = pop.hidden;
            pop.hidden = !willOpen;
            chip.setAttribute("aria-expanded", willOpen ? "true" : "false");
            chip.classList.toggle("open", willOpen);
          });
          chips.appendChild(h("div", { class: "cite" }, chip, pop));
        });
        bubble.appendChild(chips);
      }
      if (msg.engine) {
        bubble.appendChild(h("div", { class: "msg-meta" }, msg.engine === "ai" ? "Risposta AI" : "Risposta offline dalle fonti"));
      }
      return bubble;
    }

    function renderEmpty() {
      var texts = ["Spiegami più semplice", "Fammi un esempio pratico", "Interrogami su questa lezione"];
      return h("div", { class: "tutor-empty" },
        h("p", { class: "tutor-empty-title" }, "Chiedi qualcosa sulla lezione: il tutor risponde usando il contenuto e le tue fonti, con citazioni."),
        h("div", { class: "suggestions" }, texts.map(function (text) {
          return h("button", { class: "suggestion-chip", type: "button", onclick: function () { sendMessage(text); } }, text);
        }))
      );
    }

    function renderAll() {
      messagesEl.textContent = "";
      if (!messages.length) { messagesEl.appendChild(renderEmpty()); return; }
      messages.forEach(function (m) { messagesEl.appendChild(makeMessageNode(m)); });
      messagesEl.scrollTop = messagesEl.scrollHeight;
    }

    async function sendMessage(textArg) {
      var text = String(textArg !== undefined ? textArg : input.value).trim();
      if (!text || sending) return;
      sending = true;
      errorBox.hidden = true;
      errorBox.textContent = "";
      input.value = "";
      autosizeInput(input);
      input.disabled = true;
      sendBtn.disabled = true;

      var empty = messagesEl.querySelector(".tutor-empty");
      if (empty) empty.remove();
      var userMsg = { role: "user", content: text };
      messages.push(userMsg);
      var userNode = makeMessageNode(userMsg);
      messagesEl.appendChild(userNode);
      var typing = h("div", { class: "msg msg-assistant typing" },
        h("span", { class: "typing-text" }, "Il tutor sta scrivendo…"),
        h("span", { class: "typing-dots", "aria-hidden": "true" }, h("i"), h("i"), h("i"))
      );
      messagesEl.appendChild(typing);
      messagesEl.scrollTop = messagesEl.scrollHeight;

      try {
        var res = await api("POST", "/api/lessons/" + lesson.id + "/chat", { message: text });
        if (stale(token)) return;
        typing.remove();
        if (res && res.reply) {
          messages.push(res.reply);
          messagesEl.appendChild(makeMessageNode(res.reply));
          if (res.reply.engine) currentEngine = res.reply.engine;
          else if (res.engine) currentEngine = res.engine;
          paintEngine();
        }
        messagesEl.scrollTop = messagesEl.scrollHeight;
      } catch (err) {
        typing.remove();
        if (userNode.parentNode) userNode.remove();
        messages.pop();
        if (!messages.length) messagesEl.appendChild(renderEmpty());
        input.value = text;
        autosizeInput(input);
        errorBox.textContent = "";
        errorBox.appendChild(iconEl("alert"));
        errorBox.appendChild(h("span", null, "Impossibile ottenere una risposta: " + humanError(err)));
        errorBox.hidden = false;
      } finally {
        sending = false;
        sendBtn.disabled = false;
        input.disabled = false;
        if (document.contains(input)) input.focus({ preventScroll: true });
      }
    }

    panel.appendChild(h("div", { class: "tutor-head" },
      h("div", { class: "tutor-title" }, iconEl("sparkles"), "Tutor AI"),
      enginePill
    ));
    panel.appendChild(messagesEl);
    panel.appendChild(errorBox);
    panel.appendChild(h("div", { class: "tutor-form" }, input, sendBtn));
    input.addEventListener("input", function () { autosizeInput(input); });
    input.addEventListener("keydown", function (ev) {
      if (ev.key === "Enter" && !ev.shiftKey && !ev.isComposing) {
        ev.preventDefault();
        sendMessage();
      }
    });
    sendBtn.addEventListener("click", function () { sendMessage(); });
    renderAll();
    state.currentChatInput = input;
    return panel;
  }

  function buildQuizCard(lesson, token) {
    var card = h("section", { class: "card quiz-card", "aria-labelledby": "quiz-title" });
    var lastSlot = h("div");
    card.appendChild(h("div", { class: "quiz-head" },
      h("div", null,
        h("h2", { id: "quiz-title" }, iconEl("check"), "Verifica"),
        h("p", { class: "quiz-sub" }, "Domande a scelta multipla per fissare i concetti.")
      ),
      lastSlot
    ));
    var body = h("div", { style: { display: "flex", flexDirection: "column", gap: "14px" } });
    card.appendChild(body);

    var quiz = null;
    var attempt = null;
    var answers = [];
    var busy = false;
    var generating = false;
    var loadingExisting = !!lesson.has_quiz;
    var errorText = "";

    function aiReady() {
      return !!(state.health && state.health.ai && state.health.ai.configured);
    }

    function paintLast() {
      lastSlot.textContent = "";
      var la = lesson.last_attempt;
      if (la) {
        lastSlot.appendChild(h("span", { class: "quiz-last" },
          "Ultimo tentativo: " + la.score + "/" + la.total + " · " + la.pct + "% · " + fmtDate(la.created_at, { year: false })));
      }
    }

    function setQuiz(res) {
      quiz = { id: res.quiz_id, questions: res.questions || [] };
      answers = new Array(quiz.questions.length).fill(null);
      attempt = null;
      errorText = "";
      loadingExisting = false;
      generating = false;
      busy = false;
      paint();
    }

    async function generateQuiz(force) {
      if (busy || generating) return;
      generating = true;
      errorText = "";
      paint();
      try {
        var res = await api("POST", "/api/lessons/" + lesson.id + "/quiz", { num_questions: 4, force: !!force });
        if (stale(token)) return;
        setQuiz(res);
        if (force) toast("Nuovo quiz generato");
      } catch (err) {
        if (stale(token)) return;
        generating = false;
        errorText = err && err.status === 409
          ? "Serve un provider AI: configuralo in Impostazioni per generare il quiz."
          : "Generazione non riuscita: " + humanError(err);
        paint();
      }
    }

    async function loadExisting() {
      try {
        var res = await api("POST", "/api/lessons/" + lesson.id + "/quiz", { num_questions: 4, force: false });
        if (stale(token)) return;
        setQuiz(res);
      } catch (err) {
        if (stale(token)) return;
        loadingExisting = false;
        errorText = "Impossibile caricare il quiz: " + humanError(err);
        paint();
      }
    }

    async function submitAttempt() {
      if (busy) return;
      var missing = answers.indexOf(null);
      if (missing !== -1) {
        errorText = "Rispondi a tutte le domande prima di consegnare (manca la " + (missing + 1) + ").";
        var slot = body.querySelector(".quiz-error");
        if (slot) { slot.textContent = ""; slot.appendChild(errorBanner(errorText)); }
        return;
      }
      busy = true;
      errorText = "";
      paint();
      try {
        var res = await api("POST", "/api/quizzes/" + quiz.id + "/attempt", { answers: answers.slice() });
        if (stale(token)) return;
        attempt = res;
        busy = false;
        lesson.last_attempt = { score: res.score, total: res.total, pct: res.pct, created_at: new Date().toISOString() };
        paint();
      } catch (err) {
        if (stale(token)) return;
        busy = false;
        errorText = "Consegna non riuscita: " + humanError(err);
        paint();
      }
    }

    function renderForm() {
      var wrap = h("div", { style: { display: "flex", flexDirection: "column", gap: "14px" } });
      quiz.questions.forEach(function (q, qi) {
        var opts = h("div", { class: "options", role: "radiogroup", "aria-label": "Risposte per la domanda " + (qi + 1) });
        (q.options || []).forEach(function (opt, oi) {
          var input = h("input", { type: "radio", name: "quiz-" + quiz.id + "-q" + qi, value: String(oi) });
          input.checked = answers[qi] === oi;
          var label = h("label", { class: "option-card" + (answers[qi] === oi ? " selected" : "") },
            input, h("span", { class: "option-text" }, opt));
          input.addEventListener("change", function () {
            answers[qi] = oi;
            for (var k = 0; k < opts.children.length; k++) {
              opts.children[k].classList.toggle("selected", k === oi);
            }
          });
          opts.appendChild(label);
        });
        wrap.appendChild(h("div", { class: "quiz-question" },
          h("div", { class: "quiz-q-title" },
            h("span", { class: "quiz-q-num" }, String(qi + 1).padStart(2, "0")),
            h("span", null, q.question)
          ),
          opts
        ));
      });
      wrap.appendChild(h("div", { class: "quiz-error" }, errorText ? errorBanner(errorText) : null));
      var submitBtn = h("button", { class: "btn btn-primary", type: "button", disabled: busy, onclick: submitAttempt },
        busy ? [h("span", { class: "spinner", "aria-hidden": "true" }), "Correzione…"] : "Consegna");
      wrap.appendChild(h("div", { class: "quiz-actions" },
        submitBtn,
        h("span", { class: "quiz-hint" }, "Puoi consegnare quando hai risposto a tutte le domande.")
      ));
      return wrap;
    }

    function renderResult() {
      var wrap = h("div", { class: "quiz-result" });
      if (errorText) wrap.appendChild(errorBanner(errorText));
      var passed = !!attempt.passed;
      wrap.appendChild(h("div", { class: "score-row" },
        scoreRing(attempt.pct, passed),
        h("div", null,
          h("div", { class: "score-big" }, attempt.score + " / " + attempt.total + " · " + attempt.pct + "%"),
          h("div", { class: "score-label" }, passed ? "Soglia superata (70%)" : "Soglia non superata (serve 70%)")
        )
      ));
      var bannerText;
      if (attempt.review_due_at) {
        bannerText = passed
          ? "Promosso — ripasso programmato per il " + fmtDate(attempt.review_due_at) + "."
          : "Rivedi la lezione e riprova — il ripasso è riprogrammato per il " + fmtDate(attempt.review_due_at) + ".";
      } else {
        bannerText = passed
          ? "Promosso. Completa la lezione per programmare il ripasso."
          : "Rivedi la lezione e riprova quando vuoi.";
      }
      wrap.appendChild(h("div", { class: "quiz-result-banner " + (passed ? "passed" : "failed") },
        iconEl(passed ? "check" : "refresh"),
        h("span", null, bannerText)
      ));
      var list = h("div", { class: "feedback-list" });
      (attempt.feedback || []).forEach(function (fb) {
        var q = (quiz && quiz.questions[fb.index]) || { options: [] };
        var item = h("div", { class: "feedback-item " + (fb.correct ? "correct" : "wrong") });
        item.appendChild(h("div", { class: "feedback-q" },
          h("span", { class: "feedback-ico " + (fb.correct ? "ok" : "no") }, iconEl(fb.correct ? "check" : "x")),
          h("span", null, (fb.index + 1) + ". " + fb.question)
        ));
        if (!fb.correct) {
          item.appendChild(h("div", { class: "feedback-line wrong-answer" },
            "La tua risposta: ", h("strong", null, q.options[fb.given] || "—")));
        }
        item.appendChild(h("div", { class: "feedback-line" },
          "Risposta corretta: ", h("strong", null, q.options[fb.correct_index] || "—")));
        if (fb.explanation) item.appendChild(h("div", { class: "feedback-exp" }, fb.explanation));
        list.appendChild(item);
      });
      wrap.appendChild(list);
      wrap.appendChild(h("div", { class: "quiz-actions" },
        h("button", {
          class: "btn btn-ghost", type: "button",
          onclick: function () {
            attempt = null;
            answers = new Array(quiz.questions.length).fill(null);
            errorText = "";
            paint();
          }
        }, "Rifai il quiz"),
        h("button", {
          class: "btn btn-soft", type: "button", disabled: generating,
          onclick: function () { generateQuiz(true); }
        }, generating ? [h("span", { class: "spinner", "aria-hidden": "true" }), "Generazione…"] : "Nuovo quiz")
      ));
      return wrap;
    }

    function paint() {
      paintLast();
      body.textContent = "";
      if (attempt && quiz) { body.appendChild(renderResult()); return; }
      if (quiz) { body.appendChild(renderForm()); return; }
      if (loadingExisting) {
        body.appendChild(h("div", { class: "quiz-actions" },
          h("span", { class: "skel-note" }, h("span", { class: "spinner", "aria-hidden": "true" }), "Caricamento del quiz…")
        ));
        return;
      }
      if (errorText) body.appendChild(errorBanner(errorText));
      var row = h("div", { class: "quiz-actions" });
      if (aiReady()) {
        var btn = h("button", { class: "btn btn-primary", type: "button", disabled: busy || generating, onclick: function () { generateQuiz(false); } },
          generating ? [h("span", { class: "spinner", "aria-hidden": "true" }), "Generazione…"] : "Genera quiz");
        row.appendChild(btn);
        row.appendChild(h("span", { class: "quiz-hint" }, "4 domande generate dal provider AI e salvate per questa lezione."));
      } else {
        row.appendChild(h("button", { class: "btn btn-primary", type: "button", disabled: true, title: "Serve un provider AI (Impostazioni)" }, "Genera quiz"));
        row.appendChild(h("span", { class: "quiz-hint" },
          "Serve un provider AI (", h("a", { href: "#/settings" }, "Impostazioni"), "). Offline puoi ripassare con il tutor e le fonti."));
      }
      body.appendChild(row);
    }

    paint();
    if (lesson.has_quiz) loadExisting();
    return card;
  }

  async function renderLesson(view, id, token) {
    setPageTitle("Lezione");
    var skel = h("div", { class: "skeleton", "aria-busy": "true", "aria-label": "Caricamento della lezione" });
    skel.appendChild(h("div", { class: "skel skel-title" }));
    skel.appendChild(h("div", { class: "skel skel-sub" }));
    skel.appendChild(h("div", { class: "skel-grid" },
      h("div", { class: "skel skel-big" }),
      h("div", { class: "skel skel-big" })
    ));
    view.appendChild(skel);

    var lesson;
    try {
      lesson = await api("GET", "/api/lessons/" + id);
    } catch (err) {
      if (stale(token)) return;
      renderLoadError(view, err, "Lezione non trovata");
      return;
    }
    if (stale(token)) return;

    state.currentPathId = lesson.path_id;
    state.routePathId = lesson.path_id;
    saveLastPath(lesson.path_id);
    updatePathSelector();
    updateNav();

    // While content is generated show a clear skeleton message.
    if (!lesson.content_md) {
      view.textContent = "";
      view.appendChild(h("div", { class: "skeleton", "aria-busy": "true" },
        h("div", { class: "skel skel-title" }),
        h("div", { class: "skel skel-sub" }),
        h("div", { class: "skel-grid" },
          skeletonLines(5, "Sto preparando la lezione…"),
          h("div", { class: "skel skel-big" })
        )
      ));
    }

    var path = null;
    var contentError = null;
    var results = await Promise.all([
      api("GET", "/api/paths/" + lesson.path_id).catch(function () { return null; }),
      lesson.content_md
        ? Promise.resolve(null)
        : api("POST", "/api/lessons/" + id + "/content", {}).catch(function (err) { return { error: err }; })
    ]);
    if (stale(token)) return;
    path = results[0];
    var contentRes = results[1];
    if (contentRes && contentRes.error) {
      contentError = contentRes.error;
      lesson.content_md = null;
    } else if (contentRes && typeof contentRes.content_md === "string") {
      lesson.content_md = contentRes.content_md;
      lesson.content_engine = contentRes.engine;
    }
    if (path) state.currentPath = path;
    setPageTitle(lesson.title);
    renderLessonView(view, lesson, path, token, contentError);
  }

  function renderLessonView(view, lesson, path, token, contentError) {
    view.textContent = "";

    var module = null;
    var lessonNumber = 1;
    if (path && path.modules) {
      for (var mi = 0; mi < path.modules.length; mi++) {
        var mod = path.modules[mi];
        var li = (mod.lessons || []).findIndex(function (l) { return l.id === lesson.id; });
        if (li !== -1) { module = mod; lessonNumber = li + 1; break; }
      }
    }

    var root = h("div", { class: "lesson-page" });
    root.appendChild(h("a", { class: "back-link", href: "#/path/" + lesson.path_id },
      "← " + (path ? path.title : "Percorso")));

    var pillSlot = h("span");
    var engineSlot = h("span");
    var headBtnSlot = h("div", { class: "lesson-head-actions" });
    var footBtnSlot = h("div", { class: "lesson-foot-actions" });
    var footNote = h("span", { class: "muted small" }, "");

    function statusPillNode(status) {
      var cls = status === "done" ? "pill-ok" : status === "in_progress" ? "pill-accent" : "pill-muted";
      return h("span", { class: "pill " + cls },
        h("span", { class: "dot", "aria-hidden": "true" }),
        STATUS_LABELS[status] || status
      );
    }

    function paintStatus() {
      pillSlot.textContent = "";
      pillSlot.appendChild(statusPillNode(lesson.status));
      headBtnSlot.textContent = "";
      headBtnSlot.appendChild(statusButtonNode("btn btn-sm"));
      footBtnSlot.textContent = "";
      footBtnSlot.appendChild(statusButtonNode("btn"));
      footNote.textContent = lesson.status === "done"
        ? "Lezione completata. Puoi riaprirla in qualsiasi momento."
        : "Quando hai finito, segna la lezione come completata per programmare il ripasso.";
    }

    function statusButtonNode(extra) {
      if (lesson.status === "done") {
        return h("button", { class: extra + " btn-ghost", type: "button", onclick: reopenLesson }, iconEl("refresh"), "Riapri");
      }
      return h("button", { class: extra + " btn-primary", type: "button", onclick: completeLesson }, iconEl("check"), "Segna come completata");
    }

    async function completeLesson() {
      try {
        var res = await api("PATCH", "/api/lessons/" + lesson.id, { status: "done" });
        if (stale(token)) return;
        lesson.status = (res && res.status) || "done";
        lesson.completed_at = res && res.completed_at;
        paintStatus();
        toast("Lezione completata — ripasso programmato");
      } catch (err) {
        toast("Impossibile aggiornare la lezione: " + humanError(err), "error");
      }
    }

    async function reopenLesson() {
      if (!window.confirm("Riaprire la lezione? Lo stato di completamento e il ripasso programmato verranno rimossi.")) return;
      try {
        var res = await api("PATCH", "/api/lessons/" + lesson.id, { status: "todo" });
        if (stale(token)) return;
        lesson.status = (res && res.status) || "todo";
        lesson.completed_at = null;
        paintStatus();
        toast("Lezione riaperta");
      } catch (err) {
        toast("Impossibile aggiornare la lezione: " + humanError(err), "error");
      }
    }

    var mdSlot = h("div");
    function paintEngineBadge() {
      engineSlot.textContent = "";
      if (!lesson.content_engine) return;
      engineSlot.appendChild(h("span", { class: "pill " + (lesson.content_engine === "ai" ? "pill-accent" : "pill-muted") },
        lesson.content_engine === "ai" ? "Contenuto AI" : "Contenuto template"));
    }
    function paintContent() {
      mdSlot.textContent = "";
      if (contentError) {
        mdSlot.appendChild(errorBanner("Impossibile generare il contenuto: " + humanError(contentError)));
        return;
      }
      mdSlot.appendChild(h("div", { class: "md", html: renderMarkdown(lesson.content_md || "") }));
    }

    var regenLabel = h("span", null, "Rigenera");
    var regenBtn = h("button", { class: "btn btn-ghost btn-sm", type: "button" }, iconEl("refresh"), regenLabel);
    regenBtn.addEventListener("click", async function () {
      if (!window.confirm("Rigenerare il contenuto della lezione? Il testo attuale verrà sostituito.")) return;
      var prevContent = lesson.content_md;
      var prevEngine = lesson.content_engine;
      regenBtn.disabled = true;
      regenLabel.textContent = "Rigenerazione…";
      mdSlot.textContent = "";
      mdSlot.appendChild(h("div", { class: "skeleton" },
        h("div", { class: "skel skel-line" }),
        h("div", { class: "skel skel-line" }),
        h("div", { class: "skel skel-line short" }),
        h("p", { class: "skel-note" }, h("span", { class: "spinner", "aria-hidden": "true" }), "Sto riscrivendo la lezione…")
      ));
      try {
        var res = await api("POST", "/api/lessons/" + lesson.id + "/content", { force: true });
        if (stale(token)) return;
        contentError = null;
        lesson.content_md = res.content_md;
        lesson.content_engine = res.engine;
        paintEngineBadge();
        paintContent();
        toast("Lezione rigenerata");
      } catch (err) {
        if (stale(token)) return;
        lesson.content_md = prevContent;
        lesson.content_engine = prevEngine;
        paintContent();
        toast("Rigenerazione non riuscita: " + humanError(err), "error");
      } finally {
        if (document.contains(regenBtn)) {
          regenBtn.disabled = false;
          regenLabel.textContent = "Rigenera";
        }
      }
    });

    root.appendChild(h("div", { class: "lesson-head" },
      h("div", { class: "lesson-head-row" },
        h("div", { style: { minWidth: "0" } },
          h("div", { class: "eyebrow" }, (module ? module.title + " · " : "") + "Lezione " + lessonNumber),
          h("h1", null, lesson.title),
          h("div", { class: "lesson-meta" },
            pillSlot,
            h("span", { class: "meta-item" }, iconEl("clock"), lesson.est_minutes + " min")
          )
        ),
        headBtnSlot
      )
    ));

    paintStatus();
    paintEngineBadge();
    paintContent();

    var contentCard = h("section", { class: "card lesson-card", "aria-label": "Contenuto della lezione" },
      h("div", { class: "lesson-toolbar" },
        h("span", { class: "lesson-toolbar-label" }, "Lezione"),
        h("div", { class: "lesson-toolbar-actions" }, engineSlot, regenBtn)
      ),
      h("div", { class: "objective-callout" },
        h("span", { class: "objective-label" }, "Obiettivo"),
        h("p", null, lesson.objective || "Nessun obiettivo specificato.")
      ),
      mdSlot,
      h("div", { class: "lesson-foot" }, footNote, footBtnSlot)
    );

    var tutorPanel = buildTutorPanel(lesson, token);
    var quizCard = buildQuizCard(lesson, token);

    root.appendChild(h("div", { class: "lesson-grid" },
      h("div", { class: "lesson-col" }, contentCard, quizCard),
      tutorPanel
    ));

    var fab = h("button", { class: "fab-tutor", type: "button", "aria-label": "Apri il tutor" },
      iconEl("chat"), "Tutor");
    fab.addEventListener("click", function () {
      tutorPanel.scrollIntoView({
        behavior: window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth",
        block: "start"
      });
      var inp = tutorPanel.querySelector(".tutor-input");
      if (inp) setTimeout(function () { inp.focus({ preventScroll: true }); }, 350);
    });
    root.appendChild(fab);

    view.appendChild(root);
  }

  /* ------------------------------------------------------------------ *
   * Notebook — #/notebook/{id}
   * ------------------------------------------------------------------ */

  async function renderNotebook(view, id, token) {
    setPageTitle("Notebook");
    var skel = h("div", { class: "skeleton", "aria-busy": "true", "aria-label": "Caricamento del notebook" });
    skeletonTitle().forEach(function (n) { skel.appendChild(n); });
    skel.appendChild(h("div", { class: "skel skel-card" }));
    skel.appendChild(h("div", { class: "skel skel-card" }));
    view.appendChild(skel);

    var path, sources;
    try {
      var results = await Promise.all([
        api("GET", "/api/paths/" + id),
        api("GET", "/api/paths/" + id + "/sources")
      ]);
      path = results[0];
      sources = (results[1] && results[1].sources) || [];
    } catch (err) {
      if (stale(token)) return;
      renderLoadError(view, err, "Percorso non trovato");
      return;
    }
    if (stale(token)) return;
    state.currentPath = path;
    setPathContext(id);
    setPageTitle("Notebook · " + path.title);
    renderNotebookView(view, path, sources, token);
  }

  function renderNotebookView(view, path, sources, token) {
    view.textContent = "";

    view.appendChild(h("div", { class: "page-head" },
      h("div", null,
        h("h1", null, "Notebook"),
        h("p", { class: "page-sub" },
          h("a", { href: "#/path/" + path.id, style: { fontWeight: "600" } }, path.title),
          " — Le fonti vengono indicizzate e usate dal tutor per rispondere con citazioni."
        )
      )
    ));

    var addCard = h("section", { class: "card add-source-card", "aria-labelledby": "add-source-title" });
    var errorBox = h("div", { class: "banner banner-error", role: "alert", hidden: true });
    var errorSlot = h("div", { class: "sources-list" });
    var sourcesHeadCount = h("span", { class: "pill pill-muted" }, "");
    var sourcesHead = h("div", { class: "sources-head" }, h("h2", null, "Fonti"), sourcesHeadCount);

    function showAddError(msg) {
      errorBox.textContent = "";
      if (msg) {
        errorBox.appendChild(iconEl("alert"));
        errorBox.appendChild(h("span", null, msg));
        errorBox.hidden = false;
      } else {
        errorBox.hidden = true;
      }
    }

    function renderSources(list) {
      sourcesHeadCount.textContent = list.length + " " + (list.length === 1 ? "fonte" : "fonti");
      errorSlot.textContent = "";
      if (!list.length) {
        errorSlot.appendChild(h("div", { class: "card empty-state" },
          h("div", { class: "empty-icon" }, iconEl("file")),
          h("h2", null, "Nessuna fonte nel notebook"),
          h("p", null, "Le fonti rendono le risposte del tutor concrete e citabili: carica dispense, appunti o incolla un testo di riferimento. Ogni risposta citerà il passaggio usato."),
          h("div", { class: "empty-actions" },
            h("a", { class: "btn btn-ghost", href: "#/path/" + path.id }, "Torna al percorso"))
        ));
        return;
      }
      list.forEach(function (s) {
        errorSlot.appendChild(h("article", { class: "card source-card" },
          h("div", { class: "source-main" },
            h("div", { class: "source-title-row" },
              h("h3", { class: "source-title" }, s.title),
              h("span", { class: "kind-badge" }, s.kind || "txt")
            ),
            h("div", { class: "source-meta" },
              s.filename ? h("span", null, s.filename) : null,
              h("span", null, fmtInt(s.chars) + " caratteri"),
              h("span", null, s.chunks + " " + (s.chunks === 1 ? "blocco" : "blocchi")),
              h("span", null, "Aggiunta il " + fmtDate(s.created_at))
            )
          ),
          h("button", { class: "btn btn-danger-ghost btn-sm", type: "button", onclick: function () { deleteSource(s); } },
            iconEl("trash"), "Elimina")
        ));
      });
    }

    async function reloadSources() {
      try {
        var data = await api("GET", "/api/paths/" + path.id + "/sources");
        if (stale(token)) return;
        renderSources((data && data.sources) || []);
      } catch (err) {
        if (stale(token)) return;
        toast("Impossibile aggiornare le fonti: " + humanError(err), "error");
      }
    }

    async function deleteSource(s) {
      if (!window.confirm('Eliminare la fonte "' + s.title + '"? Il tutor non potrà più citarla.')) return;
      try {
        await api("DELETE", "/api/sources/" + s.id);
        toast("Fonte eliminata");
        await reloadSources();
      } catch (err) {
        toast("Impossibile eliminare la fonte: " + humanError(err), "error");
      }
    }

    /* Upload tab */
    var fileInput = h("input", { type: "file", accept: ".md,.markdown,.txt", id: "nb-file", hidden: true });
    var selectedFile = null;
    var fileLabel = h("div", { class: "selected-file", hidden: true });
    var uploadBtn = h("button", { class: "btn btn-primary", type: "button", disabled: true }, iconEl("upload"), "Carica fonte");
    var dropzone = h("div", { class: "dropzone", tabindex: "0", role: "button", "aria-label": "Carica un file Markdown o di testo" },
      h("div", { class: "dropzone-icon" }, iconEl("upload")),
      h("div", { class: "dropzone-title" }, "Trascina qui un file o clicca per sceglierlo"),
      h("div", { class: "dropzone-hint" }, "File .md, .markdown o .txt · max 512 KB · UTF-8")
    );

    function validFile(file) {
      if (!file) return "Nessun file selezionato.";
      if (!/\.(md|markdown|txt)$/i.test(file.name || "")) return "Formato non supportato: usa un file .md, .markdown o .txt.";
      if (file.size > 512 * 1024) return "Il file supera 512 KB: riducilo o incolla solo le parti che servono.";
      return null;
    }

    function setSelectedFile(file) {
      var problem = validFile(file);
      if (problem) {
        selectedFile = null;
        fileLabel.hidden = true;
        uploadBtn.disabled = true;
        showAddError(problem);
        return;
      }
      showAddError(null);
      selectedFile = file;
      fileLabel.hidden = false;
      fileLabel.textContent = "";
      fileLabel.appendChild(h("span", { class: "selected-file-name" }, file.name + " · " + Math.max(1, Math.round(file.size / 1024)) + " KB"));
      fileLabel.appendChild(h("button", {
        class: "btn btn-danger-ghost btn-sm", type: "button",
        onclick: function () {
          selectedFile = null;
          fileInput.value = "";
          fileLabel.hidden = true;
          uploadBtn.disabled = true;
        }
      }, "Rimuovi"));
      uploadBtn.disabled = false;
    }

    function triggerFilePick() { fileInput.click(); }
    dropzone.addEventListener("click", triggerFilePick);
    dropzone.addEventListener("keydown", function (ev) {
      if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); triggerFilePick(); }
    });
    fileInput.addEventListener("change", function () {
      if (fileInput.files && fileInput.files[0]) setSelectedFile(fileInput.files[0]);
    });
    ["dragenter", "dragover"].forEach(function (name) {
      dropzone.addEventListener(name, function (ev) { ev.preventDefault(); dropzone.classList.add("dragover"); });
    });
    ["dragleave", "drop"].forEach(function (name) {
      dropzone.addEventListener(name, function (ev) { ev.preventDefault(); dropzone.classList.remove("dragover"); });
    });
    dropzone.addEventListener("drop", function (ev) {
      var files = ev.dataTransfer && ev.dataTransfer.files;
      if (files && files[0]) setSelectedFile(files[0]);
    });

    uploadBtn.addEventListener("click", async function () {
      if (!selectedFile) return;
      var problem = validFile(selectedFile);
      if (problem) { showAddError(problem); return; }
      showAddError(null);
      uploadBtn.disabled = true;
      var label = h("span", null, "Caricamento…");
      uploadBtn.textContent = "";
      uploadBtn.appendChild(h("span", { class: "spinner", "aria-hidden": "true" }));
      uploadBtn.appendChild(label);
      var fd = new FormData();
      fd.append("file", selectedFile, selectedFile.name);
      try {
        await api("POST", "/api/paths/" + path.id + "/sources", fd);
        if (stale(token)) return;
        toast("Fonte aggiunta");
        selectedFile = null;
        fileInput.value = "";
        fileLabel.hidden = true;
        await reloadSources();
      } catch (err) {
        if (stale(token)) return;
        showAddError("Caricamento non riuscito: " + humanError(err));
      } finally {
        if (document.contains(uploadBtn)) {
          uploadBtn.textContent = "";
          uploadBtn.appendChild(iconEl("upload"));
          uploadBtn.appendChild(h("span", null, "Carica fonte"));
          uploadBtn.disabled = !selectedFile;
        }
      }
    });

    var uploadPanel = h("div", { class: "tab-panel", role: "tabpanel", "aria-labelledby": "nb-tab-upload" },
      dropzone,
      fileInput,
      fileLabel,
      h("div", { class: "form-row" }, uploadBtn)
    );

    /* Paste tab */
    var pasteTitle = h("input", { class: "input", type: "text", id: "nb-paste-title", placeholder: "Titolo (facoltativo) — es. Appunti payroll" });
    var pasteText = h("textarea", { class: "textarea", id: "nb-paste-text", rows: "7", placeholder: "Incolla qui appunti, dispense o riassunti…" });
    var pasteBtn = h("button", { class: "btn btn-primary", type: "button" }, iconEl("plus"), "Aggiungi fonte");
    var pastePanel = h("form", { class: "tab-panel", role: "tabpanel", "aria-labelledby": "nb-tab-paste", hidden: true },
      h("div", { class: "field" },
        h("label", { for: "nb-paste-title" }, "Titolo"),
        pasteTitle
      ),
      h("div", { class: "field" },
        h("label", { for: "nb-paste-text" }, "Testo della fonte"),
        pasteText,
        h("span", { class: "field-hint" }, "Il testo viene diviso in blocchi per titolo e citato dal tutor nei passaggi più pertinenti.")
      ),
      h("div", { class: "form-row" }, pasteBtn)
    );
    pasteBtn.addEventListener("click", async function () {
      var content = pasteText.value.trim();
      if (!content) { showAddError("Incolla del testo per aggiungere una fonte."); pasteText.focus(); return; }
      showAddError(null);
      pasteBtn.disabled = true;
      var oldChildren = Array.prototype.slice.call(pasteBtn.childNodes);
      pasteBtn.textContent = "";
      pasteBtn.appendChild(h("span", { class: "spinner", "aria-hidden": "true" }));
      pasteBtn.appendChild(h("span", null, "Aggiunta…"));
      var payload = { content: content };
      if (pasteTitle.value.trim()) payload.title = pasteTitle.value.trim();
      try {
        await api("POST", "/api/paths/" + path.id + "/sources", payload);
        if (stale(token)) return;
        toast("Fonte aggiunta");
        pasteTitle.value = "";
        pasteText.value = "";
        await reloadSources();
      } catch (err) {
        if (stale(token)) return;
        showAddError("Aggiunta non riuscita: " + humanError(err));
      } finally {
        if (document.contains(pasteBtn)) {
          pasteBtn.textContent = "";
          pasteBtn.appendChild(iconEl("plus"));
          pasteBtn.appendChild(h("span", null, "Aggiungi fonte"));
          pasteBtn.disabled = false;
        }
      }
    });

    var uploadTabBtn = h("button", { class: "tab active", type: "button", role: "tab", id: "nb-tab-upload", "aria-selected": "true", "aria-controls": "nb-panel-upload" }, "Carica file");
    var pasteTabBtn = h("button", { class: "tab", type: "button", role: "tab", id: "nb-tab-paste", "aria-selected": "false", "aria-controls": "nb-panel-paste" }, "Incolla testo");
    pastePanel.id = "nb-panel-paste";
    uploadPanel.id = "nb-panel-upload";
    function selectSourceTab(mode) {
      var isUpload = mode === "upload";
      uploadPanel.hidden = !isUpload;
      pastePanel.hidden = isUpload;
      uploadTabBtn.classList.toggle("active", isUpload);
      pasteTabBtn.classList.toggle("active", !isUpload);
      uploadTabBtn.setAttribute("aria-selected", isUpload ? "true" : "false");
      pasteTabBtn.setAttribute("aria-selected", !isUpload ? "true" : "false");
    }
    uploadTabBtn.addEventListener("click", function () { selectSourceTab("upload"); });
    pasteTabBtn.addEventListener("click", function () { selectSourceTab("paste"); });

    addCard.appendChild(h("h2", { id: "add-source-title" }, "Aggiungi fonte"));
    addCard.appendChild(h("div", { class: "tabs", role: "tablist", "aria-label": "Come aggiungere la fonte" }, uploadTabBtn, pasteTabBtn));
    addCard.appendChild(uploadPanel);
    addCard.appendChild(pastePanel);
    addCard.appendChild(errorBox);

    view.appendChild(addCard);
    view.appendChild(sourcesHead);
    view.appendChild(errorSlot);
    renderSources(sources);
  }

  /* ------------------------------------------------------------------ *
   * Dashboard — #/dashboard/{id}
   * ------------------------------------------------------------------ */

  async function renderDashboard(view, id, token) {
    setPageTitle("Dashboard");
    var skel = h("div", { class: "skeleton", "aria-busy": "true", "aria-label": "Caricamento della dashboard" });
    skeletonTitle().forEach(function (n) { skel.appendChild(n); });
    skel.appendChild(h("div", { class: "skel-grid" },
      h("div", { class: "skel skel-card" }), h("div", { class: "skel skel-card" })
    ));
    view.appendChild(skel);

    var path, dash, next;
    try {
      var results = await Promise.all([
        api("GET", "/api/paths/" + id),
        api("GET", "/api/paths/" + id + "/dashboard"),
        api("GET", "/api/paths/" + id + "/next")
      ]);
      path = results[0]; dash = results[1]; next = results[2];
    } catch (err) {
      if (stale(token)) return;
      renderLoadError(view, err, "Percorso non trovato");
      return;
    }
    if (stale(token)) return;
    state.currentPath = path;
    setPathContext(id);
    setPageTitle("Dashboard · " + path.title);
    renderDashboardView(view, path, dash, next);
  }

  function renderDashboardView(view, path, dash, next) {
    view.textContent = "";
    var prog = dash.progress || { done: 0, total: 0, pct: 0, est_minutes: 0, minutes_done: 0 };
    var streak = dash.streak || { current: 0, best: 0, today_active: false };
    var quizStats = dash.quiz || { attempts: 0, avg_pct: 0 };
    var reviews = dash.reviews || { due: 0, next_due: null };

    view.appendChild(h("div", { class: "page-head" },
      h("div", null,
        h("h1", null, "Dashboard"),
        h("p", { class: "page-sub" }, path.title)
      ),
      h("a", { class: "btn btn-ghost", href: "#/path/" + path.id }, "Apri percorso", iconEl("arrowRight"))
    ));

    /* Stat cards */
    var stats = h("div", { class: "stats-grid" });

    var progressCard = h("section", { class: "card stat-card", "aria-label": "Progresso" },
      h("span", { class: "stat-label" }, "Progresso"),
      h("div", { class: "stat-value" }, String(prog.pct) + "%"),
      progressBar(prog.pct, "bar-thin", "Progresso del percorso"),
      h("div", { class: "stat-sub" }, prog.done + " di " + prog.total + " lezioni"),
      h("div", { class: "stat-sub" }, fmtMinutes(prog.minutes_done) + " di " + fmtMinutes(prog.est_minutes) + " stimati")
    );
    stats.appendChild(progressCard);

    var streakCard = h("section", { class: "card stat-card", "aria-label": "Streak" },
      h("span", { class: "stat-label" }, "Streak"),
      h("div", { class: "stat-value" },
        h("span", { class: "flame" }, iconEl("flame")),
        String(streak.current),
        h("span", { class: "unit" }, streak.current === 1 ? "giorno" : "giorni")
      ),
      h("div", { class: "stat-sub" },
        streak.today_active
          ? h("span", null, h("span", { class: "ok-dot", "aria-hidden": "true" }), "Attivo oggi")
          : "Studia oggi per non interromperla"
      ),
      h("div", { class: "stat-sub" }, "Record: " + streak.best + " " + (streak.best === 1 ? "giorno" : "giorni"))
    );
    stats.appendChild(streakCard);

    var quizCard = h("section", { class: "card stat-card", "aria-label": "Quiz" },
      h("span", { class: "stat-label" }, "Quiz"),
      h("div", { class: "stat-value" }, quizStats.attempts ? String(quizStats.avg_pct) + "%" : "—"),
      h("div", { class: "stat-sub" }, quizStats.attempts
        ? "Media su " + quizStats.attempts + " " + (quizStats.attempts === 1 ? "tentativo" : "tentativi")
        : "Nessun tentativo ancora")
    );
    stats.appendChild(quizCard);

    var reviewsCard = h("section", { class: "card stat-card", "aria-label": "Revisioni" },
      h("span", { class: "stat-label" }, "Revisioni"),
      h("div", { class: "stat-value" }, String(reviews.due)),
      h("div", { class: "stat-sub" }, reviews.due
        ? (reviews.due === 1 ? "1 lezione da ripassare" : reviews.due + " lezioni da ripassare")
        : "Nessun ripasso in scadenza"),
      h("div", { class: "stat-sub" }, "Prossimo: " + nextDueLabel(reviews.next_due))
    );
    stats.appendChild(reviewsCard);

    view.appendChild(stats);

    /* Activity heatmap */
    var heatCard = h("section", { class: "card heat-card", "aria-labelledby": "heat-title" });
    var legend = h("div", { class: "heat-legend" }, "Meno",
      h("span", { class: "legend-cell heat-0" }),
      h("span", { class: "legend-cell heat-1" }),
      h("span", { class: "legend-cell heat-2" }),
      h("span", { class: "legend-cell heat-3" }),
      h("span", { class: "legend-cell heat-4" }),
      "Più"
    );
    heatCard.appendChild(h("div", { class: "heat-head" },
      h("div", null,
        h("h2", { id: "heat-title" }, "Attività ultimi 14 giorni"),
        h("span", { class: "heat-sub" }, "Lezioni completate, quiz e messaggi al tutor")
      ),
      legend
    ));
    var heatGrid = h("div", { class: "heat-grid" });
    (dash.activity || []).forEach(function (day) {
      var d = parseDateValue(day.date);
      if (!d) return;
      var count = Number(day.count) || 0;
      var level = count <= 0 ? 0 : count >= 4 ? 4 : count;
      var tip = count + " " + (count === 1 ? "attività" : "attività") + " · " + fmtDate(day.date, { year: false });
      heatGrid.appendChild(h("div", {
        class: "heat-col",
        tabindex: "0",
        "data-tip": tip,
        "aria-label": tip,
        role: "img"
      },
        h("span", { class: "heat-day" }, WEEKDAYS[d.getDay()]),
        h("span", { class: "heat-cell heat-" + level }),
        h("span", { class: "heat-date" }, String(d.getDate()))
      ));
    });
    heatCard.appendChild(heatGrid);
    view.appendChild(heatCard);

    /* Next step + recent activity */
    var cta = nextCta(next, path);
    var nextCard = h("section", { class: "card next-card", "aria-labelledby": "next-title" });
    nextCard.appendChild(h("h2", { id: "next-title" }, "Prossimo passo"));
    if (cta) {
      if (cta.href) nextCard.appendChild(h("a", { class: "btn next-cta " + ctaClass(cta.tone), href: cta.href }, cta.label));
      else nextCard.appendChild(h("span", { class: "btn next-cta " + ctaClass(cta.tone), "aria-disabled": "true" }, cta.label));
      if (cta.hint) nextCard.appendChild(h("span", { class: "next-hint" + (cta.tone === "warn" ? " warn" : "") }, cta.hint));
    } else {
      nextCard.appendChild(h("p", { class: "muted" }, "Nessuna lezione in programma."));
    }
    if (reviews.due > 0) {
      nextCard.appendChild(h("span", { class: "next-hint" }, reviews.due + " " + (reviews.due === 1 ? "lezione da ripassare" : "lezioni da ripassare") + " · " + nextDueLabel(reviews.next_due)));
    }

    var recentCard = h("section", { class: "card recent-card", "aria-labelledby": "recent-title" });
    recentCard.appendChild(h("h2", { id: "recent-title" }, "Attività recente"));
    var recent = dash.recent || [];
    if (!recent.length) {
      recentCard.appendChild(h("p", { class: "recent-empty" }, "Ancora nessuna attività: apri il percorso e completa la prima lezione."));
    } else {
      var recentList = h("div", { class: "recent-list" });
      recent.forEach(function (ev) {
        var label = ev.lesson_id
          ? h("a", { href: "#/lesson/" + ev.lesson_id }, ev.label || ev.type)
          : h("span", null, ev.label || ev.type);
        recentList.appendChild(h("div", { class: "recent-item" },
          h("span", { class: "recent-label" }, h("span", { class: "recent-dot", "aria-hidden": "true" }), label),
          h("span", { class: "recent-time", title: fmtDate(ev.created_at) }, relTime(ev.created_at))
        ));
      });
      recentCard.appendChild(recentList);
    }

    view.appendChild(h("div", { class: "dash-grid" }, nextCard, recentCard));
  }

  /* ------------------------------------------------------------------ *
   * Settings — #/settings
   * ------------------------------------------------------------------ */

  async function renderSettings(view, token) {
    setPageTitle("Impostazioni");
    var skel = h("div", { class: "skeleton", "aria-busy": "true", "aria-label": "Caricamento delle impostazioni" });
    skeletonTitle().forEach(function (n) { skel.appendChild(n); });
    skel.appendChild(h("div", { class: "skel skel-card" }));
    skel.appendChild(h("div", { class: "skel skel-card" }));
    view.appendChild(skel);

    var settings, health;
    try {
      var results = await Promise.all([
        api("GET", "/api/settings"),
        api("GET", "/api/health").catch(function () { return null; })
      ]);
      settings = results[0];
      health = results[1];
    } catch (err) {
      if (stale(token)) return;
      renderLoadError(view, err);
      return;
    }
    if (stale(token)) return;
    state.settings = settings;
    if (health) { state.health = health; updateAiPill(); }
    renderSettingsView(view, settings, token);
  }

  function renderSettingsView(view, settings, token) {
    view.textContent = "";
    view.appendChild(h("div", { class: "page-head" },
      h("div", null,
        h("h1", null, "Impostazioni"),
        h("p", { class: "page-sub" }, "Configura il provider AI e scopri cosa funziona anche senza.")
      )
    ));

    var stack = h("div", { class: "settings-stack" });

    /* Provider AI card */
    var providerLabel = settings.provider === "ollama" ? "Ollama (locale)"
      : settings.provider === "openai_compatible" ? "OpenAI-compatibile" : "—";
    var sourceLabel = settings.source === "db" ? "Database locale"
      : settings.source === "env" ? "Variabili d'ambiente" : "Valori predefiniti";
    var ENV_NAMES = { base_url: "STUDY_PILOT_BASE_URL", model: "STUDY_PILOT_MODEL", api_key: "STUDY_PILOT_API_KEY" };
    var envActive = Object.keys(settings.env_override || {})
      .filter(function (k) { return settings.env_override[k]; })
      .map(function (k) { return ENV_NAMES[k] || k; });

    var card = h("section", { class: "card", "aria-labelledby": "ai-provider-title" });
    card.appendChild(h("div", { class: "card-head" },
      h("h2", { id: "ai-provider-title" }, "Provider AI"),
      h("span", { class: "pill " + (settings.configured ? "pill-ok" : "pill-muted") },
        h("span", { class: "dot", "aria-hidden": "true" }),
        settings.configured ? "Configurato" : "Non configurato")
    ));

    var kv = h("div", { class: "kv-list" },
      h("div", { class: "kv" }, h("span", { class: "kv-label" }, "Stato"), h("span", { class: "kv-value" }, settings.configured ? "Pronto all'uso" : "Modalità offline")),
      h("div", { class: "kv" }, h("span", { class: "kv-label" }, "Provider"), h("span", { class: "kv-value" }, providerLabel)),
      h("div", { class: "kv" }, h("span", { class: "kv-label" }, "Fonte dei valori"), h("span", { class: "kv-value" }, sourceLabel)),
      h("div", { class: "kv" }, h("span", { class: "kv-label" }, "Base URL effettiva"), h("span", { class: "kv-value mono" }, settings.base_url || "—")),
      h("div", { class: "kv" }, h("span", { class: "kv-label" }, "Modello effettivo"), h("span", { class: "kv-value mono" }, settings.model || "—")),
      h("div", { class: "kv" }, h("span", { class: "kv-label" }, "Chiave API"), h("span", { class: "kv-value" }, settings.api_key_set ? "Impostata" : "Non impostata"))
    );
    card.appendChild(kv);

    if (envActive.length) {
      card.appendChild(h("div", { class: "banner banner-warn", style: { marginBottom: "16px" } },
        iconEl("info"),
        h("span", null,
          "Variabili d'ambiente rilevate: ",
          envActive.map(function (name, idx) {
            return [idx ? ", " : "", h("code", { class: "inline-code" }, name)];
          }),
          ". Vengono usate come fallback quando il campo non è salvato nel database.")
      ));
    }

    var baseInput = h("input", { class: "input", type: "url", id: "settings-base-url", placeholder: "https://api.openai.com/v1", value: settings.base_url || "", autocomplete: "off", spellcheck: "false" });
    var modelInput = h("input", { class: "input", type: "text", id: "settings-model", placeholder: "gpt-4o-mini", value: settings.model || "", autocomplete: "off", spellcheck: "false" });
    var keyInput = h("input", {
      class: "input", type: "password", id: "settings-api-key",
      placeholder: settings.api_key_set ? "•••••••• (già impostata)" : "non impostata",
      autocomplete: "new-password"
    });
    var removeCb = h("input", { type: "checkbox", id: "settings-remove-key" });
    removeCb.addEventListener("change", function () {
      keyInput.disabled = removeCb.checked;
      if (removeCb.checked) keyInput.value = "";
    });

    var formError = h("div", { class: "banner banner-error", role: "alert", hidden: true });
    var saveLabel = h("span", null, "Salva impostazioni");
    var saveBtn = h("button", { class: "btn btn-primary", type: "submit" }, iconEl("check"), saveLabel);

    var form = h("form", { class: "form-grid", id: "settings-form", novalidate: true },
      h("div", { class: "field" },
        h("label", { for: "settings-base-url" }, "Base URL"),
        baseInput,
        h("span", { class: "field-hint" }, "Endpoint compatibile OpenAI. Per Ollama locale: http://localhost:11434/v1")
      ),
      h("div", { class: "field" },
        h("label", { for: "settings-model" }, "Modello"),
        modelInput,
        h("span", { class: "field-hint" }, "Nome del modello da inviare al provider, es. gpt-4o-mini o llama3.1.")
      ),
      h("div", { class: "field" },
        h("label", { for: "settings-api-key" }, "Chiave API"),
        keyInput,
        h("span", { class: "field-hint" }, settings.api_key_set
          ? "Lascia vuoto per mantenere la chiave attuale. Spunta «Rimuovi chiave» per cancellarla."
          : "Non serve per Ollama locale. La chiave viene salvata solo nel database locale.")
      ),
      h("label", { class: "checkbox-field" },
        removeCb,
        h("span", { class: "checkbox-text" },
          "Rimuovi chiave",
          h("small", null, "Elimina la chiave API salvata nel database.")
        )
      ),
      formError,
      h("div", { class: "form-actions" },
        h("span", { class: "field-hint" }, "Le modifiche vengono applicate subito, senza riavviare."),
        saveBtn
      )
    );

    function showFormError(msg) {
      formError.textContent = "";
      if (msg) {
        formError.appendChild(iconEl("alert"));
        formError.appendChild(h("span", null, msg));
        formError.hidden = false;
      } else {
        formError.hidden = true;
      }
    }

    form.addEventListener("submit", async function (ev) {
      ev.preventDefault();
      showFormError(null);
      var baseUrl = baseInput.value.trim();
      var model = modelInput.value.trim();
      if (baseUrl && !/^https?:\/\//i.test(baseUrl)) {
        showFormError("La Base URL deve iniziare con http:// o https://.");
        baseInput.focus();
        return;
      }
      var payload = { base_url: baseUrl, model: model };
      if (removeCb.checked) payload.api_key = null;
      else if (keyInput.value.trim()) payload.api_key = keyInput.value.trim();
      else payload.api_key = "";
      saveBtn.disabled = true;
      saveLabel.textContent = "Salvataggio…";
      try {
        var res = await api("PUT", "/api/settings", payload);
        state.settings = res;
        await refreshHealth();
        toast("Impostazioni salvate");
        var y = window.scrollY;
        await handleRoute();
        window.scrollTo(0, y);
      } catch (err) {
        if (stale(token)) return;
        saveBtn.disabled = false;
        saveLabel.textContent = "Salva impostazioni";
        showFormError("Salvataggio non riuscito: " + humanError(err));
      }
    });
    card.appendChild(form);
    stack.appendChild(card);

    /* Help card */
    var help = h("section", { class: "card", "aria-labelledby": "help-title" },
      h("div", { class: "card-head" }, h("h2", { id: "help-title" }, "Come configurare")),
      h("div", { class: "help-grid" },
        h("div", { class: "recipe" },
          h("div", { class: "recipe-title" }, iconEl("zap"), "OpenAI (o compatibile)"),
          h("div", { class: "recipe-row" }, h("span", { class: "k" }, "Base URL"), h("code", { class: "inline-code" }, "https://api.openai.com/v1")),
          h("div", { class: "recipe-row" }, h("span", { class: "k" }, "Modello"), h("code", { class: "inline-code" }, "gpt-4o-mini")),
          h("div", { class: "recipe-row" }, h("span", { class: "k" }, "Chiave API"), h("span", null, "la tua chiave sk-… da platform.openai.com")),
          h("span", { class: "field-hint" }, "Funzionano anche OpenRouter, Groq, Together e qualsiasi endpoint /chat/completions compatibile.")
        ),
        h("div", { class: "recipe" },
          h("div", { class: "recipe-title" }, iconEl("zap"), "Ollama locale"),
          h("div", { class: "recipe-row" }, h("span", { class: "k" }, "Base URL"), h("code", { class: "inline-code" }, "http://localhost:11434/v1")),
          h("div", { class: "recipe-row" }, h("span", { class: "k" }, "Modello"), h("code", { class: "inline-code" }, "llama3.1")),
          h("div", { class: "recipe-row" }, h("span", { class: "k" }, "Chiave API"), h("span", null, "vuota (non serve)")),
          h("span", { class: "field-hint" }, "Scarica il modello con ", h("code", { class: "inline-code" }, "ollama pull llama3.1"), " e lascia Ollama in esecuzione.")
        )
      ),
      h("div", { class: "privacy-note" },
        iconEl("shield"),
        h("span", null, "La chiave API resta nel database SQLite locale e viene inviata solo alla Base URL configurata. L'API non la restituisce mai per intero.")
      )
    );
    stack.appendChild(help);

    /* Offline capabilities card */
    function capItem(text, kind) {
      return h("li", { class: kind }, iconEl(kind === "ok" ? "check" : kind === "ai" ? "sparkles" : "info"), h("span", null, text));
    }
    var offline = h("section", { class: "card", "aria-labelledby": "offline-title" },
      h("div", { class: "card-head" }, h("h2", { id: "offline-title" }, "Modalità offline")),
      h("div", { class: "caps-grid" },
        h("div", { class: "caps-col" },
          h("h3", { class: "ok" }, iconEl("check"), "Funziona senza AI"),
          h("ul", { class: "caps-list" },
            capItem("Piano da file Markdown (moduli e lezioni)", "ok"),
            capItem("Lezioni con contenuto template", "ok"),
            capItem("Tutor con citazioni dalle tue fonti (BM25)", "ok"),
            capItem("Progressi, ripassi programmati e streak", "ok"),
            capItem("Notebook: carica file o incolla testo", "ok")
          )
        ),
        h("div", { class: "caps-col" },
          h("h3", { class: "ai" }, iconEl("sparkles"), "Richiede un provider AI"),
          h("ul", { class: "caps-list" },
            capItem("Piano da obiettivo generato dall'AI (senza AI: template)", "ai"),
            capItem("Generazione delle lezioni con AI (senza AI: template)", "ai"),
            capItem("Chat AI del tutor (senza AI: risposte dalle fonti)", "ai"),
            capItem("Generazione dei quiz", "ai")
          )
        )
      )
    );
    stack.appendChild(offline);

    view.appendChild(stack);
  }

  /* ------------------------------------------------------------------ *
   * Boot
   * ------------------------------------------------------------------ */

  async function init() {
    initTheme();
    bindShell();
    await Promise.all([refreshHealth(), refreshPaths()]);
    window.addEventListener("hashchange", handleRoute);
    if (!location.hash) {
      try { history.replaceState(null, "", "#/"); } catch (e) { location.hash = "#/"; }
    }
    await handleRoute();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
