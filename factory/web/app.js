"use strict";
// The key arrives after # so it is never sent in a request line; it is kept for the next visit.
if (location.hash.length > 10) {
  localStorage.setItem("key", location.hash.slice(1));
  history.replaceState(null, "", "/");
}

const TABS = [
  { key: "work", title: "Công việc", icon: "inbox" },
  { key: "knowledge", title: "Hiểu biết", icon: "book-open" },
  { key: "setup", title: "Kết nối", icon: "plug" },
  { key: "activity", title: "Nhật ký", icon: "history" },
];

// One colour for one meaning, everywhere on the page. Whole class names, so Tailwind finds them.
const TONES = {
  need: { text: "text-need", soft: "bg-need-soft", box: "border-need-line bg-need-soft", dot: "bg-need" },
  ask: { text: "text-ask", soft: "bg-ask-soft", box: "border-ask-line bg-ask-soft", dot: "bg-ask" },
  work: { text: "text-work", soft: "bg-work-soft", box: "border-work-line bg-work-soft", dot: "bg-work" },
  wait: { text: "text-wait", soft: "bg-wait-soft", box: "border-wait-line bg-wait-soft", dot: "bg-wait" },
  done: { text: "text-done", soft: "bg-done-soft", box: "border-done-line bg-done-soft", dot: "bg-done" },
};
const NOW = {
  approve: { tone: "need", icon: "hand", text: "Chờ bạn đồng ý" },
  stopped: { tone: "need", icon: "circle-alert", text: "Bị dừng giữa chừng" },
  review: { tone: "ask", icon: "file-text", text: "Có kết quả" },
  question: { tone: "ask", icon: "circle-help", text: "Có câu hỏi" },
  doing: { tone: "work", icon: "loader-circle", text: "Đang làm" },
  todo: { tone: "wait", icon: "clock", text: "Chưa giao" },
  done: { tone: "done", icon: "circle-check", text: "Đã xong" },
};
const GROUPS = [
  { key: "needs", title: "Cần bạn", tone: "need", has: ["approve", "stopped", "review"] },
  { key: "doing", title: "Đang làm", tone: "work", has: ["doing"] },
  { key: "todo", title: "Chưa giao", tone: "wait", has: ["todo"] },
  { key: "done", title: "Đã xong", tone: "done", has: ["done"] },
];
const NEEDS = GROUPS[0].has;

// A picture for each kind of work, so a long list can be scanned. The first match wins.
const PICTURES = [
  ["📁", "thư mục|tài liệu|file|hồ sơ"], ["📄", "báo giá|hợp đồng|đề xuất"], ["✉️", "thư|email|mail|gmail"],
  ["🧾", "hóa đơn|chi phí|thanh toán|kế toán|công nợ"], ["📅", "lịch|hẹn|họp"], ["📊", "báo cáo|số liệu|thống kê|phân tích"],
  ["📣", "quảng cáo|facebook|chiến dịch"], ["📞", "gọi|điện thoại"], ["📋", "danh sách|câu hỏi|liệt kê|kế hoạch"],
  ["🔎", "tìm|nghiên cứu|so sánh|tra cứu"], ["🌐", "dịch|website"], ["💻", "phần mềm|code|lỗi"], ["✍️", "viết|soạn|bài"],
].map(([emoji, words]) => [emoji, new RegExp(`(?<!\\p{L})(${words})(?!\\p{L})`, "iu")]);
const picture = (text) => (PICTURES.find(([, words]) => words.test(text)) || ["📌"])[0];

const drafts = {}; // what the owner is typing, kept while the page refreshes
const pages = {}; // slower pages, once loaded
let tab = "work", phone = "list", chosen = null, filter = "", data = null, shown = "", entered = "", allDone = false, busy = false;

/* ---- Small tools ---- */

function h(tag, props, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(props || {})) {
    if (value === undefined || value === false || value === null) continue;
    if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
    else if (key in node && key !== "list") node[key] = value;
    else node.setAttribute(key, value === true ? "" : value);
  }
  node.append(...children.flat(Infinity).filter((one) => one !== null && one !== undefined && one !== false));
  return node;
}

function icon(name, size = "size-5") {
  const node = document.getElementById("icons").content.getElementById("i-" + name).cloneNode(true);
  node.removeAttribute("id");
  node.setAttribute("class", `${size} shrink-0${name === "loader-circle" ? " animate-spin [animation-duration:2.5s]" : ""}`);
  return node;
}

async function call(path, body) {
  let answer;
  try {
    answer = await fetch("/api/" + path, {
      method: body ? "POST" : "GET",
      headers: { "X-Key": localStorage.getItem("key") || "" },
      body: body && JSON.stringify(body),
    });
  } catch {
    throw new Error("Sổ việc đã tắt. Hãy mở lại bằng biểu tượng Trợ lý.");
  }
  const result = await answer.json();
  if (!answer.ok) throw new Error(result.error);
  return result;
}

function toast(text, tone = "done") {
  if (!text) return;
  const box = h("div", { className: `pointer-events-auto flex max-w-xl animate-enter items-start gap-3 rounded-xl border bg-surface px-4 py-3 text-sm shadow-lg ${TONES[tone].box}` },
    h("span", { className: TONES[tone].text }, tone === "done" ? icon("circle-check") : icon("circle-alert")), h("span", {}, text),
    h("button", { className: "-mr-1 text-soft hover:text-text", ariaLabel: "Đóng", onclick: () => box.remove() }, icon("x", "size-4")));
  document.getElementById("toasts").append(box);
  setTimeout(() => box.remove(), tone === "done" ? 5000 : 12000);
}

function problem(text) {
  const box = document.getElementById("problem");
  if (box.dataset.text === (text || "")) return;
  box.dataset.text = text || "";
  box.hidden = !text;
  box.replaceChildren(...(text ? [icon("circle-alert"), text] : []));
}

