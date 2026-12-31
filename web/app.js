// Оболочка веб-версии: загружает Python (Pyodide) и игру, передаёт нажатия в game/web/app.py и показывает готовый HTML.
"use strict";
const HOME = "/home/pyodide";
const USER_DIR = HOME + "/.football_career_sim";   // сюда game/paths.py пишет сохранения и настройки; папка хранится в IndexedDB браузера
const APP_DIR = HOME + "/fcs";
const root = document.getElementById("app");
let py, app, FS;

function splash(text) {
  const el = document.getElementById("splash-text");
  if (el) el.textContent = text;
}

function toast(text) {
  const t = document.getElementById("toast");
  t.textContent = text; t.hidden = false;
  clearTimeout(toast.timer);
  toast.timer = setTimeout(() => { t.hidden = true; }, 4000);
}

// дать браузеру нарисовать индикатор загрузки до долгого расчёта (запасной таймер - для вкладки в фоне, где кадры не рисуются)
const nextFrame = () => new Promise(r => { requestAnimationFrame(() => setTimeout(r, 0)); setTimeout(r, 100); });

let saveSync = Promise.resolve();
function syncfs(populate) {
  saveSync = saveSync.then(() => new Promise((res) => FS.syncfs(populate, (err) => {
    if (err) console.warn("syncfs", err);
    res();
  })));
  return saveSync;
}

// значения всех полей текущего экрана: {имя: значение}
function collectForm() {
  const f = {};
  root.querySelectorAll("input[name]").forEach((el) => {
    if (el.type === "radio") { if (el.checked) f[el.name] = el.value; else if (!(el.name in f)) f[el.name] = ""; }
    else if (el.type !== "file") f[el.name] = el.value;
  });
  return f;
}

// На широком экране по умолчанию открываем только блоки с классом dopen.
const wide = matchMedia("(min-width: 1000px)");
function draw(html) {
  const view = root.querySelector("main")?.className;
  const folds = new Map(Array.from(root.querySelectorAll("details[data-fold]"), el => [el.dataset.fold, el.open]));
  root.innerHTML = html;
  const language = root.querySelector(".start-tools [data-act=lang]");
  if (language) document.documentElement.lang = language.textContent.trim().toLowerCase();
  if (wide.matches) root.querySelectorAll("details.dopen").forEach((el) => { el.open = true; });
  if (folds.size && root.querySelector("main")?.className === view) {
    root.querySelectorAll("details[data-fold]").forEach(el => {
      if (folds.has(el.dataset.fold)) el.open = folds.get(el.dataset.fold);
    });
  }
  if (root.querySelector("#ai-settings")) settingsFill();
}

// В одном отчёте может быть несколько сезонов. Вкладки переключаются независимо.
function selectReportTab(report, key) {
  const panels = report.querySelectorAll("[data-season-panel]");
  const panel = Array.from(panels).find(el => el.dataset.seasonPanel === key);
  if (!panel) return;
  panels.forEach(el => { el.hidden = el !== panel; });
  report.querySelectorAll(".report-tab").forEach(tab => {
    tab.setAttribute("aria-pressed", String(tab.dataset.seasonTab === key));
  });
  return panel;
}

function selectTournament(report, key) {
  report.querySelectorAll("[data-tournament]").forEach(button => {
    button.setAttribute("aria-pressed", String(button.dataset.tournament === key));
  });
  report.querySelectorAll("[data-tournament-panel]").forEach(panel => {
    panel.hidden = panel.dataset.tournamentPanel !== key;
  });
}

// --- дневник сезона: Python готовит задание (res.llm), нейросеть пишет, результат сохраняется в сезоне (story_save)
async function writeStory(job) {
  try {
    const r = await aiWrite(job.system, job.user, (n, total) => toast(app.tr("web.ai_retry").replace("{n}", n).replace("{t}", total)));
    await act("story_save", JSON.stringify({ key: job.key, text: r.text, provider: r.provider, model: r.model }));
  } catch (e) {
    console.error(e);
    await act("story_fail", JSON.stringify({ key: job.key, error: aiErrorText(e) }));
  }
}