/** Asks in the middle of the page; resolves to true only when the owner presses the named button. */
function ask({ emoji, title, body, yes, danger }) {
  const box = document.getElementById("dialog");
  return new Promise((resolve) => {
    box.onclose = () => resolve(box.returnValue === "yes");
    box.returnValue = "";
    box.replaceChildren(
      h("p", { className: "text-3xl", ariaHidden: "true" }, emoji),
      h("h2", { className: "mt-3 text-lg font-semibold leading-snug" }, title),
      h("div", { className: "mt-2 space-y-3 text-soft" }, body),
      h("div", { className: "mt-6 flex justify-end gap-2" }, button(yes ? "Thôi" : "Đã hiểu", () => box.close(), yes ? "plain" : "main"),
        yes ? button(yes, () => box.close("yes"), danger ? "danger" : "main") : null));
    box.showModal();
  });
}

async function act(path, body = {}, said = "") {
  if (busy) return null;
  busy = true;
  render(true);
  try {
    const result = await call(path, body);
    if (result.warning) toast(result.warning, "need");
    else toast(result.message || said);
    return result;
  } catch (error) {
    toast(error.message, "need");
    return null;
  } finally {
    busy = false;
    await refresh(true);
  }
}

const LOOKS = {
  main: "bg-brand text-on-brand hover:bg-brand-hover shadow-sm",
  line: "border border-edge bg-surface text-text hover:bg-subtle",
  plain: "text-soft hover:bg-wait-soft hover:text-text",
  danger: "bg-need text-surface hover:opacity-90",
};
function button(text, run, look = "line", picture_ = null, more = "") {
  return h("button", { type: "button", disabled: busy, onclick: run, className: `inline-flex min-h-10 items-center justify-center gap-2 rounded-lg px-4 py-2 text-sm font-semibold transition-colors ${LOOKS[look]} ${more}` }, picture_, text);
}

const day = (text) => (text ? text.slice(0, 10).split("-").reverse().join("/") : "");
const moment = (text) => (text ? `${text.slice(11, 16)}, ${day(text)}` : "");
const later = (days) => { const date = new Date(); date.setDate(date.getDate() + days); return new Date(date - date.getTimezoneOffset() * 60000).toISOString().slice(0, 10); };
function ago(text) {
  const minutes = Math.floor((Date.now() - new Date(text)) / 60000);
  if (minutes < 1) return "vừa xong";
  if (minutes < 60) return `${minutes} phút trước`;
  if (minutes < 1440 && text.slice(0, 10) === later(0)) return `${Math.floor(minutes / 60)} giờ trước`;
  return text.slice(0, 10) === later(-1) ? `hôm qua, ${text.slice(11, 16)}` : day(text);
}
function due(task) {
  if (!task.due || task.situation === "done") return null;
  const late = task.due < later(0), today = task.due === later(0);
  const said = late ? `Quá hạn ${day(task.due).slice(0, 5)}` : today ? "Hạn hôm nay" : task.due === later(1) ? "Hạn ngày mai" : `Hạn ${day(task.due).slice(0, 5)}`;
  return h("span", { className: `inline-flex items-center gap-1.5 ${late || today ? "font-medium text-need" : ""}` }, icon("calendar", "size-3.5"), said);
}

function field(key, { send, ...props }) {
  return h("textarea", { ...props, id: key, value: drafts[key] || "", oninput: (event) => { drafts[key] = event.target.value; },
    onkeydown: (event) => { if (event.key === "Enter" && (event.ctrlKey || event.metaKey)) { event.preventDefault(); send(); } } });
}

/* ---- The assistant's results: Markdown to elements. Text is never treated as HTML, links stay text. ---- */

function inline(text) {
  return text.split(/(\*\*[^*]+\*\*|\*[^*\s][^*]*\*|`[^`]+`)/).filter(Boolean).map((part) =>
    part.length > 4 && part.startsWith("**") && part.endsWith("**") ? h("strong", {}, part.slice(2, -2))
      : part.length > 2 && part.startsWith("*") && part.endsWith("*") ? h("em", {}, part.slice(1, -1))
      : part.length > 2 && part.startsWith("`") && part.endsWith("`") ? h("code", {}, part.slice(1, -1)) : part);
}

function lines(text) {
  return text.split("\n").flatMap((line, index) => (index ? [h("br"), ...inline(line)] : inline(line)));
}

function blocks(source) {
  const rows = source.replace(/\r/g, "").split("\n");
  const out = [];
  const take = (test) => { const got = []; while (rows.length && test(rows[0])) got.push(rows.shift()); return got; };
  const cells = (row) => row.trim().replace(/^\||\|$/g, "").split("|").map((one) => one.trim());
  while (rows.length) {
    const row = rows[0];
    let match;
    if (!row.trim() || /^\s*([-*_])\1{2,}\s*$/.test(row)) rows.shift();
    else if ((match = row.match(/^(#+)\s+(.*)/))) { rows.shift(); out.push(h(match[1].length < 3 ? "h3" : "h4", {}, inline(match[2]))); }
    else if (row.startsWith("```")) { rows.shift(); out.push(h("pre", {}, take((one) => !one.startsWith("```")).join("\n"))); rows.shift(); }
    else if (row.startsWith(">")) out.push(h("blockquote", {}, blocks(take((one) => one.startsWith(">")).map((one) => one.replace(/^>\s?/, "")).join("\n"))));
    else if (row.trim().startsWith("|") && /^\s*\|?[\s:|-]+$/.test(rows[1] || "")) {
      const [head, , ...body] = take((one) => one.trim().startsWith("|"));
      out.push(h("div", { className: "overflow-x-auto" }, h("table", {}, h("thead", {}, h("tr", {}, cells(head).map((one) => h("th", {}, inline(one))))),
        h("tbody", {}, body.map((one) => h("tr", {}, cells(one).map((cell) => h("td", {}, inline(cell)))))))));
    } else if (/^\s*([-*]|\d+[.)])\s+/.test(row)) {
      const numbered = /^\s*\d/.test(row);
      const items = take((one) => /^\s*([-*]|\d+[.)])\s+/.test(one) && /^\s*\d/.test(one) === numbered);
      out.push(h(numbered ? "ol" : "ul", numbered ? { start: parseInt(row, 10) } : {}, items.map((one) => h("li", {}, inline(one.replace(/^\s*([-*]|\d+[.)])\s+/, ""))))));
    } else {
      const first = rows.shift();
      out.push(h("p", {}, lines([first, ...take((one) => one.trim() && !/^(#+\s|```|>|\s*\||\s*([-*]|\d+[.)])\s)/.test(one))].join("\n"))));
    }
  }
  return out;
}