// автодневник: после сезона, если нейросеть настроена и галочка включена, дневники пишутся по очереди в фоне
let autoRunning = false;
function redrawKeepScroll() {
  const y = window.scrollY;
  const tabs = Array.from(root.querySelectorAll("[data-season]"), report => ({
    tab: report.querySelector('.report-tab[aria-pressed="true"]')?.dataset.seasonTab,
    tournament: report.querySelector('[data-tournament][aria-pressed="true"]')?.dataset.tournament,
  }));
  draw(app.render());
  root.querySelectorAll("[data-season]").forEach((report, index) => {
    const saved = tabs[index];
    if (saved?.tab) selectReportTab(report, saved.tab);
    if (saved?.tournament) selectTournament(report, saved.tournament);
  });
  window.scrollTo(0, y);
}
async function runAuto() {
  const ai = aiCurrent();
  if (autoRunning || ai.provider === "off" || !ai.key || aiLoad().auto === false) { if (!autoRunning) app.auto_next_clear(); return; }
  autoRunning = true;
  try {
    for (;;) {
      const raw = app.auto_next();
      if (!raw) break;
      const job = JSON.parse(raw);
      toast(app.tr("web.diary_auto"));
      if (root.querySelector(".v-story")) redrawKeepScroll();
      try {
        const r = await aiWrite(job.system, job.user, (n, total) => toast(app.tr("web.ai_retry").replace("{n}", n).replace("{t}", total)));
        if (app.store_story(JSON.stringify({ key: job.key, text: r.text, provider: r.provider, model: r.model }))) redrawKeepScroll();
        syncfs(false);
      } catch (e) {
        console.error(e);
        if (app.auto_fail(job.key)) redrawKeepScroll();
        toast(app.tr("web.diary_failed") + ": " + aiErrorText(e));
        break;
      }
    }
  } finally { autoRunning = false; }
}

// --- настройки нейросети: значения из localStorage, ключ в Python не передаётся
let aiDraft = null;
function settingsFill() {
  aiDraft = aiLoad();
  const prov = root.querySelector("#ai-provider");
  prov.value = aiDraft.provider || "gemini";
  aiDraft._shown = prov.value;
  root.querySelector("#ai-auto").checked = aiDraft.auto !== false;
  settingsShow();
}
function settingsShow() {
  const p = root.querySelector("#ai-provider").value;
  root.querySelector("#ai-key").value = (aiDraft.key || {})[p] || "";
  root.querySelector("#ai-model").value = (aiDraft.model || {})[p] || AI_DEFAULT_MODEL[p] || "";
  const off = p === "off";
  root.querySelector("#ai-key").disabled = off; root.querySelector("#ai-model").disabled = off;
}
function settingsShowSwitch() {
  const sel = root.querySelector("#ai-provider"), now = sel.value;
  sel.value = aiDraft._shown || aiDraft.provider || "gemini"; settingsTake();
  sel.value = now; aiDraft._shown = now; settingsShow();
}
function settingsTake() {
  const p = root.querySelector("#ai-provider").value;
  if (p !== "off") {
    aiDraft.key = aiDraft.key || {}; aiDraft.model = aiDraft.model || {};
    aiDraft.key[p] = root.querySelector("#ai-key").value.trim();
    aiDraft.model[p] = root.querySelector("#ai-model").value.trim();
  }
}
async function settingsModels() {
  settingsTake();
  const p = root.querySelector("#ai-provider").value, key = (aiDraft.key || {})[p];
  if (p === "off" || !key) { toast(app.tr("web.ai_need")); return; }
  document.getElementById("busy").hidden = false;
  try {
    const list = await aiModels(p, key);
    root.querySelector("#ai-models").innerHTML = list.map((m) => `<option value="${m}">`).join("");
    toast(list.length ? list.slice(0, 12).join(", ") + (list.length > 12 ? " …" : "") : "—");
  } catch (e) { toast(String(e.message || e)); }
  finally { document.getElementById("busy").hidden = true; }
}

async function act(name, arg, busy) {
  const keep = window.scrollY;
  if (busy) { document.getElementById("busy").hidden = false; await nextFrame(); }
  try {
    const res = JSON.parse(app.act(name, arg || "", JSON.stringify(collectForm())));
    draw(res.html);
    window.scrollTo(0, res.scroll === "top" ? 0 : keep);
    if (res.focus) root.querySelector(`input[name="${res.focus}"]`)?.focus();
    if (res.toast) toast(res.toast);
    if (res.download) download(res.download);
    if (res.llm) writeStory(res.llm);
    if (res.auto) runAuto();
  } catch (e) {
    console.error(e); toast(String(e));
  } finally {
    document.getElementById("busy").hidden = true;
  }
  syncfs(false);
}

function partial(name) {
  const res = JSON.parse(app.partial(name, JSON.stringify(collectForm())));
  for (const [sel, html] of Object.entries(res.html || {})) {
    const el = root.querySelector(sel); if (el) el.innerHTML = html;
  }
  for (const [k, v] of Object.entries(res.set || {})) {
    const el = root.querySelector(`input[name="${k}"]`);
    if (el) { el.value = v; updateNameValidity(el); }
  }
  if (name === "random_name") updateProfileName();
  if (res.save) syncfs(false);
}

function updateProfileName() {
  const preview = root.querySelector("[data-full-name]");
  if (!preview) return;
  if (root.querySelector(".a-name input[aria-invalid]") && !root.querySelector('.a-name input[aria-invalid=true]'))
    document.getElementById("toast").hidden = true;
  const first = root.querySelector("input[name=first]").value.trim();
  const last = root.querySelector("input[name=last]").value.trim();
  preview.textContent = app.report_name((first + " " + last).trim()) || preview.dataset.empty;
  preview.title = preview.textContent;
  const shirt = root.querySelector("[data-surname]");
  if (shirt) shirt.textContent = app.report_name(last);
}

async function download(d) {
  const file = new File([d.text], d.name, { type: d.mime });
  // на телефоне удобнее системное меню «Поделиться» (сохранить в «Файлы», отправить в мессенджер), на компьютере - обычное скачивание
  if (navigator.canShare && navigator.canShare({ files: [file] }) && matchMedia("(pointer: coarse)").matches) {
    try { await navigator.share({ files: [file], title: d.name }); return; }
    catch (e) { if (e.name === "AbortError") return; }
  }
  const a = document.createElement("a");
  a.href = URL.createObjectURL(file); a.download = d.name;
  document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 10000);
}