const written = (text) => h("div", { className: "written" }, blocks(text));

/** The result, and apart from it the questions the assistant left for the owner. */
function split(task) {
  const found = task.result.match(/^#+[ \t]*Cần bạn trả lời[^\n]*\n?/m);
  if (!found) return { result: task.result, questions: "" };
  const rest = task.result.slice(found.index + found[0].length), next = rest.search(/^#{1,2}\s/m);
  return { result: task.result.slice(0, found.index) + (next < 0 ? "" : rest.slice(next)), questions: next < 0 ? rest : rest.slice(0, next) };
}
const now = (task) => NOW[task.situation === "review" && split(task).questions.trim() ? "question" : task.situation];

/* ---- The frame: where the owner is, and whether sending is allowed ---- */

function side() {
  const needs = data.tasks.filter((one) => NEEDS.includes(one.situation)).length;
  document.title = needs ? `(${needs}) Sổ việc` : "Sổ việc";
  const item = "relative flex flex-1 flex-col items-center justify-center gap-1 px-0.5 py-2.5 text-[11px] font-medium transition-colors md:w-full md:flex-none md:rounded-xl md:px-2 xl:flex-row xl:justify-start xl:gap-3 xl:px-3 xl:text-sm";
  document.getElementById("side").replaceChildren(
    h("div", { className: "hidden items-center gap-3 px-5 pt-6 pb-7 md:flex md:justify-center xl:justify-start" },
      h("img", { src: "/icon.svg", alt: "", className: "size-9 rounded-[10px] ring-1 ring-white/15" }),
      h("div", { className: "hidden min-w-0 xl:block" }, h("p", { className: "font-semibold leading-tight text-white" }, "Sổ việc"), h("p", { className: "truncate text-xs" }, data.name ? `của ${data.name}` : "Trợ lý của bạn"))),
    h("nav", { className: "flex flex-1 md:flex-col md:gap-1 md:px-2 xl:px-3", ariaLabel: "Các trang" },
      TABS.map((one) => h("button", { type: "button", "aria-current": one.key === tab ? "page" : undefined, onclick: () => open(one.key),
        className: `${item} ${one.key === tab ? "bg-side-on text-white" : "hover:bg-side-hover hover:text-white"}` },
        icon(one.icon), h("span", {}, one.title),
        one.key === "work" && needs ? h("span", { className: "absolute top-1.5 left-1/2 ml-2 min-w-5 rounded-full bg-[#f0c06d] px-1.5 text-center text-xs font-bold text-[#2e230f] xl:static xl:ml-auto", ariaLabel: `${needs} việc cần bạn` }, String(needs)) : null)),
      h("button", { type: "button", onclick: () => act("chat", {}, "Đã mở cửa sổ trò chuyện."), className: `${item} hover:bg-side-hover hover:text-white` }, icon("message-circle"), h("span", {}, "Trò chuyện")),
      h("button", { type: "button", onclick: sending, className: `${item} hover:bg-side-hover hover:text-white md:hidden` }, h("span", { className: data.sending ? "text-[#f0c06d]" : "text-[#88d3a2]" }, data.sending ? icon("send") : icon("shield-check")), h("span", {}, data.sending ? "Được gửi" : "Chỉ đọc"))),
    h("div", { className: "hidden p-2 md:block xl:p-3" },
      h("button", { type: "button", onclick: sending, className: "flex w-full flex-col items-center gap-1 rounded-xl bg-side-hover p-2.5 text-center text-[11px] transition-colors hover:bg-side-on xl:flex-row xl:gap-3 xl:p-3 xl:text-left xl:text-xs" },
        h("span", { className: data.sending ? "text-[#f0c06d]" : "text-[#88d3a2]" }, data.sending ? icon("send") : icon("shield-check")),
        h("span", {}, h("span", { className: "block font-semibold text-white xl:text-sm" }, data.sending ? "Được phép gửi" : "Chỉ đọc và soạn"),
          h("span", { className: "hidden xl:block" }, data.sending ? "Luôn hỏi bạn trước khi gửi" : "Chưa gửi được gì")))));
}

async function sending() {
  const command = h("code", { className: "rounded-md bg-wait-soft px-2 py-1 font-mono text-sm whitespace-nowrap text-text" }, "kill-switch.cmd --off");
  if (!data.sending) return ask({ emoji: "🔒", title: "Trợ lý đang chỉ đọc và soạn", body: [
    h("p", {}, "Nó chưa gửi thư hay thay đổi được gì trong các dịch vụ của bạn."), h("p", {}, "Để cho phép, bạn tự chạy lệnh này trong terminal: ", command),
    h("p", {}, "Trang này không làm thay được, để không chương trình nào khác bật giúp bạn.")] });
  if (await ask({ emoji: "✋", title: "Dừng mọi thao tác gửi?", yes: "Dừng gửi", danger: true, body: [
    h("p", {}, "Trợ lý vẫn đọc và soạn được, nhưng không gửi hay thay đổi được gì."), h("p", {}, "Muốn cho phép lại, bạn chạy ", command, " trong terminal.")] })) await act("sending-off", {}, "Đã dừng mọi thao tác gửi.");
}

/* ---- Work: the list ---- */

function greeting() {
  const hour = new Date().getHours();
  const [emoji, words] = hour < 11 ? ["☀️", "Chào buổi sáng"] : hour < 14 ? ["🌤️", "Chào buổi trưa"] : hour < 18 ? ["⛅", "Chào buổi chiều"] : ["🌙", "Chào buổi tối"];
  const date = new Date().toLocaleDateString("vi-VN", { weekday: "long", day: "numeric", month: "long" });
  return h("header", {}, h("h1", { className: "text-xl font-semibold tracking-tight" }, `${words}${data.name ? `, ${data.name}` : ""} `, h("span", { ariaHidden: "true" }, emoji)),
    h("p", { className: "text-sm text-soft" }, date));
}

function counts() {
  return h("div", { className: "grid grid-cols-4 gap-1.5", role: "group", ariaLabel: "Lọc theo tình trạng" }, GROUPS.map((group) => {
    const count = data.tasks.filter((one) => group.has.includes(one.situation)).length, on = filter === group.key;
    return h("button", { type: "button", id: "count-" + group.key, "aria-pressed": String(on), onclick: () => { filter = on ? "" : group.key; render(true); },
      className: `rounded-xl border py-2.5 pr-1 pl-2.5 text-left transition-colors ${on ? `${TONES[group.tone].box} ${TONES[group.tone].text}` : "border-line bg-surface hover:border-edge"}` },
      h("span", { className: `block text-xl font-semibold leading-tight tabular-nums ${count ? TONES[group.tone].text : "text-soft"}` }, String(count)),
      h("span", { className: "block text-[11px] font-medium whitespace-nowrap" }, group.title));
  }));
}

function row(task) {
  const state = now(task), on = task.id === chosen;
  return h("li", {}, h("button", { type: "button", id: "task-" + task.id, "aria-current": String(on), onclick: () => { chosen = task.id; phone = "detail"; render(true); },
    className: `flex w-full items-start gap-3 rounded-xl border p-3 text-left transition-colors ${on ? "border-brand-ink bg-surface shadow-sm" : "border-transparent hover:border-line hover:bg-surface"}` },
    h("span", { className: `grid size-10 shrink-0 place-items-center rounded-lg text-lg ${TONES[state.tone].soft}`, ariaHidden: "true" }, picture(task.title)),
    h("span", { className: "min-w-0 flex-1" },
      h("span", { className: `line-clamp-2 text-sm text-pretty leading-snug font-medium [overflow-wrap:anywhere] ${task.situation === "done" ? "text-soft" : ""}` }, task.title),
      h("span", { className: "mt-1.5 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-soft" },
        h("span", { className: `inline-flex items-center gap-1.5 font-medium ${TONES[state.tone].text}` }, icon(state.icon, "size-3.5"), state.text),
        due(task) || h("span", {}, ago(task.updated))))));
}

function list() {
  const groups = GROUPS.filter((one) => !filter || one.key === filter).map((group) => {
    const all = data.tasks.filter((one) => group.has.includes(one.situation));
    if (group.key === "todo") all.sort((a, b) => ((a.due || "9") < (b.due || "9") ? -1 : 1));
    if (group.key === "needs") all.sort((a, b) => NEEDS.indexOf(a.situation) - NEEDS.indexOf(b.situation));
    const visible = group.key === "done" && !filter && !allDone ? all.slice(0, 5) : all;
    if (!all.length) return filter ? h("p", { className: "px-3 py-8 text-center text-sm text-soft" }, `Không có việc nào trong nhóm “${group.title}”.`) : null;
    return h("section", {}, h("h2", { className: "mb-1.5 flex items-center gap-2 px-1 text-sm font-semibold" }, h("span", { className: `size-2 rounded-full ${TONES[group.tone].dot}` }), group.title),
      h("ul", { className: "space-y-1" }, visible.map(row)),
      visible.length < all.length ? button(`Xem cả ${all.length} việc`, () => { allDone = true; render(true); }, "plain", null, "mt-1 w-full") : null);
  });
  return h("div", { "data-scroll": "list", className: `h-full overflow-y-auto px-4 py-5 md:border-r md:border-line md:px-5 md:py-6 ${phone === "list" ? "" : "hidden md:block"}` },
    h("div", { className: "space-y-5" }, greeting(), button("Giao việc mới", () => { chosen = ""; phone = "detail"; render(true); document.getElementById("new").focus(); }, "main", icon("plus", "size-4"), "w-full"), counts(), groups));
}

/* ---- Work: giving a task ---- */

const EXAMPLES = ["Tóm tắt các thư quan trọng trong tuần này", "Soạn thư trả lời một khách hàng", "Lập danh sách việc cần làm từ một tài liệu"];

function compose() {
  const send = async (start) => {
    const result = await act("tasks", { request: drafts.new || "", due: drafts.due || "", start }, start ? "Đã giao cho Trợ lý." : "Đã ghi lại để giao sau.");
    if (!result) return;
    drafts.new = drafts.due = "";
    chosen = result.id;
    render(true);
  };
  const pick = (value) => { drafts.due = drafts.due === value ? "" : value; render(true); };
  const chip = (text, value) => h("button", { type: "button", "aria-pressed": String(drafts.due === value), onclick: () => pick(value),
    className: `min-h-9 rounded-full border px-3.5 text-sm font-medium transition-colors ${drafts.due === value ? "border-brand-ink bg-brand-soft text-brand-ink" : "border-line text-soft hover:border-edge hover:text-text"}` }, text);
  const ideas = data.ideas.length ? data.ideas : EXAMPLES;
  return h("div", { className: "mx-auto max-w-3xl space-y-8 px-5 py-8 md:px-10 md:py-12" },
    h("header", {}, h("h2", { className: "text-2xl font-semibold tracking-tight text-balance md:text-3xl" }, "Bạn muốn giao việc gì?"),
      h("p", { className: "mt-2 max-w-prose text-soft" }, "Viết như khi nhờ một đồng nghiệp. Mỗi việc chạy riêng, nên bạn giao được nhiều việc cùng lúc.")),
    h("div", { className: "rounded-2xl border border-edge bg-surface shadow-sm focus-within:border-brand-ink" },
      field("new", { placeholder: "Ví dụ: Soạn thư báo giá cho khách, so sánh hai gói trong một bảng", ariaLabel: "Việc mới", send: () => send(true), className: "block min-h-36 w-full resize-y rounded-t-2xl bg-transparent px-5 py-4 text-base outline-none" }),
      h("div", { className: "flex flex-wrap items-center gap-2 border-t border-line px-4 py-3" },
        h("span", { className: "mr-1 inline-flex items-center gap-2 text-sm text-soft" }, icon("calendar", "size-4"), "Hạn"),
        chip("Hôm nay", later(0)), chip("Ngày mai", later(1)), chip("Một tuần", later(7)),
        h("input", { type: "date", id: "due", ariaLabel: "Chọn ngày hạn", min: later(0), value: drafts.due || "", onchange: (event) => { drafts.due = event.target.value; render(true); }, className: "min-h-9 rounded-full border border-line bg-transparent px-3 text-sm text-soft" }),
        h("div", { className: "ml-auto flex gap-2 max-sm:w-full max-sm:justify-end" }, button("Để sau", () => send(false), "plain"), button("Giao việc", () => send(true), "main", icon("send", "size-4"))))),
    data.known ? null : h("section", { className: "flex flex-wrap items-center gap-4 rounded-2xl border border-ask-line bg-ask-soft p-5" }, h("span", { className: "text-2xl", ariaHidden: "true" }, "🧭"),
      h("div", { className: "min-w-52 flex-1" }, h("h3", { className: "font-semibold" }, "Trợ lý chưa biết công việc của bạn"), h("p", { className: "text-sm text-soft" }, "Trả lời vài câu trước, kết quả sẽ sát với việc của bạn hơn.")),
      button("Tiếp tục cài đặt", () => act("chat", {}, "Đã mở cửa sổ trò chuyện."))),
    h("section", {}, h("h3", { className: "mb-3 text-sm font-semibold" }, data.ideas.length ? "Việc bạn hay làm" : "Vài việc để bắt đầu"),
      h("ul", { className: "grid gap-2 sm:grid-cols-2" }, ideas.map((idea) => h("li", {}, h("button", { type: "button", onclick: () => { drafts.new = idea; render(true); document.getElementById("new").focus(); },
        className: "flex h-full w-full items-start gap-3 rounded-xl border border-line bg-surface p-3.5 text-left text-sm font-medium transition-colors hover:border-edge hover:bg-subtle" }, h("span", { className: "text-lg leading-tight", ariaHidden: "true" }, picture(idea)), idea))))));
}

/* ---- Work: one task ---- */

function card(title, picture_, children, tool = null, look = "border-line bg-surface") {
  return h("section", { className: `rounded-2xl border ${look}` }, h("header", { className: "flex min-h-13 items-center gap-2.5 px-5 pt-3" }, picture_, h("h3", { className: "font-semibold" }, title), tool ? h("div", { className: "ml-auto" }, tool) : null),
    h("div", { className: "px-5 pt-2 pb-5" }, children));
}

function detail(task) {
  const go = (what, body, said) => act(`tasks/${task.id}/${what}`, body, said);
  const state = now(task), tone = TONES[state.tone], key = "reply-" + task.id, { result, questions } = split(task);
  const reply = async () => { if (await go("tell", { text: drafts[key] || "" }, "Đã nhắn cho Trợ lý.")) { drafts[key] = ""; render(true); } };
  const remove = async () => {
    if (!await ask({ emoji: "🗑️", title: "Xóa việc này?", yes: "Xóa hẳn", danger: true, body: [h("p", { className: "font-medium text-text" }, task.title), h("p", {}, "Kết quả và các tài liệu kèm theo cũng bị xóa, không lấy lại được.")] })) return;
    if (await go("delete", {}, "Đã xóa việc.")) { chosen = ""; phone = "list"; render(true); }
  };
  const window_ = () => go("window", {}, "Đã mở cửa sổ của việc này.");
  const say = {
    approve: "Trợ lý muốn gửi hoặc thay đổi gì đó. Hãy mở cửa sổ, đọc kỹ rồi trả lời.",
    stopped: "Việc này chưa làm xong, có thể vì máy đã tắt.",
    review: questions.trim() ? "Trợ lý cần bạn trả lời vài câu để làm cho trọn." : task.result ? "Trợ lý làm xong. Bạn xem kết quả, rồi đánh dấu xong hoặc nhắn chỗ cần sửa." : "Trợ lý đã dừng nhưng chưa ghi kết quả. Hãy xem cuộc trò chuyện.",
    doing: "Bạn có thể đóng trang này, việc vẫn chạy tiếp.", todo: "Việc này đang chờ bạn giao.", done: `Xong lúc ${moment(task.updated)}.`,
  }[task.situation];
  const actions = {
    approve: [button("Mở để trả lời", window_, "main", icon("external-link", "size-4"))],
    stopped: [button("Làm tiếp", () => go("start", {}, "Trợ lý đang làm tiếp."), "main", icon("play", "size-4"))],
    review: [task.session ? button("Xem trò chuyện", window_, "plain") : null, button("Đánh dấu xong", () => go("done", {}, "Đã đánh dấu xong."), questions.trim() ? "line" : "main", icon("check", "size-4"))],
    doing: [task.session ? button("Xem Trợ lý làm", window_, "line", icon("external-link", "size-4")) : null],
    todo: [button("Giao cho Trợ lý", () => go("start", {}, "Đã giao cho Trợ lý."), "main", icon("send", "size-4"))],
    done: [button("Mở lại", () => go("review"), "line", icon("rotate-ccw", "size-4"))],
  }[task.situation];
  const copy = async () => { try { await navigator.clipboard.writeText(result.trim()); toast("Đã chép kết quả."); } catch { toast("Trình duyệt không cho chép. Hãy bôi đen rồi chép.", "need"); } };
  const note = (who, at, text) => h("li", { className: "flex gap-3" }, h("span", { className: "mt-0.5 grid size-8 shrink-0 place-items-center rounded-full bg-brand-soft text-brand-ink" }, icon("user", "size-4")),
    h("div", { className: "min-w-0" }, h("p", { className: "text-sm" }, h("span", { className: "font-semibold" }, who), h("span", { className: "ml-2 text-soft" }, moment(at))), h("p", { className: "whitespace-pre-wrap [overflow-wrap:anywhere]" }, text)));
  return h("div", { className: "flex h-full flex-col" },
    h("div", { "data-scroll": "detail-" + task.id, className: "min-h-0 flex-1 overflow-y-auto [scrollbar-gutter:stable]" }, h("article", { className: "mx-auto max-w-3xl space-y-5 px-5 py-6 md:px-10 md:py-8" },
      h("header", { className: "flex items-start gap-4" },
        h("span", { className: `hidden size-13 shrink-0 place-items-center rounded-2xl text-2xl sm:grid ${tone.soft}`, ariaHidden: "true" }, picture(task.title)),
        h("div", { className: "min-w-0 flex-1" }, h("h2", { className: "text-xl leading-snug font-semibold tracking-tight text-pretty [overflow-wrap:anywhere] md:text-2xl" }, task.title),
          h("p", { className: "mt-1.5 flex flex-wrap items-center gap-x-4 gap-y-1 text-sm text-soft" }, h("span", {}, `Giao ${ago(task.created)}`), due(task))),
        task.situation === "doing" ? null : h("button", { type: "button", ariaLabel: "Xóa việc này", title: "Xóa việc này", disabled: busy, onclick: remove, className: "grid size-10 shrink-0 place-items-center rounded-lg text-soft transition-colors hover:bg-need-soft hover:text-need" }, icon("trash-2"))),
      h("div", { className: `flex flex-wrap items-center gap-x-4 gap-y-3 rounded-2xl border px-5 py-4 ${tone.box}` }, h("span", { className: tone.text }, icon(state.icon, "size-6")),
        h("div", { className: "min-w-52 flex-1" }, h("p", { className: `font-semibold ${tone.text}` }, state.text), h("p", { className: "text-sm" }, say)), h("div", { className: "flex flex-wrap gap-2" }, actions)),
      task.situation === "doing" && !result.trim() ? h("div", { className: "space-y-3 rounded-2xl border border-line bg-surface p-6", ariaHidden: "true" }, ["w-2/5", "w-full", "w-11/12", "w-3/5"].map((width) => h("div", { className: `h-3 animate-pulse rounded-full bg-wait-soft ${width}` }))) : null,
      result.trim() ? card("Kết quả", h("span", { ariaHidden: "true" }, "📝"), written(result), h("button", { type: "button", onclick: copy, className: "inline-flex min-h-9 items-center gap-1.5 rounded-lg px-2.5 text-sm font-medium text-soft transition-colors hover:bg-wait-soft hover:text-text" }, icon("copy", "size-4"), "Chép")) : null,
      task.files.length ? card("Tài liệu kèm theo", h("span", { ariaHidden: "true" }, "📎"), h("ul", { className: "flex flex-wrap gap-2" }, task.files.map((one) => h("li", { className: "inline-flex items-center gap-2 rounded-lg border border-line bg-subtle px-3 py-1.5 text-sm [overflow-wrap:anywhere]" }, icon("file-text", "size-4"), one))),
        h("button", { type: "button", onclick: () => go("folder"), className: "inline-flex min-h-9 items-center gap-1.5 rounded-lg px-2.5 text-sm font-medium text-soft transition-colors hover:bg-wait-soft hover:text-text" }, icon("folder-open", "size-4"), "Mở thư mục")) : null,
      questions.trim() ? card("Cần bạn trả lời", h("span", { ariaHidden: "true" }, "💬"), written(questions), null, "border-ask-line bg-ask-soft") : null,
      h("section", { className: "pt-2" }, h("h3", { className: "mb-3 font-semibold" }, "Bạn đã nhắn"), h("ul", { className: "space-y-4" }, note("Yêu cầu", task.created, task.request), task.messages.map((one) => note("Nhắn thêm", one.at, one.text)))))),
    ["review", "stopped"].includes(task.situation) ? h("div", { className: "border-t border-line bg-surface [scrollbar-gutter:stable] overflow-y-auto" }, h("div", { className: "mx-auto flex max-w-3xl items-end gap-2 px-5 py-3 md:px-10" },
      field(key, { placeholder: questions.trim() ? "Trả lời các câu hỏi ở trên" : "Nhắn chỗ cần sửa hoặc việc cần làm thêm", ariaLabel: "Lời nhắn cho Trợ lý", rows: 2, send: reply, className: "block max-h-60 min-h-15 flex-1 resize-y rounded-xl border border-edge bg-canvas px-4 py-2.5 focus:border-brand-ink focus:outline-none" }),
      button("Gửi", reply, "main", icon("send", "size-4"), "min-h-12"))) : null);
}

/* ---- Other pages ---- */

function plain(title, note, ...parts) {
  return h("div", { "data-scroll": tab, className: "h-full overflow-y-auto" }, h("div", { className: "mx-auto max-w-4xl space-y-6 px-5 py-8 md:px-10 md:py-10" },
    h("header", {}, h("h1", { className: "text-2xl font-semibold tracking-tight md:text-3xl" }, title), note ? h("p", { className: "mt-2 max-w-prose text-soft" }, note) : null), parts));
}
const badge = (text, tone, picture_ = null) => h("span", { className: `inline-flex shrink-0 items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-semibold ${TONES[tone].soft} ${TONES[tone].text}` }, picture_, text);
function progress(done, all, words) {
  const bar = h("div", { className: "h-full rounded-full bg-brand" });
  bar.style.width = `${Math.round((done / all) * 100)}%`;
  return h("div", { className: "rounded-2xl border border-line bg-surface p-5" }, h("p", { className: "mb-3 text-sm" }, h("strong", { className: "text-base font-semibold tabular-nums" }, `${done}/${all}`), ` ${words}`),
    h("div", { className: "h-2 overflow-hidden rounded-full bg-wait-soft" }, bar));
}

const AREAS = { business: "🏢", offers: "🛍️", people: "🤝", process: "🔁", tasks: "✅", rules: "⚖️", voice: "🗣️", tools: "🧰" };
const STEPS = {
  claude: { icon: "terminal" }, profile: { icon: "user" }, folders: { icon: "folder-open" }, gmail: { icon: "mail" }, "google-drive": { icon: "hard-drive" },
  "meta-ads": { icon: "megaphone" }, learn: { icon: "book-open" }, sending: { icon: "shield-check" },
};

const PAGES = {
  work() {
    const task = data.tasks.find((one) => one.id === chosen);
    const back = h("button", { type: "button", onclick: () => { phone = "list"; render(true); }, className: "flex min-h-12 items-center gap-2 border-b border-line bg-surface px-4 text-sm font-semibold md:hidden" }, icon("arrow-left", "size-4"), "Danh sách việc");
    return h("div", { className: "grid h-full md:grid-cols-[20rem_minmax(0,1fr)] lg:grid-cols-[23rem_minmax(0,1fr)]" }, list(),
      h("div", { className: `min-h-0 min-w-0 flex-col ${phone === "list" ? "hidden md:flex" : "flex"}` }, back, h("div", { className: "min-h-0 flex-1" }, task ? detail(task) : h("div", { "data-scroll": "new", className: "h-full overflow-y-auto" }, compose()))));
  },
  knowledge() {
    const page = pages.knowledge, enough = page.areas.filter((one) => one.enough).length;
    const note = page.ready ? "Đủ để làm việc. Khi có thay đổi, hãy nói với Trợ lý trong cuộc trò chuyện."
      : page.started ? "Còn vài điểm chưa rõ. Mở cuộc trò chuyện rồi gõ /learn để bổ sung." : "Trợ lý chưa biết gì. Mở cuộc trò chuyện rồi gõ /learn để bắt đầu.";
    return plain("Trợ lý hiểu gì về bạn", note, progress(enough, page.areas.length, "phần đã đủ hiểu biết"),
      button("Mở cuộc trò chuyện", () => act("chat", {}, "Đã mở cửa sổ trò chuyện."), page.ready ? "line" : "main", icon("message-circle", "size-4")),
      page.guidelines ? card("Hướng dẫn làm việc", h("span", { ariaHidden: "true" }, "📖"), written(page.guidelines.replace(/^# .*\n/, ""))) : null,
      h("div", { className: "grid items-start gap-3 lg:grid-cols-2" }, page.areas.map((area) => h("details", { className: "group rounded-2xl border border-line bg-surface open:lg:col-span-2" },
        h("summary", { className: "flex cursor-pointer list-none items-center gap-3 rounded-2xl p-4 hover:bg-subtle" }, h("span", { className: "text-xl", ariaHidden: "true" }, AREAS[area.key] || "📌"), h("span", { className: "min-w-0 flex-1 font-medium" }, area.title),
          area.enough ? badge("Đủ", "done") : area.text ? badge("Còn thiếu", "ask") : badge("Chưa có", "wait"), h("span", { className: "text-soft transition-transform group-open:rotate-180" }, icon("chevron-down", "size-4"))),
        h("div", { className: "border-t border-line px-5 py-4" }, area.text ? written(area.text.replace(/^# .*\n/, "")) : h("p", { className: "text-soft" }, area.ask))))));
  },
  setup() {
    const { steps, services } = pages.setup, ready = (one) => ["done", "skipped"].includes(one.state);
    const next = steps.find((one) => ["todo", "unknown"].includes(one.state));
    const action = (one) => {
      if (one.state === "done" || one.key === "sending") return null;
      const look = one === next ? "main" : "line";
      if (services.includes(one.key)) return button("Kết nối", () => act("connect", { service: one.key }), look, icon("plug", "size-4"));
      return one.state === "skipped" ? null : button("Làm bước này", () => act("chat", {}, "Đã mở cửa sổ trò chuyện."), look);
    };
    return plain("Kết nối và cài đặt", next ? `Bước tiếp theo: ${next.title}.` : "Mọi thứ đã sẵn sàng.", progress(steps.filter(ready).length, steps.length, "bước đã xong"),
      h("ol", { className: "divide-y divide-line rounded-2xl border border-line bg-surface" }, steps.map((one) => h("li", { className: "flex flex-wrap items-center gap-x-4 gap-y-3 p-4 md:px-5" },
        h("span", { className: `grid size-10 shrink-0 place-items-center rounded-lg ${one.state === "done" ? "bg-done-soft text-done" : one === next ? "bg-brand-soft text-brand-ink" : "bg-wait-soft text-wait"}` }, icon((STEPS[one.key] || STEPS.claude).icon)),
        h("div", { className: "min-w-52 flex-1" }, h("p", { className: "font-semibold" }, one.title), h("p", { className: "text-sm text-soft [overflow-wrap:anywhere]" }, inline(one.detail))),
        one.state === "done" ? badge("Xong", "done", icon("check", "size-3.5")) : action(one)))),
      button("Kiểm tra lại", () => open("setup"), "line", icon("refresh-cw", "size-4")));
  },
  activity() {
    const { events } = pages.activity, days = Map.groupBy ? Map.groupBy(events, (one) => (one.at || "").slice(0, 10)) : new Map([["", events]]);
    const look = (one) => (one.real ? ["need", icon("mail", "size-4")] : one.kind === "kill_switch" ? ["ask", icon("shield-check", "size-4")] : one.kind === "knowledge_accepted" ? ["wait", icon("book-open", "size-4")]
      : one.result === "done" ? ["done", icon("check", "size-4")] : ["work", icon("send", "size-4")]);
    return plain("Nhật ký", "Các việc đã giao và những thay đổi thật trong dịch vụ của bạn.", events.length ? [...days].map(([date, all]) => h("section", {},
      h("h2", { className: "mb-2 text-sm font-semibold text-soft" }, date === later(0) ? "Hôm nay" : date === later(-1) ? "Hôm qua" : day(date)),
      h("ul", { className: "divide-y divide-line rounded-2xl border border-line bg-surface" }, all.map((one) => { const [tone, picture_] = look(one); return h("li", { className: "flex items-center gap-4 px-4 py-3 md:px-5" },
        h("span", { className: `grid size-8 shrink-0 place-items-center rounded-lg ${TONES[tone].soft} ${TONES[tone].text}` }, picture_), h("span", { className: `min-w-0 flex-1 [overflow-wrap:anywhere] ${one.real ? "font-semibold" : ""}` }, one.text),
        h("time", { className: "text-sm text-soft tabular-nums" }, (one.at || "").slice(11, 16))); }))))
      : h("div", { className: "rounded-2xl border border-dashed border-edge px-6 py-14 text-center" }, h("p", { className: "text-3xl", ariaHidden: "true" }, "🗒️"), h("p", { className: "mt-3 font-semibold" }, "Chưa có gì để xem"), h("p", { className: "text-soft" }, "Khi Trợ lý làm xong một việc hoặc gửi thư, bạn sẽ thấy ở đây.")));
  },
};

/* ---- Drawing and refreshing ---- */

function render(force) {
  if (!data) return;
  const minute = Math.floor(Date.now() / 60000), next = JSON.stringify([tab, phone, chosen, filter, data, busy, minute]);
  if (!force && (next === shown || !getSelection().isCollapsed)) return; // never drop text the owner is selecting
  shown = next;
  const page = document.getElementById("page"), active = document.activeElement, id = active && active.id, at = active && active.selectionStart;
  const was = active && active !== document.body && active.isConnected ? { tag: active.tagName, text: active.textContent, label: active.ariaLabel } : null;
  const opened = [...page.querySelectorAll("details")].map((one) => one.open);
  const places = Object.fromEntries([...page.querySelectorAll("[data-scroll]")].map((one) => [one.dataset.scroll, one.scrollTop]));
  side();
  page.replaceChildren(tab === "work" || pages[tab] ? PAGES[tab]() : plain(TABS.find((one) => one.key === tab).title, null, h("p", { className: "flex items-center gap-3 text-soft" }, icon("loader-circle"), "Đang kiểm tra, mất vài giây.")));
  page.querySelectorAll("details").forEach((one, index) => { one.open = Boolean(opened[index]); });
  const where = `${tab} ${chosen}`;
  page.querySelectorAll("[data-scroll]").forEach((one) => {
    one.scrollTop = places[one.dataset.scroll] || 0;
    if (where !== entered && one.dataset.scroll !== "list") one.firstChild.classList.add("animate-enter");
  });
  entered = where;
  const again = id ? document.getElementById(id) : was && [...document.querySelectorAll(`#page ${was.tag}, #side ${was.tag}`)].find((one) => one.textContent === was.text && one.ariaLabel === was.label);
  if (again && again !== document.activeElement) {
    again.focus({ preventScroll: true });
    if (again.tagName === "TEXTAREA") again.setSelectionRange(at, at);
  }
}

async function open(key) {
  if (key === tab) phone = "list";
  tab = key;
  if (key === "work") return render(true);
  delete pages[key];
  render(true);
  try { pages[key] = await call(key); } catch (error) { toast(error.message, "need"); return; }
  if (tab === key) render(true);
}

async function refresh(force) {
  try {
    data = await call("overview");
    problem(data.problem);
    // Open what needs the owner first, once, and otherwise leave the choice to them.
    if (chosen === null) chosen = (NEEDS.flatMap((kind) => data.tasks.filter((one) => one.situation === kind))[0] || {}).id || "";
    render(force);
  } catch (error) {
    problem(error.message);
  }
}

(async function loop() {
  if (!busy) await refresh(false);
  setTimeout(loop, document.hidden ? 15000 : 3000);
})();
document.addEventListener("visibilitychange", () => { if (!document.hidden && !busy) refresh(false); });