// --- события
root.addEventListener("click", (e) => {
  const picker = e.target.closest("[data-picker]");
  if (picker) {
    const dialog = root.querySelector("#" + picker.dataset.picker + "-picker");
    const search = dialog.querySelector("input[type=search]");
    if (search) {
      search.value = "";
      search.dispatchEvent(new Event("input", { bubbles: true }));
    }
    dialog.showModal();
    dialog.querySelector("input:checked")?.closest("label").scrollIntoView({ block: "nearest" });
    return;
  }
  const dialog = e.target.closest(".v-start dialog");
  if (dialog) {
    if (e.target.closest("[data-dismiss]") || e.target.matches("input[type=radio]")) dialog.close();
    else if (e.target === dialog) {
      const r = dialog.getBoundingClientRect();
      if (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom) dialog.close();
    }
    return;
  }
  const round = e.target.closest("[data-round]");
  if (round) {
    const picker = round.closest(".ko-picker");
    const tree = picker.nextElementSibling;
    const selected = Number(round.dataset.round);
    for (const button of picker.children) button.setAttribute("aria-pressed", String(button === round));
    tree.classList.toggle("single", selected !== 0);
    Array.from(tree.children).forEach((column, i) => { column.hidden = selected !== 0 && selected !== i + 1; });
    tree.scrollTo(0, 0);
    return;
  }
  const tournament = e.target.closest("[data-tournament]");
  if (tournament) {
    selectTournament(tournament.closest("[data-season]"), tournament.dataset.tournament);
    return;
  }
  const tab = e.target.closest("[data-season-tab]");
  if (tab) {
    const report = tab.closest("[data-season]");
    const panel = selectReportTab(report, tab.dataset.seasonTab);
    if (!panel) return;
    const votes = tab.hasAttribute("data-show-votes") && panel.querySelector("[data-votes]");
    if (votes) {
      votes.open = true;
      votes.querySelector("summary").focus({ preventScroll: true });
      votes.scrollIntoView({ block: "start" });
    } else if (!tab.classList.contains("report-tab")) {
      const selected = report.querySelector('.report-tab[aria-pressed="true"]');
      selected.focus({ preventScroll: true });
      if (selected.getBoundingClientRect().top < root.querySelector(".topbar").offsetHeight)
        report.querySelector(".report-nav").scrollIntoView({ block: "start" });
    }
    return;
  }
  const j = e.target.closest("[data-js]");
  if (j) {
    e.preventDefault();
    if (j.dataset.js === "ai-models") settingsModels();
    if (j.dataset.js === "ai-save") {
      settingsTake(); aiDraft.provider = root.querySelector("#ai-provider").value;
      aiDraft.auto = root.querySelector("#ai-auto").checked;
      delete aiDraft._shown; aiSave(aiDraft); toast(app.tr("web.ai_saved")); act("settings_back");
    }
    return;
  }
  const p = e.target.closest("button[data-partial]");
  if (p) { e.preventDefault(); partial(p.dataset.partial); return; }
  const b = e.target.closest("[data-act]");
  if (b) { e.preventDefault(); act(b.dataset.act, b.dataset.arg, b.hasAttribute("data-busy")); }
});
root.addEventListener("change", (e) => {
  const el = e.target;
  if (el.id === "ai-provider") { const prev = aiDraft._shown; settingsShowSwitch(prev); return; }
  if (el.matches("input[data-partial]")) partial(el.dataset.partial);
  // списки (схема, ротация, игрок на позиции) и галочки: действие с выбранным значением
  if (el.dataset.onchange) act(el.dataset.onchange, el.type === "checkbox" ? (el.checked ? "1" : "0") : el.value);
  if (el.matches("input[data-import]") && el.files[0]) {
    el.files[0].text().then((text) => act("import_save", text));
  }
});
function updateNameValidity(el) {
  if (el.matches(".a-name input[aria-invalid]")) el.setAttribute("aria-invalid", String(Boolean(app.name_error(el.value))));
}
root.addEventListener("input", (e) => {
  const el = e.target;
  updateNameValidity(el);
  if (el.matches(".a-name input")) updateProfileName();
  if (el.dataset.live) { const t = root.querySelector(el.dataset.live); if (t) t.textContent = el.value; }
  if (el.dataset.filter) {
    const q = el.value.trim().toLowerCase();
    root.querySelectorAll(el.dataset.filter + " [data-search]").forEach((it) => { it.hidden = !!q && !it.dataset.search.includes(q); });
  }
});

// --- запуск
async function main() {
  if ("serviceWorker" in navigator && location.protocol !== "file:") {
    navigator.serviceWorker.register("sw.js").catch((e) => console.warn("sw", e));
  }
  if (navigator.storage && navigator.storage.persist) navigator.storage.persist().catch(() => {});
  splash("Python…");
  py = await loadPyodide({ indexURL: window.PYODIDE_URL });
  FS = py.FS;
  splash("SQLite…");
  await py.loadPackage("sqlite3");
  splash("Game…");
  const zip = await fetch("game.zip?v=" + window.BUILD).then((r) => { if (!r.ok) throw new Error("game.zip " + r.status); return r.arrayBuffer(); });
  py.unpackArchive(zip, "zip", { extractDir: APP_DIR });
  FS.mkdirTree(USER_DIR);
  FS.mount(FS.filesystems.IDBFS, {}, USER_DIR);
  await syncfs(true);
  py.runPython(`import sys; sys.path.insert(0, "${APP_DIR}")\nfrom game.web.app import WebApp\nweb_app = WebApp()`);
  app = py.globals.get("web_app");
  document.documentElement.lang = py.runPython("from game import i18n; i18n.LANG");
  draw(app.render());
}

main().catch((e) => {
  console.error(e);
  splash("Ошибка загрузки / Load error: " + e.message);
});
