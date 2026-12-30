"use strict";
// The address brings a ticket that works once. It is traded for the key, which stays in this tab only.
let tab = "work";
if (location.hash.length > 10) {
  const [ticket, place] = location.hash.slice(1).split(".");
  history.replaceState(null, "", "/");
  if (place === "chat") tab = "chat";
  const answer = await fetch("/api/enter", { method: "POST", body: JSON.stringify({ ticket }) }).then((one) => one.json()).catch(() => ({}));
  if (answer.key) sessionStorage.setItem("key", answer.key);
}

const TABS = [
  { key: "work", title: "Công việc", icon: "inbox" },
  { key: "chat", title: "Trò chuyện", icon: "message-circle" },
  { key: "customers", title: "Khách hàng", icon: "users" },
  { key: "expenses", title: "Chi phí", icon: "receipt" },
  { key: "knowledge", title: "Hiểu biết", icon: "book-open" },
  { key: "page", title: "Facebook", icon: "megaphone" },
  { key: "replies", title: "Trả lời", icon: "message-square-reply" },
  { key: "connections", title: "Kết nối", icon: "plug" },
  { key: "activity", title: "Nhật ký", icon: "history" },
  { key: "settings", title: "Cài đặt", icon: "settings" },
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
  ask: { tone: "ask", icon: "circle-help", text: "Có câu hỏi" },
  stopped: { tone: "need", icon: "circle-alert", text: "Bị dừng giữa chừng" },
  review: { tone: "ask", icon: "file-text", text: "Có kết quả" },
  question: { tone: "ask", icon: "circle-help", text: "Có câu hỏi" },
  doing: { tone: "work", icon: "loader-circle", text: "Đang làm" },
  todo: { tone: "wait", icon: "clock", text: "Chưa giao" },
  done: { tone: "done", icon: "circle-check", text: "Đã xong" },
};
const GROUPS = [
  { key: "needs", title: "Cần bạn", tone: "need", has: ["approve", "ask", "stopped", "review"] },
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
const bags = {}; // documents waiting to go with a message, by the field they were added to
let phone = "list", chosen = null, filter = "", data = null, shown = "", entered = "", allDone = false, editing = "", person = "", past = false, tried = null, busy = false, composing = false;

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

async function call(path, body, signal) {
  let answer;
  try {
    answer = await fetch("/api/" + path, {
      method: body ? "POST" : "GET",
      headers: { "X-Key": sessionStorage.getItem("key") || "" },
      signal,
      body: body instanceof Blob ? body : body && JSON.stringify(body),
    });
  } catch (error) {
    if (error.name === "AbortError") throw error;
    throw new Error("Sổ việc đã tắt. Hãy mở lại bằng biểu tượng Trợ lý.");
  }
  const result = await answer.json();
  if (!answer.ok) throw new Error(result.error);
  return result;
}

function toast(text, tone = "done") {
  if (!text) return null;
  const box = h("div", { className: `pointer-events-auto flex max-w-xl animate-enter items-start gap-3 rounded-xl border bg-surface px-4 py-3 text-sm shadow-lg ${TONES[tone].box}` },
    h("span", { className: TONES[tone].text }, tone === "done" ? icon("circle-check") : icon("circle-alert")), h("span", {}, text),
    h("button", { className: "-mr-1 text-soft hover:text-text", ariaLabel: "Đóng", onclick: () => box.remove() }, icon("x", "size-4")));
  document.getElementById("toasts").append(box);
  setTimeout(() => box.remove(), tone === "done" ? 5000 : 12000);
  return box;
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
    // The button itself gives the answer: a slow browser may report the closing of an earlier question only after this one has opened.
    const answer = (given) => { resolve(given); box.close(); };
    box.onclose = () => { if (!box.open) resolve(false); popup(); };
    box.replaceChildren(
      h("p", { className: "text-3xl", ariaHidden: "true" }, emoji),
      h("h2", { className: "mt-3 text-lg font-semibold leading-snug" }, title),
      h("div", { className: "mt-2 space-y-3 text-soft" }, body),
      h("div", { className: "mt-6 flex justify-end gap-2" }, button(yes ? "Thôi" : "Đã hiểu", () => answer(false), yes ? "plain" : "main"),
        yes ? button(yes, () => answer(true), danger ? "danger" : "main") : null));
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
    if (path.startsWith("talk/chat/") && waiting) waiting.abort(); // another conversation may be on screen now
    await refresh(true);
    if (["knowledge", "settings", "page", "customers"].includes(tab) && path !== "quit") await load(tab);
  }
}

/** Asks first, then does it. Everything that changes what is saved or set goes through here; act() alone is for talking, handing over work and looking. */
async function sure(words, path, body = {}, said = "") {
  return (await ask(words)) ? act(path, body, said) : null;
}

/** Something the owner answers in a window of Windows, not here. */
async function outside(path, words) {
  const note = toast(words, "ask");
  const result = await act(path);
  note.remove();
  return result;
}

/** What a question is about, word for word, so the owner reads what will be saved. */
const quote = (title, text) => h("div", {}, h("p", { className: "text-sm font-medium" }, title), h("p", { className: "whitespace-pre-line text-text [overflow-wrap:anywhere]" }, text || "(để trống)"));
const change = (title, old, text) => (old === text ? null : [quote(`${title} (đang dùng)`, old), quote(`${title} (sau khi đổi)`, text)]);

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

function field(key, { send, enter, files, ...props }) {
  return h("textarea", { ...props, id: key, value: drafts[key] || "", oninput: (event) => { drafts[key] = event.target.value; },
    onpaste: files && ((event) => { if (event.clipboardData.files.length) { event.preventDefault(); take(key, event.clipboardData.files); } }),
    ondragover: files && ((event) => event.preventDefault()), ondrop: files && ((event) => { if (event.dataTransfer.files.length) { event.preventDefault(); take(key, event.dataTransfer.files); } }),
    onkeydown: (event) => { if (event.key === "Enter" && !event.isComposing && (event.ctrlKey || event.metaKey || (enter && !event.shiftKey))) { event.preventDefault(); send(); } } });
}

const LINE = "min-h-11 w-full rounded-xl border border-edge bg-canvas px-4 focus:border-brand-ink focus:outline-none";
/** One line of text that starts from what is saved. */
function line(key, saved, props, send) {
  return h("input", { type: "text", id: key, value: drafts[key] ?? saved, className: LINE, ...props, oninput: (event) => { drafts[key] = event.target.value; },
    onkeydown: (event) => { if (event.key === "Enter" && !event.isComposing) send(); } });
}

/* ---- Documents that go with a message ---- */

const READABLE = ".docx,.xlsx,.pptx,.pdf,.txt,.md,.csv,.html,.htm,.png,.jpg,.jpeg,.gif,.webp,.xml,.zip";

async function take(key, files) {
  const bag = (bags[key] ||= []);
  for (const file of files) {
    if (bag.length >= 10) { toast("Mỗi lần chỉ gửi được 10 tài liệu.", "need"); break; }
    if (file.size > 30 * 1024 * 1024) { toast(`File ${file.name} lớn hơn 30 MB.`, "need"); continue; }
    const one = { name: file.name, ref: "" };
    bag.push(one);
    render(true);
    try { Object.assign(one, await call("files?" + new URLSearchParams({ name: file.name }), file)); } catch (error) { bag.splice(bag.indexOf(one), 1); toast(error.message, "need"); }
    render(true);
  }
}

/** The documents to send, or null while one is still being copied. */
function refs(key) {
  const bag = bags[key] || [];
  if (bag.every((one) => one.ref)) return bag.map((one) => one.ref);
  toast("Hãy đợi tài liệu tải xong rồi gửi.", "ask");
  return null;
}

function clip(key) {
  const pick = () => { const box = h("input", { type: "file", multiple: true, accept: READABLE, onchange: () => take(key, box.files) }); box.click(); };
  return h("button", { type: "button", disabled: busy, onclick: pick, ariaLabel: "Gửi kèm tài liệu", title: "Gửi kèm tài liệu", className: "grid size-10 shrink-0 place-items-center rounded-lg text-soft transition-colors hover:bg-wait-soft hover:text-text" }, icon("paperclip"));
}

const CHIP = "inline-flex max-w-full items-center gap-2 rounded-lg border border-line bg-subtle px-3 py-1.5 text-sm [overflow-wrap:anywhere]";
function chips(key) {
  const bag = bags[key] || [];
  const drop = (one) => { bag.splice(bag.indexOf(one), 1); render(true); if (one.ref) call("files/remove", { ref: one.ref }).catch(() => {}); };
  return bag.length ? h("ul", { className: "flex flex-wrap gap-2" }, bag.map((one) => h("li", { className: CHIP }, one.ref ? icon("file-text", "size-4") : icon("loader-circle", "size-4"), one.name,
    one.ref ? h("button", { type: "button", ariaLabel: `Bỏ ${one.name}`, onclick: () => drop(one), className: "-mr-1 text-soft hover:text-text" }, icon("x", "size-4")) : null))) : null;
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
    else if ((match = row.match(/^(\s*)```/))) { rows.shift(); out.push(h("pre", {}, take((one) => !one.trim().startsWith("```")).map((one) => (one.startsWith(match[1]) ? one.slice(match[1].length) : one)).join("\n"))); rows.shift(); }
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
      out.push(h("p", {}, lines([first, ...take((one) => one.trim() && !/^(#+\s|\s*```|>|\s*\||\s*([-*]|\d+[.)])\s)/.test(one))].join("\n"))));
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
  const calls = ["approve", "ask"].includes(data.chat) ? 1 : 0, marks = { work: needs, chat: calls, page: data.page.waiting, customers: data.customers.due }, all = needs + calls + data.page.waiting + data.customers.due;
  document.title = all ? `(${all}) Sổ việc` : "Sổ việc";
  const item = "relative flex flex-1 flex-col items-center justify-center gap-1 px-0.5 py-2.5 text-[11px] font-medium transition-colors md:w-full md:flex-none md:rounded-xl md:px-2 xl:flex-row xl:justify-start xl:gap-3 xl:px-3 xl:text-sm";
  document.getElementById("side").replaceChildren(
    h("div", { className: "hidden items-center gap-3 px-5 pt-6 pb-7 md:flex md:justify-center xl:justify-start" },
      h("img", { src: "/icon.svg", alt: "", className: "size-9 rounded-[10px] ring-1 ring-white/15" }),
      h("div", { className: "hidden min-w-0 xl:block" }, h("p", { className: "font-semibold leading-tight text-white" }, "Sổ việc"), h("p", { className: "truncate text-xs" }, data.name ? `của ${data.name}` : "Trợ lý của bạn"))),
    h("nav", { className: "flex flex-1 md:flex-col md:gap-1 md:px-2 xl:px-3", ariaLabel: "Các trang" },
      TABS.map((one) => h("button", { type: "button", "aria-current": one.key === tab ? "page" : undefined, onclick: () => open(one.key),
        className: `${item} ${one.key === tab ? "bg-side-on text-white" : "hover:bg-side-hover hover:text-white"}` },
        icon(one.icon), h("span", {}, one.title),
        marks[one.key] ? h("span", { className: "absolute top-1.5 left-1/2 ml-2 min-w-5 rounded-full bg-[#f0c06d] px-1.5 text-center text-xs font-bold text-[#2e230f] xl:static xl:ml-auto", ariaLabel: `${marks[one.key]} việc cần bạn` }, String(marks[one.key])) : null))),
    h("div", { className: "hidden p-2 md:block xl:p-3" },
      h("button", { type: "button", onclick: sending, className: "flex w-full flex-col items-center gap-1 rounded-xl bg-side-hover p-2.5 text-center text-[11px] transition-colors hover:bg-side-on xl:flex-row xl:gap-3 xl:p-3 xl:text-left xl:text-xs" },
        h("span", { className: data.sending ? "text-[#f0c06d]" : "text-[#88d3a2]" }, data.sending ? icon("send") : icon("shield-check")),
        h("span", {}, h("span", { className: "block font-semibold text-white xl:text-sm" }, data.sending ? "Được phép gửi" : "Chỉ đọc và soạn"),
          h("span", { className: "hidden xl:block" }, !data.sending ? "Chưa gửi được gì" : data.page.live ? "Tự trả lời câu bạn viết sẵn" : "Luôn hỏi bạn trước khi gửi")))));
}

async function sending() {
  if (!data.sending) {
    if (!await ask({ emoji: "🔓", title: "Cho phép Trợ lý gửi?", yes: "Cho phép gửi", body: [h("p", {}, "Trợ lý sẽ gửi thư và thay đổi được dữ liệu trong các dịch vụ bạn đã kết nối. Trước mỗi lần, nó vẫn cho bạn xem toàn bộ nội dung và chờ bạn đồng ý."),
      data.page.live ? h("p", {}, "Riêng trên Page Facebook, Trợ lý sẽ tự gửi những câu trả lời bạn đã viết và đã duyệt.") : null,
      h("p", {}, "Windows sẽ hiện thêm một hộp để bạn xác nhận lần nữa.")] })) return;
    await outside("sending-on", "Hãy trả lời hộp xác nhận vừa hiện trên màn hình.");
  } else await sure({ emoji: "✋", title: "Dừng mọi thao tác gửi?", yes: "Dừng gửi", danger: true, body: [
    h("p", {}, "Trợ lý vẫn đọc và soạn được, nhưng không gửi hay thay đổi được gì."), h("p", {}, "Bạn cho phép lại được bất cứ lúc nào.")] }, "sending-off", {}, "Đã dừng mọi thao tác gửi.");
}

/* ---- Conversations: the chat, and what happens inside one task. New words touch only this part of the page. ---- */

const COMMANDS = { "/setup": "Hướng dẫn tôi cài đặt từng bước", "/learn": "Tìm hiểu công việc của tôi", "/daily-report": "Báo cáo trong ngày" };
const talk = { key: null, id: "", version: -1, items: [], live: "", working: false, asks: [] };
const answers = {}; // what the owner has picked or typed for a question, by its id
let stick = true, waiting = null;

const talkKey = () => (tab === "chat" ? "chat" : tab === "work" && data && data.tasks.some((one) => one.id === chosen && one.talked) ? chosen : null);

function said(item) {
  const text = COMMANDS[item.text] || item.text;
  return h("div", { className: "flex justify-end" }, h("div", { className: "max-w-[85%] rounded-2xl rounded-br-md bg-brand-soft px-4 py-2.5 whitespace-pre-wrap [overflow-wrap:anywhere]", title: moment(item.at) }, text,
    item.files ? h("ul", { className: "mt-2 flex flex-wrap gap-2" }, item.files.map((one) => h("li", { className: CHIP }, icon("paperclip", "size-4"), one.split("/").pop()))) : null));
}

function stepsOf(all, running) {
  const last = all[all.length - 1];
  return h("details", { "data-key": "steps-" + last.first, className: "group text-sm text-soft" },
    h("summary", { className: "inline-flex max-w-full cursor-pointer list-none items-center gap-2 rounded-lg py-1 pr-2 hover:text-text" }, running ? icon("loader-circle", "size-4") : icon("list-checks", "size-4"),
      h("span", { className: "truncate" }, running ? `${last.text}…` : all.length > 1 ? `Đã làm ${all.length} bước` : last.text), h("span", { className: "transition-transform group-open:rotate-180" }, icon("chevron-down", "size-4"))),
    h("ol", { className: "mt-1 ml-2 space-y-1.5 border-l border-line pl-4" }, all.map((one) => h("li", {}, one.text, one.detail ? h("span", { className: "block font-mono text-xs [overflow-wrap:anywhere]" }, one.detail) : null))));
}

function told() {
  const out = [];
  for (let at = 0; at < talk.items.length; at += 1) {
    const item = talk.items[at];
    if (item.kind === "user") out.push(said(item));
    else if (item.kind === "said") { const next = talk.items[at + 1]; if (!next || next.kind !== "error" || !next.text.includes(item.text)) out.push(written(item.text)); }
    else if (item.kind === "step") {
      const first = at, all = [];
      while (at < talk.items.length && talk.items[at].kind === "step") all.push({ ...talk.items[at++], first });
      at -= 1;
      out.push(stepsOf(all, talk.working && at === talk.items.length - 1 && !talk.asks.length));
    } else if (item.kind === "decided") out.push(h("div", { className: `flex items-start gap-2 text-sm ${item.yes ? "text-done" : "text-need"}` }, h("span", { className: "mt-0.5" }, item.yes ? icon("check", "size-4") : icon("x", "size-4")),
      h("p", { className: "whitespace-pre-wrap [overflow-wrap:anywhere]" }, item.asked || item.text.startsWith("Bạn ") ? item.text : `${item.yes ? "Bạn đồng ý" : "Bạn từ chối"}: ${item.text}`)));
    else if (item.kind === "error") out.push(h("div", { className: `flex items-start gap-3 rounded-xl border px-4 py-3 text-sm ${TONES.need.box}` }, h("span", { className: "text-need" }, icon("circle-alert")), h("p", { className: "whitespace-pre-wrap [overflow-wrap:anywhere]" }, item.text)));
    else if (item.kind === "end" && !item.ok) out.push(h("p", { className: "text-sm text-soft" }, "Đã dừng ở đây."));
  }
  return out;
}

const met = new Set(); // actions whose popup has opened by itself once
let facing = ""; // the action in the popup
const mark = (one) => `${talk.id} ${one.id}`;

/** Opens the next action of this conversation that waits for a yes, and closes one that no longer waits. */
function popup() {
  const box = document.getElementById("approval"), all = talk.key && talk.key === talkKey() ? talk.asks.filter((one) => one.kind !== "question") : [];
  if (box.open && !all.some((one) => mark(one) === facing)) box.close();
  if (box.open || busy || composing || document.getElementById("dialog").open) return;
  const next = all.find((one) => !met.has(mark(one)));
  if (next) face(next);
}

function face(one) {
  const box = document.getElementById("approval");
  facing = mark(one);
  met.add(facing);
  box.onclose = popup;
  box.replaceChildren(approval(one));
  box.showModal();
  box.scrollTop = 0;
}

/** What stays in the conversation while an action waits. The answer itself is only given in the popup. */
const waits = (one) => h("section", { className: "flex flex-wrap items-center gap-x-4 gap-y-3 rounded-2xl border border-need-line bg-need-soft px-5 py-4" }, h("span", { className: "text-need" }, icon("hand", "size-6")),
  h("div", { className: "min-w-52 flex-1" }, h("p", { className: "text-sm font-medium text-need" }, one.where ? `Chờ bạn đồng ý trong ${one.where}` : "Chờ bạn đồng ý"), h("p", { className: "font-semibold [overflow-wrap:anywhere]" }, one.title)),
  button("Xem và trả lời", () => face(one), "main"));

/** One action waiting for a yes. Everything that would be sent is in the popup, in full. */
function approval(one) {
  const key = "note-" + one.id, box = document.getElementById("approval");
  const reply = (yes) => { box.close(); return act(`talk/${talk.key}/answer`, { id: one.id, yes, note: drafts[key] || "" }); };
  const yes = button("Đồng ý", () => reply(true), "main", icon("check", "size-4"));
  yes.disabled = true; // so a click meant for something else cannot land here
  setTimeout(() => { yes.disabled = busy; }, 700);
  // The heading takes the cursor, so keys meant for something else press no button here.
  return h("section", {},
    h("header", { tabIndex: -1, autofocus: true, className: "flex items-start gap-3 border-b border-need-line bg-need-soft px-5 py-4 focus:outline-none" }, h("span", { className: "text-need" }, icon("hand", "size-6")),
      h("div", { className: "min-w-0" }, h("p", { className: "text-sm font-medium text-need" }, one.where ? `Chờ bạn đồng ý trong ${one.where}` : "Chờ bạn đồng ý"), h("h3", { className: "text-lg leading-snug font-semibold [overflow-wrap:anywhere]" }, one.title))),
    h("dl", { className: "space-y-4 px-5 py-4" }, one.reason ? h("p", { className: "text-sm text-soft" }, one.reason) : null,
      one.fields.map((field_) => h("div", {}, h("dt", { className: "text-sm font-medium text-soft" }, field_.name), h("dd", { className: "whitespace-pre-wrap [overflow-wrap:anywhere]" }, field_.value)))),
    h("footer", { className: "space-y-3 border-t border-line px-5 py-4" },
      field(key, { rows: 1, placeholder: "Nếu từ chối, bạn muốn sửa gì? (không bắt buộc)", ariaLabel: "Điều cần sửa", send: () => {}, className: "block min-h-10 w-full resize-y rounded-lg border border-line bg-canvas px-3 py-2 text-sm focus:border-brand-ink focus:outline-none" }),
      h("div", { className: "flex flex-wrap justify-end gap-2" }, button("Để sau", () => box.close(), "plain"), button("Từ chối", () => reply(false), "line", icon("x", "size-4")), yes)));
}

function question(one) {
  const mine = (answers[one.id] ||= {}), again = () => fill(true);
  const reply = (yes) => act(`talk/${talk.key}/answer`, { id: one.id, yes, answers: Object.fromEntries(one.questions.map((each) => {
    const { picked = [], other = "" } = mine[each.question] || {};
    return [each.question, [...picked, other.trim()].filter(Boolean).join(", ")];
  })) });
  return h("section", { className: `space-y-5 rounded-2xl border p-5 ${TONES.ask.box}`, ariaLabel: "Trợ lý hỏi bạn" }, one.questions.map((each, index) => {
    const now_ = (mine[each.question] ||= { picked: [], other: "" });
    const pick = (label) => {
      const on = now_.picked.includes(label);
      now_.picked = each.multiSelect ? (on ? now_.picked.filter((it) => it !== label) : [...now_.picked, label]) : on ? [] : [label];
      if (!each.multiSelect) now_.other = "";
      again();
    };
    return h("fieldset", {}, h("legend", { className: "flex items-start gap-2.5 font-semibold" }, h("span", { className: "mt-0.5 text-ask" }, icon("circle-help")), each.question),
      each.multiSelect ? h("p", { className: "mt-1 text-sm text-soft" }, "Bạn chọn được nhiều ý.") : null,
      h("div", { className: "mt-3 grid gap-2 sm:grid-cols-2" }, (each.options || []).map((option, place) => { const on = now_.picked.includes(option.label); return h("button", { type: "button", id: `pick-${one.id}-${index}-${place}`, "aria-pressed": String(on), onclick: () => pick(option.label),
        className: `rounded-xl border bg-surface px-4 py-3 text-left transition-colors ${on ? "border-brand-ink ring-1 ring-brand-ink" : "border-line hover:border-edge"}` },
        h("span", { className: "block font-medium" }, option.label), option.description ? h("span", { className: "block text-sm text-soft" }, option.description) : null); })),
      h("input", { type: "text", id: `other-${one.id}-${index}`, value: now_.other, placeholder: "Hoặc viết câu trả lời khác", ariaLabel: `Câu trả lời khác cho: ${each.question}`,
        oninput: (event) => { now_.other = event.target.value; if (!each.multiSelect && now_.other && now_.picked.length) { now_.picked = []; again(); } }, className: "mt-2 min-h-11 w-full rounded-xl border border-line bg-surface px-4 focus:border-brand-ink focus:outline-none" }));
  }), h("div", { className: "flex justify-end gap-2" }, button("Bỏ qua", () => reply(false), "plain"), button("Trả lời", () => reply(true), "main", icon("send", "size-4"))));
}

/** Draws what changed in the conversation on screen, and leaves everything else alone. */
function fill(force) {
  popup();
  const box = document.getElementById("talk");
  if (!box || box.dataset.of !== talk.key) return;
  const [items, live, asks] = box.children, done = (node, mark) => { const same = !force && node.dataset.mark === mark; node.dataset.mark = mark; return same; };
  if (!done(items, `${talk.id} ${talk.items.length} ${talk.working} ${talk.asks.length}`)) keep(items, () => items.replaceChildren(...told()));
  if (!done(live, `${talk.live.length} ${talk.items.length} ${talk.working} ${talk.asks.length}`)) {
    const last = talk.items[talk.items.length - 1];
    live.replaceChildren(...(talk.live ? [written(talk.live)] : talk.working && !talk.asks.length && (!last || last.kind !== "step") ? [h("p", { className: "flex items-center gap-2 text-sm text-soft" }, icon("loader-circle", "size-4"), "Trợ lý đang nghĩ…")] : []));
  }
  if (!done(asks, talk.asks.map((one) => one.id).join())) keep(asks, () => asks.replaceChildren(...talk.asks.map((one) => (one.kind === "question" ? question(one) : waits(one)))));
  const place = box.closest("[data-scroll]");
  if (place && place.dataset.scroll === "chat" && stick) place.scrollTop = place.scrollHeight;
}

const conversation = (key) => h("div", { id: "talk", "data-of": key, className: "space-y-5" }, h("div", { className: "space-y-5 empty:hidden" }), h("div", { className: "empty:hidden", ariaLive: "polite" }), h("div", { className: "space-y-5 empty:hidden" }));

/** Follows the conversation on screen; the answer comes back when something new happens. */
async function follow() {
  const key = talkKey();
  if (!key || document.hidden) return setTimeout(follow, 300);
  if (key !== talk.key) Object.assign(talk, { key, id: "", version: -1, items: [], live: "", working: false, asks: [] });
  waiting = new AbortController();
  try {
    const found = await call(`talk?${new URLSearchParams({ key, log: talk.id, from: talk.items.length, seen: talk.version })}`, null, waiting.signal);
    if (key === talkKey()) {
      const moved = found.working !== talk.working || found.asks.map((one) => one.id).join() !== talk.asks.map((one) => one.id).join();
      const empty = !talk.items.length || talk.version < 0;
      Object.assign(talk, found, { items: [...talk.items.slice(0, found.start), ...found.items] });
      if (moved && !busy) await refresh(false);
      if (empty) render(!composing); // the page around a conversation differs before its first words
      fill(false);
    }
    return follow();
  } catch (error) {
    if (error.name !== "AbortError") problem(error.message);
    return setTimeout(follow, error.name === "AbortError" ? 0 : 2000);
  }
}

/** Opens the chat and says something there for the owner, such as a skill's name. */
async function say(text) {
  past = false;
  await open("chat");
  if (data.chat !== "stopped" && data.chat !== "review") return toast("Trợ lý đang bận trong cuộc trò chuyện. Hãy đợi hoặc bấm Dừng trước.", "ask");
  stick = true;
  return act("talk/chat/send", { text });
}

function chat() {
  if (past) return history_();
  const send = async () => {
    const text = (drafts.chat || "").trim(), files = refs("chat");
    if (!files || (!text && !files.length)) return;
    stick = true;
    if (await act("talk/chat/send", { text, files })) { drafts.chat = ""; bags.chat = []; render(true); }
  };
  const fresh = () => sure({ emoji: "💬", title: "Bắt đầu cuộc trò chuyện mới?", yes: "Bắt đầu mới", body: [h("p", {}, "Trợ lý sẽ quên những gì vừa trao đổi, nhưng vẫn nhớ hiểu biết đã lưu về công việc của bạn."), h("p", {}, "Cuộc trò chuyện này vẫn nằm trong Lịch sử, và bạn mở lại để nói tiếp được.")] }, "talk/chat/new");
  const doing = ["doing", "approve", "ask"].includes(data.chat), started = talk.key === "chat" && talk.items.length > 0;
  const offer = (text, emoji, title, note) => h("button", { type: "button", disabled: busy, onclick: () => say(text), className: "flex w-full items-start gap-3 rounded-xl border border-line bg-surface p-4 text-left transition-colors hover:border-edge hover:bg-subtle" }, h("span", { className: "text-xl leading-tight", ariaHidden: "true" }, emoji), h("span", {}, h("span", { className: "block font-medium" }, title), h("span", { className: "block text-sm text-soft" }, note)));
  return h("div", { className: "flex h-full flex-col" },
    h("header", { className: "flex min-h-14 items-center gap-3 border-b border-line px-5 md:px-8" }, h("h1", { className: "font-semibold" }, "Trò chuyện"),
      h("div", { className: "ml-auto flex gap-1 whitespace-nowrap" }, button("Lịch sử", () => { past = true; delete pages.chats; render(true); load("chats"); }, "plain", icon("history", "size-4")), started && !doing ? button(h("span", {}, h("span", { className: "max-sm:hidden" }, "Cuộc trò chuyện "), h("span", { className: "max-sm:capitalize" }, "mới")), fresh, "plain", icon("plus", "size-4")) : null)),
    h("div", { "data-scroll": "chat", onscroll: (event) => { const at = event.target; stick = at.scrollHeight - at.scrollTop - at.clientHeight < 80; }, className: "min-h-0 flex-1 overflow-y-auto [scrollbar-gutter:stable]" }, h("div", { className: "mx-auto max-w-3xl px-5 py-8 md:px-10" },
      started || talk.key !== "chat" || talk.version < 0 || doing ? null : h("div", { className: "space-y-6 pb-4" },
        h("header", {}, h("h2", { className: "text-2xl font-semibold tracking-tight md:text-3xl" }, data.known ? "Bạn cần gì?" : "Để Trợ lý làm quen với bạn"),
          h("p", { className: "mt-2 max-w-prose text-soft" }, data.known ? "Hỏi nhanh hoặc bàn bạc ở đây. Việc cần kết quả để xem lại thì giao ở trang Công việc." : "Trợ lý sẽ hỏi từng câu ngắn, kết nối thư của bạn nếu bạn muốn, rồi tìm hiểu công việc bạn đang làm.")),
        data.known ? h("div", { className: "grid gap-2 sm:grid-cols-2" }, offer("/learn", "🧠", "Cập nhật hiểu biết", "Khi giá, khách hàng hay cách làm của bạn thay đổi."), offer("/daily-report", "📊", "Báo cáo trong ngày", "Những gì Trợ lý đã làm hôm nay."))
          : button("Bắt đầu cài đặt", () => say("/setup"), "main", icon("play", "size-4"))),
      conversation("chat"))),
    h("div", { className: "border-t border-line bg-surface [scrollbar-gutter:stable] overflow-y-auto" }, h("div", { className: "mx-auto max-w-3xl space-y-2 px-5 py-3 md:px-10" }, chips("chat"), h("div", { className: "flex items-end gap-2" }, clip("chat"),
      field("chat", { enter: true, files: true, rows: 2, placeholder: "Nhắn cho Trợ lý", ariaLabel: "Nhắn cho Trợ lý", send, className: "block max-h-60 min-h-15 flex-1 resize-y rounded-xl border border-edge bg-canvas px-4 py-2.5 focus:border-brand-ink focus:outline-none" }),
      doing ? button("Dừng", () => act("talk/chat/stop"), "line", icon("square", "size-4"), "min-h-12") : button("Gửi", send, "main", icon("send", "size-4"), "min-h-12")))));
}

function history_() {
  const all = pages.chats && pages.chats.chats, back = () => { past = false; render(true); };
  const bring = async (one) => { if (one.open || await act("talk/chat/open", { id: one.id })) { stick = true; back(); } };
  const remove = async (one) => {
    if (await sure({ emoji: "🗑️", title: "Xóa cuộc trò chuyện này?", yes: "Xóa hẳn", danger: true, body: [h("p", { className: "font-medium text-text" }, COMMANDS[one.title] || one.title), h("p", {}, "Nội dung và tài liệu bạn gửi kèm trong đó cũng bị xóa khỏi Sổ việc, không lấy lại được.")] },
      "talk/chat/delete", { id: one.id }, "Đã xóa cuộc trò chuyện.")) await load("chats");
  };
  return h("div", { className: "flex h-full flex-col" },
    h("header", { className: "flex min-h-14 items-center gap-3 border-b border-line px-5 md:px-8" }, h("h1", { className: "font-semibold" }, "Lịch sử trò chuyện"), h("div", { className: "ml-auto" }, button("Quay lại", back, "plain", icon("arrow-left", "size-4")))),
    h("div", { "data-scroll": "chats", className: "min-h-0 flex-1 overflow-y-auto" }, h("div", { className: "mx-auto max-w-3xl px-5 py-6 md:px-10" },
      !all ? h("p", { className: "flex items-center gap-3 text-soft" }, icon("loader-circle"), "Đang mở…") : !all.length ? h("p", { className: "py-10 text-center text-soft" }, "Chưa có cuộc trò chuyện nào.")
        : h("ul", { className: "divide-y divide-line rounded-2xl border border-line bg-surface" }, all.map((one) => h("li", { className: "flex items-center gap-2 pr-2" },
          h("button", { type: "button", id: "chat-" + one.id, disabled: busy, onclick: () => bring(one), className: "min-w-0 flex-1 rounded-2xl px-4 py-3 text-left hover:bg-subtle md:px-5" }, h("span", { className: "line-clamp-2 font-medium [overflow-wrap:anywhere]" }, COMMANDS[one.title] || one.title), h("span", { className: "text-sm text-soft" }, ago(one.at))),
          one.open ? badge("Đang mở", "work") : null,
          trash("Xóa cuộc trò chuyện này", () => remove(one))))))));
}
const trash = (label, run) => h("button", { type: "button", ariaLabel: label, title: label, disabled: busy, onclick: run, className: "grid size-10 shrink-0 place-items-center rounded-lg text-soft transition-colors hover:bg-need-soft hover:text-need" }, icon("trash-2"));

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
    h("div", { className: "space-y-5" }, greeting(), button("Giao việc mới", () => { chosen = ""; phone = "detail"; render(true); document.getElementById("new").focus(); }, "main", icon("plus", "size-4"), "w-full"), counts(), status(), groups));
}

/** What happened today and in the last look at Gmail. The numbers come from the log. */
function status() {
  const { mail, page, today, customers } = data, facts = [[customers.due, "khách đến hẹn"], [page.waiting, "tin Facebook chờ bạn"], [today.answered, "tin Facebook bạn đã trả lời"], [today.auto, "tin Facebook Trợ lý tự trả lời"], [today.posts, "bài đã đăng"], [today.mail, "thư cần bạn"], [today.sent, "thư đã gửi"], [today.refused, "lần bạn từ chối"], [today.done, "việc xong"]].filter(([count]) => count).map(([count, words]) => `${count} ${words}`);
  return h("section", { ariaLabel: "Tình hình hôm nay", className: `space-y-2 rounded-xl border p-3 text-sm ${mail.problem && !mail.working ? TONES.need.box : "border-line bg-surface"}` },
    h("p", {}, h("span", { className: "font-semibold" }, "Hôm nay: "), facts.join(", ") || "chưa có gì mới", "."),
    mail.minutes || mail.checked || mail.problem || mail.working ? h("p", { className: "text-soft [overflow-wrap:anywhere]" }, mail.working ? "Trợ lý đang kiểm tra thư." : inline(mail.problem || (mail.checked ? `Kiểm tra thư ${ago(mail.checked)}. ${mail.summary}` : "Trợ lý chưa kiểm tra thư lần nào."))) : null,
    page.connected ? h("p", { className: `[overflow-wrap:anywhere] ${page.problem ? "text-need" : "text-soft"}` }, page.problem || (page.checked ? `Đọc tin Facebook ${ago(page.checked)}.` : "Trợ lý chưa đọc tin Facebook lần nào.")) : null,
    h("div", { className: "flex flex-wrap gap-2" }, button("Kiểm tra thư ngay", () => act("mail-check", {}, "Trợ lý đang kiểm tra thư."), "line", icon("refresh-cw", "size-4")),
      mail.minutes ? null : button("Tự kiểm tra", () => open("settings"), "plain")));
}

/* ---- Work: giving a task ---- */

const EXAMPLES = ["Tóm tắt các thư quan trọng trong tuần này", "Soạn thư trả lời một khách hàng", "Lập danh sách việc cần làm từ một tài liệu"];

function compose() {
  const send = async (start) => {
    const files = refs("new");
    if (!files) return;
    const result = await act("tasks", { request: drafts.new || "", due: drafts.due || "", files, start }, start ? "Đã giao cho Trợ lý." : "Đã ghi lại để giao sau.");
    if (!result) return;
    drafts.new = drafts.due = "";
    bags.new = [];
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
      field("new", { files: true, placeholder: "Ví dụ: Soạn thư báo giá cho khách, so sánh hai gói trong một bảng", ariaLabel: "Việc mới", send: () => send(true), className: "block min-h-36 w-full resize-y rounded-t-2xl bg-transparent px-5 py-4 text-base outline-none" }),
      (bags.new || []).length ? h("div", { className: "px-4 pb-3" }, chips("new")) : null,
      h("div", { className: "flex flex-wrap items-center gap-2 border-t border-line px-4 py-3" }, clip("new"),
        h("span", { className: "mr-1 inline-flex items-center gap-2 text-sm text-soft" }, icon("calendar", "size-4"), "Hạn"),
        chip("Hôm nay", later(0)), chip("Ngày mai", later(1)), chip("Một tuần", later(7)),
        h("input", { type: "date", id: "due", ariaLabel: "Chọn ngày hạn", min: later(0), value: drafts.due || "", onchange: (event) => { drafts.due = event.target.value; render(true); }, className: "min-h-9 rounded-full border border-line bg-transparent px-3 text-sm text-soft" }),
        h("div", { className: "ml-auto flex gap-2 max-sm:w-full max-sm:justify-end" }, button("Để sau", () => send(false), "plain"), button("Giao việc", () => send(true), "main", icon("send", "size-4"))))),
    data.known ? null : h("section", { className: "flex flex-wrap items-center gap-4 rounded-2xl border border-ask-line bg-ask-soft p-5" }, h("span", { className: "text-2xl", ariaHidden: "true" }, "🧭"),
      h("div", { className: "min-w-52 flex-1" }, h("h3", { className: "font-semibold" }, "Trợ lý chưa biết công việc của bạn"), h("p", { className: "text-sm text-soft" }, "Trả lời vài câu trước, kết quả sẽ sát với việc của bạn hơn.")),
      button("Bắt đầu cài đặt", () => say("/setup"))),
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
  const reply = async () => { const files = refs(key); if (files && await go("tell", { text: drafts[key] || "", files }, "Đã nhắn cho Trợ lý.")) { drafts[key] = ""; bags[key] = []; render(true); } };
  const remove = async () => {
    if (await sure({ emoji: "🗑️", title: "Xóa việc này?", yes: "Xóa hẳn", danger: true, body: [h("p", { className: "font-medium text-text" }, task.title), h("p", {}, "Kết quả và các tài liệu kèm theo cũng bị xóa, không lấy lại được.")] },
      `tasks/${task.id}/delete`, {}, "Đã xóa việc.")) { chosen = ""; phone = "list"; render(true); }
  };
  const words = {
    approve: "Trợ lý muốn làm một thao tác cần bạn cho phép. Hãy đọc kỹ rồi trả lời.", ask: "Trợ lý cần bạn trả lời để làm tiếp.",
    stopped: "Việc này chưa làm xong, có thể vì bạn đã dừng, máy đã tắt hoặc Claude hết hạn mức.",
    review: questions.trim() ? "Trợ lý cần bạn trả lời vài câu để làm cho trọn." : task.result ? "Trợ lý làm xong. Bạn xem kết quả, rồi đánh dấu xong hoặc nhắn chỗ cần sửa." : "Trợ lý đã dừng nhưng chưa ghi kết quả. Hãy xem phần trao đổi ở dưới.",
    doing: "Bạn có thể đóng trang này, việc vẫn chạy tiếp.", todo: "Việc này đang chờ bạn giao.", done: `Xong lúc ${moment(task.updated)}.`,
  }[task.situation];
  const agree = () => (data.sending ? go("tell", { text: "Tôi đồng ý. Hãy gửi đúng thư này trong chuỗi thư gốc." }, "Trợ lý đang chuẩn bị gửi. Bạn xem lại lần cuối trong hộp xác nhận.") : toast("Bạn đang chặn gửi. Hãy bấm Cho phép gửi ở trang Cài đặt trước.", "need"));
  const mailed = task.mail && task.result && !task.talked && !questions.trim();
  const halt = task.talked ? button("Dừng", () => act(`talk/${task.id}/stop`), "line", icon("square", "size-4")) : null;
  const actions = {
    approve: [halt], ask: [halt],
    stopped: [button("Làm tiếp", () => go("start", {}, "Trợ lý đang làm tiếp."), "main", icon("play", "size-4"))],
    review: [mailed ? button("Gửi thư này", agree, "main", icon("send", "size-4")) : null, button("Đánh dấu xong", () => go("done", {}, "Đã đánh dấu xong."), questions.trim() || mailed ? "line" : "main", icon("check", "size-4"))],
    doing: [halt],
    todo: [button("Giao cho Trợ lý", () => go("start", {}, "Đã giao cho Trợ lý."), "main", icon("send", "size-4"))],
    done: [button("Mở lại", () => go("review"), "line", icon("rotate-ccw", "size-4"))],
  }[task.situation];
  const copy = async () => { try { await navigator.clipboard.writeText(result.trim()); toast("Đã chép kết quả."); } catch { toast("Trình duyệt không cho chép. Hãy bôi đen rồi chép.", "need"); } };
  const live = task.talked && ["doing", "approve", "ask"].includes(task.situation);
  return h("div", { className: "flex h-full flex-col" },
    h("div", { "data-scroll": "detail-" + task.id, className: "min-h-0 flex-1 overflow-y-auto [scrollbar-gutter:stable]" }, h("article", { className: "mx-auto max-w-3xl space-y-5 px-5 py-6 md:px-10 md:py-8" },
      h("header", { className: "flex items-start gap-4" },
        h("span", { className: `hidden size-13 shrink-0 place-items-center rounded-2xl text-2xl sm:grid ${tone.soft}`, ariaHidden: "true" }, picture(task.title)),
        h("div", { className: "min-w-0 flex-1" }, h("h2", { className: "text-xl leading-snug font-semibold tracking-tight text-pretty [overflow-wrap:anywhere] md:text-2xl" }, task.title),
          h("p", { className: "mt-1.5 flex flex-wrap items-center gap-x-4 gap-y-1 text-sm text-soft" }, h("span", {}, `Giao ${ago(task.created)}`), due(task))),
        task.situation === "doing" ? null : trash("Xóa việc này", remove)),
      h("div", { className: `flex flex-wrap items-center gap-x-4 gap-y-3 rounded-2xl border px-5 py-4 ${tone.box}` }, h("span", { className: tone.text }, icon(state.icon, "size-6")),
        h("div", { className: "min-w-52 flex-1" }, h("p", { className: `font-semibold ${tone.text}` }, state.text), h("p", { className: "text-sm" }, words)), h("div", { className: "flex flex-wrap gap-2" }, actions)),
      live ? h("section", { className: "py-1" }, conversation(task.id)) : null,
      task.kept && result.trim() ? h("p", {}, task.kept.same ? badge(`Giữ đúng lời trong mẫu thư “${task.kept.case}”`, "done", icon("check", "size-3.5")) : badge(task.kept.case ? `Khác lời trong mẫu thư “${task.kept.case}”` : "Mẫu thư này không còn", "need", icon("circle-alert", "size-3.5"))) : null,
      result.trim() ? card("Kết quả", h("span", { ariaHidden: "true" }, "📝"), written(result), h("button", { type: "button", onclick: copy, className: "inline-flex min-h-9 items-center gap-1.5 rounded-lg px-2.5 text-sm font-medium text-soft transition-colors hover:bg-wait-soft hover:text-text" }, icon("copy", "size-4"), "Chép")) : null,
      task.files.length ? card("Tài liệu kèm theo", h("span", { ariaHidden: "true" }, "📎"), h("ul", { className: "flex flex-wrap gap-2" }, task.files.map((one) => h("li", { className: CHIP }, icon("file-text", "size-4"), one))),
        h("button", { type: "button", onclick: () => go("folder"), className: "inline-flex min-h-9 items-center gap-1.5 rounded-lg px-2.5 text-sm font-medium text-soft transition-colors hover:bg-wait-soft hover:text-text" }, icon("folder-open", "size-4"), "Mở thư mục")) : null,
      questions.trim() ? card("Cần bạn trả lời", h("span", { ariaHidden: "true" }, "💬"), written(questions), null, "border-ask-line bg-ask-soft") : null,
      live ? null : task.talked ? h("details", { "data-key": "talk-" + task.id, open: !result.trim(), className: "group rounded-2xl border border-line" }, h("summary", { className: "flex cursor-pointer list-none items-center gap-2.5 rounded-2xl px-5 py-3 font-semibold hover:bg-subtle" }, h("span", { ariaHidden: "true" }, "💬"), "Trao đổi và các bước đã làm", h("span", { className: "ml-auto text-soft transition-transform group-open:rotate-180" }, icon("chevron-down", "size-4"))), h("div", { className: "px-5 pt-2 pb-5" }, conversation(task.id)))
        : h("section", { className: "pt-2" }, h("h3", { className: "mb-3 font-semibold" }, "Yêu cầu của bạn"), h("p", { className: "whitespace-pre-wrap [overflow-wrap:anywhere]" }, task.request)))),
    ["review", "stopped"].includes(task.situation) ? h("div", { className: "border-t border-line bg-surface [scrollbar-gutter:stable] overflow-y-auto" }, h("div", { className: "mx-auto max-w-3xl space-y-2 px-5 py-3 md:px-10" }, chips(key), h("div", { className: "flex items-end gap-2" }, clip(key),
      field(key, { files: true, placeholder: questions.trim() ? "Trả lời các câu hỏi ở trên" : "Nhắn chỗ cần sửa hoặc việc cần làm thêm", ariaLabel: "Lời nhắn cho Trợ lý", rows: 2, send: reply, className: "block max-h-60 min-h-15 flex-1 resize-y rounded-xl border border-edge bg-canvas px-4 py-2.5 focus:border-brand-ink focus:outline-none" }),
      button("Gửi", reply, "main", icon("send", "size-4"), "min-h-12")))) : null);
}

/* ---- Other pages ---- */

function plain(title, note, ...parts) {
  return h("div", { "data-scroll": tab + person, className: "h-full overflow-y-auto" }, h("div", { className: "mx-auto max-w-4xl space-y-6 px-5 py-8 md:px-10 md:py-10" },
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
const SERVICES = { gmail: { icon: "mail" }, "google-drive": { icon: "hard-drive" }, "meta-ads": { icon: "megaphone" } };
const LINKS = {
  connected: { tone: "done", text: "Đã kết nối" }, needs_sign_in: { tone: "ask", text: "Cần đăng nhập lại" }, error: { tone: "need", text: "Đang lỗi" }, unknown: { tone: "wait", text: "Chưa rõ" },
};
const box = (...children) => h("div", { className: "divide-y divide-line rounded-2xl border border-line bg-surface" }, children);
const ROW = "flex flex-wrap items-center gap-x-4 gap-y-3 p-4 md:px-5";
const section = (title, note, ...children) => h("section", { className: "space-y-3 pt-3" }, h("div", {}, h("h2", { className: "text-lg font-semibold" }, title), note ? h("p", { className: "max-w-prose text-sm text-soft" }, note) : null), children);
const waitingFor = (text) => h("p", { className: "flex items-center gap-3 text-sm text-soft" }, icon("loader-circle", "size-4"), text);
const small = (label, name, run) => h("button", { type: "button", ariaLabel: label, title: label, disabled: busy, onclick: run, className: "grid size-9 shrink-0 place-items-center rounded-lg text-soft transition-colors hover:bg-wait-soft hover:text-text" }, name);
function toggle(on, label, run) {
  return h("button", { type: "button", role: "switch", "aria-checked": String(on), ariaLabel: label, disabled: busy, onclick: run, className: `flex h-7 w-12 shrink-0 items-center rounded-full p-1 transition-colors ${on ? "justify-end bg-brand" : "justify-start bg-edge"}` }, h("span", { className: "size-5 rounded-full bg-white shadow-sm" }));
}

/* What the assistant knows, line by line. The owner's own words replace a line, and count as theirs from then on. */

const FROM_NEXT = "Trợ lý áp dụng từ tin nhắn tiếp theo.";
const source = (one) => (/^https?:/i.test(one) ? "từ Internet" : /^chủ/i.test(one) ? "bạn cho biết" : `từ ${one.split(/[\\/]/).pop()}`);
function fact(area, one) {
  const key = `${area.key} ${one.line}`, open_ = one.kind === "open" || one.kind === "later", close = () => { editing = ""; delete drafts.line; render(true); };
  const save = async (words, text) => { if (await sure(words, `knowledge/${area.key}/change`, { line: one.line, text }, text ? "Đã lưu." : "Đã xóa.")) close(); };
  const remove = () => save({ emoji: "🗑️", title: "Xóa điều này?", yes: "Xóa", danger: true, body: h("p", {}, one.text) }, "");
  const keep_ = () => {
    const text = (drafts.line || "").trim();
    if (!text) return toast("Hãy viết nội dung trước.", "need");
    if (!open_ && text === one.text) return close();
    return save({ emoji: "🧠", title: open_ ? "Lưu câu trả lời này?" : "Lưu thay đổi này?", yes: "Lưu", body: [open_ ? [quote("Câu hỏi", one.text), quote("Bạn trả lời", text)] : change("Nội dung", one.text, text), h("p", {}, FROM_NEXT)] }, text);
  };
  if (editing === key) return h("li", { className: "space-y-2 py-3" }, open_ ? h("p", { className: "font-medium" }, one.text) : null,
    field("line", { rows: 2, ariaLabel: open_ ? "Câu trả lời của bạn" : "Nội dung", placeholder: open_ ? "Viết cả câu, ví dụ: Khách quen được giảm 5%" : "", send: keep_, className: "block w-full resize-y rounded-xl border border-edge bg-canvas px-4 py-2.5 focus:border-brand-ink focus:outline-none" }),
    h("div", { className: "flex justify-end gap-2" }, button("Thôi", close, "plain"), button("Lưu", keep_, "main", icon("check", "size-4"))));
  const edit = () => { editing = key; drafts.line = open_ ? "" : one.text; render(true); document.getElementById("line").focus(); };
  return h("li", { className: "flex items-start gap-2 py-2" }, open_ ? h("span", { className: "mt-1 text-ask" }, icon("circle-help", "size-4")) : null,
    h("p", { className: "min-w-0 flex-1 [overflow-wrap:anywhere]" }, inline(one.text), one.source ? h("span", { className: "block text-xs text-soft", title: one.source }, source(one.source)) : null),
    open_ ? button("Trả lời", edit) : small("Sửa", icon("pencil", "size-4"), edit), small("Xóa", icon("trash-2", "size-4"), remove));
}

function learned(area) {
  const key = "add-" + area.key, add = async () => {
    const text = (drafts[key] || "").trim();
    if (!text) return toast("Hãy viết nội dung trước.", "need");
    if (await sure({ emoji: "🧠", title: "Thêm điều này vào Hiểu biết?", yes: "Thêm", body: [quote(area.title, text), h("p", {}, FROM_NEXT)] }, `knowledge/${area.key}/add`, { text }, "Đã thêm.")) { drafts[key] = ""; render(true); }
  };
  return h("details", { "data-key": area.key, className: "group rounded-2xl border border-line bg-surface open:lg:col-span-2" },
    h("summary", { className: "flex cursor-pointer list-none items-center gap-3 rounded-2xl p-4 hover:bg-subtle" }, h("span", { className: "text-xl", ariaHidden: "true" }, AREAS[area.key] || "📌"), h("span", { className: "min-w-0 flex-1 font-medium" }, area.title),
      area.optional && !area.lines.length ? badge("Không bắt buộc", "wait") : area.enough ? badge("Đủ", "done") : area.lines.length ? badge("Còn thiếu", "ask") : badge("Chưa có", "wait"), h("span", { className: "text-soft transition-transform group-open:rotate-180" }, icon("chevron-down", "size-4"))),
    h("div", { className: "space-y-3 border-t border-line px-5 py-4" }, area.lines.length ? h("ul", { className: "divide-y divide-line" }, area.lines.map((one) => fact(area, one))) : h("p", { className: "text-soft" }, area.ask),
      h("div", { className: "flex items-end gap-2" }, field(key, { rows: 1, ariaLabel: `Thêm vào ${area.title}`, placeholder: "Thêm một điều Trợ lý cần biết", send: add, className: "block min-h-11 flex-1 resize-y rounded-xl border border-line bg-canvas px-4 py-2.5 text-sm focus:border-brand-ink focus:outline-none" }), button("Thêm", add, "line", icon("plus", "size-4"), "min-h-11"))));
}

function proposal(draft) {
  const changes = (all, mark, tone) => all.map((one) => h("li", { className: "flex items-start gap-2" }, h("span", { className: `mt-1 ${tone}` }, mark()), h("span", { className: "min-w-0 [overflow-wrap:anywhere]" }, one.kind === "open" ? "Chưa rõ: " : "", inline(one.text), one.source ? h("span", { className: "block text-xs text-soft", title: one.source }, source(one.source)) : null)));
  const no = () => sure({ emoji: "🗑️", title: "Bỏ bản mới này?", yes: "Bỏ", danger: true, body: h("p", {}, "Những gì Trợ lý vừa tìm hiểu sẽ mất. Hiểu biết đang dùng vẫn giữ nguyên.") }, "knowledge/discard", {}, "Đã bỏ bản mới.");
  const count = (kind) => draft.areas.reduce((all, area) => all + area[kind].length, 0);
  const yes = () => sure({ emoji: "🧠", title: "Lưu và dùng hiểu biết mới?", yes: "Lưu và dùng", body: [h("p", {}, `Có ${count("added")} điều được thêm và ${count("removed")} điều bị bỏ${draft.guidelines ? ", cùng bản hướng dẫn làm việc mới" : ""}. Bạn xem lại từng điều ở trang này trước khi lưu.`), h("p", {}, FROM_NEXT)] }, "knowledge/accept", {}, "Đã lưu hiểu biết mới.");
  return card("Trợ lý có hiểu biết mới chờ bạn xem", h("span", { ariaHidden: "true" }, "🧠"), h("div", { className: "space-y-5" },
    h("p", { className: "text-sm" }, draft.ready ? "Trợ lý chưa dùng những điều này cho đến khi bạn lưu." : "Trợ lý còn đang tìm hiểu, nên bản này có thể chưa đủ. Bạn vẫn lưu trước được."),
    draft.areas.map((area) => h("div", {}, h("h4", { className: "mb-1.5 font-semibold" }, area.title), h("ul", { className: "space-y-1.5" }, changes(area.added, () => icon("plus", "size-4"), "text-done"), changes(area.removed, () => icon("x", "size-4"), "text-need")))),
    draft.guidelines ? h("details", { "data-key": "new-guidelines" }, h("summary", { className: "cursor-pointer font-semibold" }, "Hướng dẫn làm việc mới"), h("div", { className: "pt-3" }, written(draft.guidelines.replace(/^# .*\n/, "")))) : null,
    h("div", { className: "flex flex-wrap justify-end gap-2" }, button("Bỏ bản mới", no, "plain"), button("Lưu và dùng", yes, "main", icon("check", "size-4")))), null, "border-ask-line bg-ask-soft");
}

function guidelines(text) {
  const save = async () => {
    const written_ = drafts.guidelines || "", rows = (one) => one.split("\n").map((row) => row.trim()).filter(Boolean), old = rows(text), new_ = rows(written_);
    const gone = old.filter((row) => !new_.includes(row)), more = new_.filter((row) => !old.includes(row));
    if (await sure({ emoji: "📖", title: "Lưu hướng dẫn làm việc?", yes: "Lưu", body: [gone.length ? quote("Bỏ đi", gone.join("\n")) : null, more.length ? quote("Thêm vào", more.join("\n")) : null,
      gone.length || more.length ? null : h("p", {}, "Lời văn không thêm bớt dòng nào, chỉ có thể khác thứ tự hoặc khoảng trắng."), h("p", {}, FROM_NEXT)] }, "knowledge/guidelines", { text: written_ }, "Đã lưu hướng dẫn.")) { editing = ""; render(true); }
  };
  const mark = h("span", { ariaHidden: "true" }, "📖");
  if (editing === "guidelines") return card("Hướng dẫn làm việc", mark, h("div", { className: "space-y-3" },
    field("guidelines", { rows: 16, ariaLabel: "Hướng dẫn làm việc", send: save, className: "block w-full resize-y rounded-xl border border-edge bg-canvas px-4 py-3 focus:border-brand-ink focus:outline-none" }),
    h("div", { className: "flex justify-end gap-2" }, button("Thôi", () => { editing = ""; render(true); }, "plain"), button("Lưu", save, "main", icon("check", "size-4")))));
  return card("Hướng dẫn làm việc", mark, written(text.replace(/^# .*\n/, "")), small("Sửa hướng dẫn", icon("pencil", "size-4"), () => { editing = "guidelines"; drafts.guidelines = text; render(true); }));
}

/* Automatic replies. Every word here is the owner's: the page never suggests one. */

const AREA = "block w-full resize-y rounded-xl border border-edge bg-canvas px-4 py-2.5 focus:border-brand-ink focus:outline-none";
function replyForm(one) {
  const close = () => { editing = ""; delete drafts.questions; delete drafts.reply; render(true); };
  const save = async () => {
    const questions = (drafts.questions || "").trim(), text = (drafts.reply || "").trim(), asked = one ? one.questions.join("\n") : "";
    if (!questions) return toast("Hãy viết ít nhất một câu khách hay hỏi.", "need");
    if (!text) return toast("Hãy viết câu trả lời.", "need");
    const shown_ = one && (asked !== questions || one.text !== text) ? [change("Khách hỏi", asked, questions), change("Bạn trả lời", one.text, text)] : [quote("Khách hỏi", questions), quote("Bạn trả lời", text)];
    const first = !one || one.text !== text ? h("p", {}, "Trước khi câu này được gửi tự động, bạn vẫn phải duyệt lần đầu.") : null;
    if (await sure({ emoji: "💬", title: one ? "Lưu câu trả lời này?" : "Thêm câu trả lời này?", yes: one ? "Lưu" : "Thêm", body: [shown_, first] }, "replies/save", { id: one ? one.id : "", questions, text }, "Đã lưu.")) { tried = null; close(); await load("replies"); }
  };
  const label = (title, note, input) => h("label", { className: "flex flex-col gap-1.5" }, h("span", { className: "font-medium" }, title), h("span", { className: "text-sm text-soft" }, note), input);
  return h("div", { className: "space-y-4 rounded-2xl border border-brand-ink bg-surface p-4 md:p-5" },
    label("Khách hỏi thế nào?", "Mỗi dòng một cách hỏi. Càng nhiều cách hỏi, Trợ lý nhận ra càng nhiều tin.", field("questions", { rows: 3, placeholder: "Shop có giao hàng tận nơi không?\nShip về tỉnh được không?", send: save, className: AREA })),
    label("Bạn trả lời", "Trợ lý gửi đúng từng chữ bạn viết ở đây.", field("reply", { rows: 4, maxLength: 1000, send: save, className: AREA })),
    h("div", { className: "flex justify-end gap-2" }, button("Thôi", close, "plain"), button("Lưu", save, "main", icon("check", "size-4"))));
}
function replyRow(one) {
  if (editing === "reply " + one.id) return h("li", {}, replyForm(one));
  const save = async (words, path, body, said_) => { if (await sure(words, "replies/" + path, { id: one.id, ...body }, said_)) { tried = null; await load("replies"); } };
  const edit = () => { editing = "reply " + one.id; drafts.questions = one.questions.join("\n"); drafts.reply = one.text; render(true); document.getElementById("reply").focus(); };
  const remove = () => save({ emoji: "🗑️", title: "Xóa câu trả lời này?", yes: "Xóa", danger: true, body: h("p", { className: "whitespace-pre-line" }, one.text) }, "delete", {}, "Đã xóa.");
  const turn = () => save({ emoji: "💬", title: one.on ? "Tắt câu trả lời này?" : "Bật lại câu trả lời này?", yes: one.on ? "Tắt" : "Bật", body: [quote("Khách hỏi", one.questions.join("\n")), quote("Bạn trả lời", one.text),
    h("p", {}, one.on ? "Khi khách hỏi như vậy, tin nhắn sẽ chờ bạn trả lời." : "Trợ lý sẽ lại dùng câu này khi khách hỏi như vậy.")] }, "switch", { on: !one.on }, one.on ? "Đã tắt." : "Đã bật.");
  const state = !one.on ? badge("Đang tắt", "wait") : one.problem ? badge("Cần xem lại", "need") : one.seen ? badge("Đã duyệt lần đầu", "done") : badge("Lần đầu chờ bạn duyệt", "ask");
  return h("li", { className: "space-y-3 rounded-2xl border border-line bg-surface p-4 md:p-5" },
    h("div", { className: "flex items-center gap-2" }, state, h("div", { className: "ml-auto flex shrink-0 items-center gap-1" }, toggle(one.on, `Dùng câu trả lời cho “${one.questions[0]}”`, turn), small("Sửa", icon("pencil", "size-4"), edit), small("Xóa", icon("trash-2", "size-4"), remove))),
    h("ul", { className: "space-y-1" }, one.questions.map((text) => h("li", { className: "font-medium [overflow-wrap:anywhere]" }, text))),
    h("p", { className: "whitespace-pre-line border-l-2 border-line pl-4 text-soft [overflow-wrap:anywhere]" }, one.text), one.problem ? h("p", { className: "text-sm text-need" }, one.problem) : null);
}
function tryReply() {
  const run = async () => { const found = await act("replies/try", { text: drafts.try || "" }); if (found) { tried = found; render(true); } };
  return section("Thử một tin nhắn", "Xem Trợ lý sẽ chọn câu nào. Không có gì được gửi đi.", h("div", { className: "flex gap-2" }, line("try", "", { placeholder: "Ví dụ: ship về Đà Nẵng được ko shop", ariaLabel: "Tin nhắn thử của khách" }, run), button("Thử", run, "line", null, "min-h-11")),
    tried ? h("div", { role: "status", className: `rounded-xl border px-4 py-3 text-sm whitespace-pre-line [overflow-wrap:anywhere] ${TONES[tried.id ? "done" : "wait"].box}` }, tried.id ? tried.text : tried.why) : null);
}

/* Emails and posts for cases the owner names. The words are theirs here too. */

const TEMPLATES = {
  mail: { tab: "replies", emoji: "✉️", name: "mẫu thư", text: "Nội dung thư", example: "Ví dụ: Khách hỏi giờ mở cửa", after: "Trợ lý vẫn hỏi bạn trước khi gửi từng thư.", when: "Tả một trường hợp cụ thể. Thư hỏi thêm ý khác thì Trợ lý không dùng mẫu.", save: "mail-templates/save", remove: "mail-templates/delete",
    title: "Mẫu thư Gmail", note: "Khi một thư đến đúng trường hợp bạn tả, Trợ lý dùng nguyên văn mẫu của bạn. Thư nào cũng chờ bạn đồng ý rồi mới gửi." },
  post: { tab: "page", emoji: "📣", name: "mẫu bài đăng", text: "Nội dung bài", example: "Ví dụ: Thông báo nghỉ lễ", after: "Bài nào cũng chờ bạn đồng ý rồi mới đăng.", when: "Tả một trường hợp cụ thể, để bạn và Trợ lý chọn đúng mẫu.", save: "page/template-save", remove: "page/template-delete",
    title: "Mẫu bài đăng", note: "Khi bạn giao việc đăng bài đúng trường hợp bạn tả, Trợ lý dùng nguyên văn mẫu của bạn." },
};
function templateForm(kind, one) {
  const its = TEMPLATES[kind], case_ = kind + "-case", text_ = kind + "-words";
  const close = () => { editing = ""; delete drafts[case_]; delete drafts[text_]; render(true); };
  const save = async () => {
    const given = (drafts[case_] || "").trim(), text = (drafts[text_] || "").trim();
    if (!given) return toast("Hãy viết trường hợp nào thì dùng mẫu này.", "need");
    if (!text) return toast("Hãy viết nội dung của mẫu.", "need");
    const shown_ = one && (one.case !== given || one.text !== text) ? [change("Khi nào dùng", one.case, given), change(its.text, one.text, text)] : [quote("Khi nào dùng", given), quote(its.text, text)];
    if (await sure({ emoji: its.emoji, title: one ? `Lưu ${its.name} này?` : `Thêm ${its.name} này?`, yes: one ? "Lưu" : "Thêm", body: [shown_, h("p", {}, its.after)] }, its.save, { id: one ? one.id : "", case: given, text }, "Đã lưu.")) { close(); await load(its.tab); }
  };
  return h("div", { className: "space-y-4 rounded-2xl border border-brand-ink bg-surface p-4 md:p-5" },
    LABEL("Khi nào dùng?", its.when, line(case_, "", { maxLength: 200, placeholder: its.example }, save)),
    LABEL(its.text, "Trợ lý dùng đúng từng chữ bạn viết ở đây.", field(text_, { rows: 7, maxLength: 5000, send: save, className: AREA })),
    h("div", { className: "flex justify-end gap-2" }, button("Thôi", close, "plain"), button("Lưu", save, "main", icon("check", "size-4"))));
}
function templateRow(kind, one) {
  const its = TEMPLATES[kind];
  if (editing === `${kind} ${one.id}`) return h("li", {}, templateForm(kind, one));
  const edit = () => { editing = `${kind} ${one.id}`; drafts[kind + "-case"] = one.case; drafts[kind + "-words"] = one.text; render(true); document.getElementById(kind + "-words").focus(); };
  const remove = async () => { if (await sure({ emoji: "🗑️", title: `Xóa ${its.name} này?`, yes: "Xóa", danger: true, body: [quote("Khi nào dùng", one.case), quote(its.text, one.text)] }, its.remove, { id: one.id }, "Đã xóa.")) await load(its.tab); };
  const use = () => { drafts["post-text"] = one.text; render(true); document.getElementById("post-text").focus(); };
  return h("li", { className: "space-y-3 rounded-2xl border border-line bg-surface p-4 md:p-5" },
    h("div", { className: "flex items-center gap-2" }, h("p", { className: "min-w-0 flex-1 font-medium [overflow-wrap:anywhere]" }, one.case), kind === "post" && data.page.connected ? button("Dùng mẫu", use) : null, small(`Sửa ${its.name}`, icon("pencil", "size-4"), edit), small(`Xóa ${its.name}`, icon("trash-2", "size-4"), remove)),
    h("p", { className: "whitespace-pre-line border-l-2 border-line pl-4 text-soft [overflow-wrap:anywhere]" }, one.text));
}
function templates(page, kind) {
  const its = TEMPLATES[kind], add = () => { editing = kind + " new"; drafts[kind + "-case"] = drafts[kind + "-words"] = ""; render(true); document.getElementById(kind + "-case").focus(); };
  return section(its.title, its.note,
    page.templates_problem ? h("p", { className: "text-sm text-need" }, page.templates_problem) : editing === kind + " new" ? templateForm(kind, null) : button(`Thêm ${its.name}`, add, "line", icon("plus", "size-4")),
    page.templates.length ? h("ul", { className: "space-y-3" }, page.templates.map((one) => templateRow(kind, one))) : null);
}

/* The Facebook Page: what customers wrote, what the owner answers, and when the assistant may answer alone. */

let choices = null; // the Pages one key opens, while the owner picks one
const LABEL = (title, note, input) => h("label", { className: "flex flex-col gap-1.5" }, h("span", { className: "font-medium" }, title), note ? h("span", { className: "text-sm text-soft" }, note) : null, input);
const note_ = (tone, ...words) => h("div", { className: `flex items-start gap-3 rounded-xl border px-4 py-3 text-sm ${TONES[tone].box}` }, h("span", { className: TONES[tone].text }, icon("circle-alert")), h("div", { className: "min-w-0 flex-1 space-y-1 whitespace-pre-line [overflow-wrap:anywhere]" }, words));

function connectPage() {
  const secret = (key, name) => h("input", { ...{ type: "password", id: key, value: drafts[key] || "", autocomplete: "off", spellcheck: false, ariaLabel: name, className: LINE }, oninput: (event) => { drafts[key] = event.target.value; } });
  const forget = () => { for (const one of ["fb-key", "fb-app", "fb-secret"]) delete drafts[one]; choices = null; };
  const go_ = async (page) => {
    const given = { key: (drafts["fb-key"] || "").trim(), app: (drafts["fb-app"] || "").trim(), secret: (drafts["fb-secret"] || "").trim(), page: page ? page.id : "" };
    if (!given.key) return toast("Hãy dán khóa truy cập trước.", "need");
    const found = await sure({ emoji: "🔌", title: page ? `Kết nối Page ${page.name}?` : "Kết nối Page Facebook?", yes: "Kết nối", body: [
      h("p", {}, "Sổ việc sẽ đọc tin nhắn và bình luận khách gửi từ lúc này trở đi. Chưa có câu trả lời nào được gửi khi bạn chưa đồng ý."),
      h("p", {}, "Khóa của Page được mã hóa và chỉ lưu trên máy này. App Secret không được lưu lại.")] }, "page/connect", given);
    if (found && found.pages) choices = found.pages;
    else if (found) { forget(); await load("page"); }
    render(true);
  };
  return h("div", { className: "space-y-4 rounded-2xl border border-line bg-surface p-4 md:p-5" },
    h("p", { className: "text-sm text-soft" }, "Người cài đặt làm phần này một lần. Các bước lấy khóa nằm trong file docs/facebook-page.md."),
    LABEL("Khóa truy cập (access token)", "Khóa lấy trong ứng dụng của bạn trên trang developers.facebook.com.", secret("fb-key", "Khóa truy cập")),
    h("div", { className: "grid gap-3 sm:grid-cols-2" }, LABEL("App ID", null, line("fb-app", "", { autocomplete: "off" }, () => go_())), LABEL("App Secret", null, secret("fb-secret", "App Secret"))),
    h("p", { className: "text-sm text-soft" }, "Có App ID và App Secret thì khóa dùng được lâu dài. Nếu để trống, khóa có thể hết hạn sau vài giờ."),
    choices ? h("div", { className: "space-y-2" }, h("p", { className: "font-medium" }, "Tài khoản này có nhiều Page. Bạn muốn dùng Page nào?"), h("div", { className: "flex flex-wrap gap-2" }, choices.map((one) => button(one.name, () => go_(one)))))
      : h("div", { className: "flex justify-end" }, button("Kết nối", () => go_(), "main", icon("plug", "size-4"))));
}

function waitingItem(one) {
  const key = "fb " + one.id;
  if (drafts[key] === undefined) drafts[key] = one.body;
  const send = async () => {
    const text = (drafts[key] || "").trim();
    if (!text) return toast("Hãy viết nội dung trước.", "need");
    const words = one.post ? { emoji: "📣", title: "Đăng bài này lên Page?", yes: "Đăng ngay", body: [quote("Bài đăng", text), one.link ? quote("Đường link", one.link) : null, h("p", {}, "Mọi người sẽ thấy bài này ngay.")] }
      : { emoji: "💬", title: `Gửi cho ${one.person}?`, yes: "Gửi ngay", body: [quote(one.channel, one.text), quote("Bạn trả lời", text)] };
    if (await sure(words, "page/answer", { id: one.id, seen: one.seen, text }, one.post ? "Đã đăng." : "Đã gửi.")) delete drafts[key];
    render(true);
  };
  const skip = () => sure({ emoji: "🗂️", title: one.post ? "Không đăng bài này?" : "Tin này không cần trả lời?", yes: one.post ? "Không đăng" : "Không cần trả lời", danger: one.post, body: quote(one.post ? "Bài đăng" : one.channel, one.post ? drafts[key] : one.text) }, "page/dismiss", { id: one.id }, "Đã bỏ khỏi danh sách chờ.");
  return h("li", { className: "space-y-3 rounded-2xl border border-line bg-surface p-4 md:p-5" },
    h("div", { className: "flex flex-wrap items-center gap-2" }, h("p", { className: "min-w-0 font-semibold [overflow-wrap:anywhere]" }, one.post ? "Bài đăng chờ bạn xem" : one.person), badge(one.post ? "Bài đăng" : one.channel, "wait"), one.late ? badge("Chờ đã lâu", "need") : null,
      h("time", { className: "ml-auto text-sm text-soft" }, one.at ? ago(one.at) : "")),
    one.about ? h("p", { className: "text-sm text-soft [overflow-wrap:anywhere]" }, `Dưới bài: ${one.about}`) : null,
    h("p", { className: "whitespace-pre-line border-l-2 border-line pl-4 [overflow-wrap:anywhere]" }, one.text),
    one.notes.map((text) => h("p", { className: "text-sm text-need [overflow-wrap:anywhere]" }, text)),
    field(key, { rows: one.post ? 6 : 3, maxLength: one.post ? 10000 : 2000, ariaLabel: one.post ? "Nội dung bài đăng" : `Trả lời ${one.person}`, placeholder: "Viết câu trả lời của bạn", send, className: AREA }),
    h("div", { className: "flex flex-wrap justify-end gap-2" }, button(one.post ? "Không đăng" : "Không cần trả lời", skip, "plain"), button(one.post ? "Đăng" : "Gửi", send, "main", icon("send", "size-4"))));
}

function newPost() {
  const send = async () => {
    const text = (drafts["post-text"] || "").trim(), link = (drafts["post-link"] || "").trim();
    if (!text) return toast("Hãy viết nội dung bài trước.", "need");
    if (await sure({ emoji: "📣", title: "Đăng bài này lên Page?", yes: "Đăng ngay", body: [quote("Bài đăng", text), link ? quote("Đường link", link) : null, h("p", {}, "Mọi người sẽ thấy bài này ngay.")] }, "page/publish", { text, link }, "Đã đăng.")) { drafts["post-text"] = drafts["post-link"] = ""; render(true); }
  };
  return section("Đăng bài", "Bạn tự viết, hoặc giao việc “viết bài đăng…” để Trợ lý soạn sẵn. Bài nào cũng chờ bạn đồng ý rồi mới đăng.", h("div", { className: "space-y-3 rounded-2xl border border-line bg-surface p-4 md:p-5" },
    field("post-text", { rows: 4, maxLength: 10000, ariaLabel: "Nội dung bài đăng mới", placeholder: "Nội dung bài đăng", send, className: AREA }), line("post-link", "", { placeholder: "Đường link kèm theo, nếu có", ariaLabel: "Đường link kèm theo" }, send),
    h("div", { className: "flex justify-end" }, button("Đăng", send, "main", icon("send", "size-4")))));
}

function goingLive(page) {
  const off = () => sure({ emoji: "✋", title: "Thôi tự trả lời khách?", yes: "Thôi tự trả lời", danger: true, body: h("p", {}, "Mọi tin nhắn và bình luận sẽ lại chờ bạn. Muốn bật lại, bạn cần duyệt thêm vài câu trả lời trước.") }, "page/live-off", {}, "Trợ lý không tự trả lời nữa.");
  const on = async () => {
    if (await ask({ emoji: "🚀", title: "Cho Trợ lý tự trả lời khách?", yes: "Cho phép", body: [h("p", {}, `Khi khách hỏi đúng câu bạn đã viết sẵn và duyệt lần đầu, Trợ lý gửi ngay câu đó, tối đa ${page.cap} câu mỗi ngày. Tin khác và mọi bài đăng vẫn chờ bạn.`), h("p", {}, "Windows sẽ hiện thêm một hộp để bạn xác nhận lần nữa.")] })) await outside("page/live-on", "Hãy trả lời hộp xác nhận vừa hiện trên màn hình.");
  };
  if (page.live) return section("Tự trả lời", null, h("div", { className: `flex flex-wrap items-center gap-x-4 gap-y-3 rounded-2xl border px-5 py-4 ${TONES.done.box}` }, h("span", { className: TONES.done.text }, icon("send", "size-6")),
    h("div", { className: "min-w-52 flex-1" }, h("p", { className: "font-semibold" }, "Trợ lý đang tự trả lời"), h("p", { className: "text-sm" }, data.sending ? `Chỉ dùng câu bạn đã viết và đã duyệt, tối đa ${page.cap} câu mỗi ngày.` : "Nhưng bạn đang chặn gửi, nên chưa có gì được gửi đi.")), button("Thôi tự trả lời", off, "danger")));
  return section("Tự trả lời", "Khi các mục dưới đây đã đủ, bạn có thể cho Trợ lý tự gửi những câu bạn đã viết sẵn ở trang Trả lời.", progress(page.supervised, page.needed, "câu trả lời bạn đã duyệt và gửi cho khách"),
    h("ul", { className: "space-y-2 text-sm" }, page.checks.map((one) => h("li", { className: "flex items-start gap-2" }, h("span", { className: one.ok ? "text-done" : "text-soft" }, one.ok ? icon("circle-check", "size-5") : icon("square", "size-5")), h("span", {}, one.text, one.ok ? "" : " (chưa có)")))),
    page.ready ? button("Cho phép tự trả lời", on, "main", icon("play", "size-4")) : null);
}

function sentBefore(one) {
  const wrong = () => sure({ emoji: "⚠️", title: "Câu này trả lời sai?", yes: "Câu này sai", danger: true, body: [quote("Khách hỏi", one.text), quote("Trợ lý đã trả lời", one.body), h("p", {}, "Trợ lý sẽ ngừng tự trả lời cho đến khi bạn bật lại. Câu đã gửi vẫn còn trên Facebook, nên bạn hãy tự nhắn lại cho khách.")] }, "page/wrong", { id: one.id }, "Đã ghi nhận. Trợ lý không tự trả lời nữa.");
  return h("li", { className: "space-y-1.5 p-4 md:px-5" }, h("div", { className: "flex flex-wrap items-center gap-2 text-sm text-soft" }, h("span", { className: "font-medium text-text [overflow-wrap:anywhere]" }, one.person), one.channel, one.auto ? badge("Tự trả lời", "work") : null, h("time", { className: "ml-auto" }, moment(one.at))),
    one.text ? h("p", { className: "text-sm text-soft whitespace-pre-line [overflow-wrap:anywhere]" }, one.text) : null, h("p", { className: "whitespace-pre-line [overflow-wrap:anywhere]" }, one.body),
    one.auto && !one.judged ? h("div", { className: "flex justify-end" }, button("Câu này sai", wrong, "plain")) : null);
}

function facebook() {
  const page = pages.page, now_ = data.page;
  if (!page.connected) return plain("Facebook", "Kết nối một Page để đọc tin nhắn, bình luận và đăng bài ngay trong Sổ việc.", connectPage(), templates(page, "post"));
  const disconnect = () => sure({ emoji: "🔌", title: `Ngắt kết nối Page ${page.name}?`, yes: "Ngắt kết nối", danger: true, body: h("p", {}, "Khóa của Page trên máy này sẽ bị xóa. Trợ lý không đọc, trả lời hay đăng gì trên Page nữa. Muốn dùng lại, bạn cần kết nối từ đầu.") }, "page/disconnect", {}, "Đã ngắt kết nối.");
  return plain(page.name, now_.working ? "Đang đọc tin mới trên Page." : now_.checked ? `Đọc tin mới ${ago(now_.checked)}.` : "Chưa đọc tin nào.",
    now_.problem ? note_("need", now_.problem) : null, page.damaged ? note_("need", page.damaged) : null,
    page.uncertain.length ? note_("need", `Chưa rõ Facebook đã nhận nội dung gửi cho ${page.uncertain.join(", ")} hay chưa. Hãy mở Page để kiểm tra. Trợ lý không tự gửi lại.`) : null,
    data.sending ? null : note_("ask", h("p", {}, "Bạn đang chặn gửi, nên chưa trả lời hay đăng bài được."), button("Cho phép gửi", sending)),
    h("div", { className: "flex flex-wrap gap-2" }, button("Đọc tin mới ngay", () => act("page/check", {}, "Đang đọc tin mới."), "line", icon("refresh-cw", "size-4"))),
    section("Chờ bạn trả lời", null, page.waiting.length ? h("ul", { className: "space-y-3" }, page.waiting.map(waitingItem)) : h("p", { className: "text-soft" }, "Không có tin nào đang chờ.")),
    newPost(), templates(page, "post"), goingLive(page),
    page.recent.length ? section("Đã gửi gần đây", null, h("ul", { className: "divide-y divide-line rounded-2xl border border-line bg-surface" }, page.recent.map(sentBefore))) : null,
    section("Kết nối", "Trợ lý chỉ đọc tin mới khi máy và Trợ lý đang mở. Việc này không dùng hạn mức Claude.",
      choose("page-watch", "Tự đọc tin mới", page.choices, page.minutes, (one, words) => sure({ emoji: "💬", title: one ? `Đọc tin mới ${words.toLowerCase()}?` : "Thôi tự đọc tin mới?", yes: "Lưu", body: change("Đọc tin mới trên Page", every(page.minutes), words) }, "page/watch", { minutes: one }, "Đã lưu.")),
      page.missing.length ? note_("ask", h("p", {}, "Khóa này còn thiếu quyền:"), page.missing.map((one) => h("p", {}, one))) : null,
      button("Ngắt kết nối", disconnect, "line", icon("plug", "size-4"))));
}

/* Customers: who is waiting, and the messages the assistant suggests. The owner sends every message. */

let seek = "", onlyWaiting = false;
const FIELD = "block w-full resize-y rounded-xl border border-edge bg-canvas px-4 py-2.5 focus:border-brand-ink focus:outline-none";
const copied = async (text, words) => { try { await navigator.clipboard.writeText(text); toast(words); } catch { toast("Trình duyệt không cho chép. Hãy bôi đen rồi chép.", "need"); } };
const handOver = (text) => { drafts.new = text; chosen = ""; phone = "detail"; open("work"); const place = document.getElementById("new"); place.focus(); place.setSelectionRange(text.length, text.length); };
const blank_ = (emoji, title, note, tool) => h("div", { className: "rounded-2xl border border-dashed border-edge px-6 py-14 text-center" }, h("p", { className: "text-3xl", ariaHidden: "true" }, emoji), h("p", { className: "mt-3 font-semibold" }, title), h("p", { className: "mx-auto max-w-prose text-soft" }, note), tool ? h("div", { className: "mt-5" }, tool) : null);
const plainly = (text) => text.normalize("NFD").replace(/\p{M}/gu, "").replace(/đ/gi, "d").toLowerCase();

function customers() {
  const page = pages.customers, one = page.customers.find((it) => it.id === person);
  if (one) return customer(one);
  const waiting_ = page.customers.filter((it) => it.waiting.length || it.drafts.length).length;
  const visible = page.customers.filter((it) => (!onlyWaiting || it.waiting.length || it.drafts.length) && plainly(`${it.name} ${it.company} ${it.country}`).includes(plainly(seek)));
  const pick = (text, on, value) => h("button", { type: "button", "aria-pressed": String(on), onclick: () => { onlyWaiting = value; render(true); }, className: `min-h-9 rounded-full border px-3.5 text-sm font-medium transition-colors ${on ? "border-brand-ink bg-brand-soft text-brand-ink" : "border-line text-soft hover:border-edge hover:text-text"}` }, text);
  const tell = button("Kể về một khách", () => handOver("Ghi lại khách hàng: "), "main", icon("plus", "size-4"));
  return plain("Khách hàng", "Trợ lý ghi lại những gì bạn kể về từng khách và nhắc khi cần liên lạc lại. Bạn tự nhắn cho khách.",
    page.damaged.length ? note_("need", `Không đọc được ${page.damaged.join(", ")}. Hãy giữ nguyên file đó và nhờ Trợ lý xem giúp.`) : null,
    page.customers.length ? h("div", { className: "flex flex-wrap items-center gap-2" }, pick(`Tất cả (${page.customers.length})`, !onlyWaiting, false), pick(`Cần để ý (${waiting_})`, onlyWaiting, true),
      h("input", { type: "search", id: "seek", value: seek, placeholder: "Tìm theo tên, công ty, quốc gia", ariaLabel: "Tìm khách hàng", oninput: (event) => { seek = event.target.value; if (!composing) render(true); }, className: "min-h-9 min-w-52 flex-1 rounded-full border border-edge bg-canvas px-4 text-sm focus:border-brand-ink focus:outline-none" }), tell) : null,
    visible.length ? h("ul", { className: "space-y-2" }, visible.map((it) => h("li", {}, h("button", { type: "button", id: it.id, onclick: () => { person = it.id; editing = ""; render(true); },
      className: `block w-full rounded-2xl border bg-surface p-4 text-left transition-colors hover:border-edge hover:bg-subtle md:px-5 ${it.due ? "border-need-line" : "border-line"}` },
      h("span", { className: "flex flex-wrap items-center gap-2" }, h("span", { className: "font-semibold [overflow-wrap:anywhere]" }, it.name), h("span", { className: "min-w-0 text-sm text-soft [overflow-wrap:anywhere]" }, [it.company, it.country].filter(Boolean).join(", ")),
        h("span", { className: "ml-auto flex flex-wrap gap-1.5" }, it.drafts.length ? badge(`${it.drafts.length} tin chờ gửi`, "ask") : null, badge(it.stage, "wait"))),
      it.waiting.map((text) => h("span", { className: `mt-1.5 flex items-start gap-2 text-sm ${it.due ? "text-need" : "text-soft"}` }, h("span", { className: "mt-0.5" }, icon("clock", "size-4")), text)),
      !it.waiting.length && it.next ? h("span", { className: "mt-1.5 flex items-start gap-2 text-sm text-soft" }, h("span", { className: "mt-0.5" }, icon("calendar", "size-4")), `Hẹn ${day(it.next.date)}: ${it.next.what}`) : null))))
      : page.customers.length ? h("p", { className: "py-10 text-center text-soft" }, "Không có khách nào khớp.")
        : blank_("🤝", "Chưa ghi khách nào", "Kể một câu, ví dụ “Chị Anna bên Đức vừa xin 2 gói mẫu qua WhatsApp”, hoặc gửi kèm ảnh chụp đoạn trò chuyện.", tell));
}

function customer(one) {
  const back = () => { person = ""; editing = ""; render(true); }, first = one.waiting.length ? one.waiting : [];
  const remove = async () => {
    if (await sure({ emoji: "🗑️", title: `Xóa ${one.name}?`, yes: "Xóa hẳn", danger: true, body: h("p", {}, "Mọi điều đã ghi về khách này sẽ bị xóa, gồm lịch sử trao đổi, mẫu đã gửi và tin nhắn đang chờ. Không lấy lại được.") }, "customers/delete", { id: one.id }, "Đã xóa khách hàng.")) back();
  };
  const finish = () => sure({ emoji: "✅", title: "Xong việc đã hẹn?", yes: "Đã xong", body: [quote(`Hẹn ngày ${day(one.next.date)}`, one.next.what), h("p", {}, "Trợ lý sẽ thôi nhắc việc này.")] }, "customers/next", { id: one.id }, "Đã xong việc hẹn.");
  const meet = () => { editing = "next"; drafts["next-date"] = one.next && !one.due ? one.next.date : later(3); drafts["next-what"] = one.next ? one.next.what : ""; render(true); document.getElementById("next-what").focus(); };
  const keep_ = async () => {
    const date = drafts["next-date"] || "", what = (drafts["next-what"] || "").trim();
    if (!date || !what) return toast("Hãy chọn ngày và viết việc cần làm.", "need");
    if (await sure({ emoji: "📅", title: "Lưu ngày hẹn này?", yes: "Lưu", body: [quote("Ngày", day(date)), quote("Việc cần làm", what)] }, "customers/next", { id: one.id, date, what }, "Đã lưu ngày hẹn.")) { editing = ""; render(true); }
  };
  return plain(one.name, [one.company, one.country, one.language && `dùng ${one.language}`].filter(Boolean).join(", ") || null,
    h("div", { className: "flex flex-wrap items-center gap-2" }, button("Danh sách", back, "plain", icon("arrow-left", "size-4")), badge(one.stage, "wait"),
      h("div", { className: "ml-auto flex items-center gap-2" }, button("Nhờ soạn tin nhắn", () => handOver(`Soạn tin nhắn cho khách ${one.name}: `), "main", icon("pencil", "size-4")), trash("Xóa khách này", remove))),
    first.length ? note_(one.due ? "need" : "ask", first.map((text) => h("p", {}, text))) : null,
    one.drafts.map((item) => suggestion(one, item)),
    editing === "next" ? card("Hẹn liên lạc lại", icon("calendar"), h("div", { className: "space-y-3" },
      h("input", { type: "date", id: "next-date", ariaLabel: "Ngày hẹn", min: later(0), value: drafts["next-date"], onchange: (event) => { drafts["next-date"] = event.target.value; }, className: LINE }),
      line("next-what", "", { placeholder: "Việc cần làm, ví dụ: hỏi ý kiến về mẫu", ariaLabel: "Việc cần làm" }, keep_),
      h("div", { className: "flex justify-end gap-2" }, button("Thôi", () => { editing = ""; render(true); }, "plain"), button("Lưu", keep_, "main", icon("check", "size-4")))))
      : card("Hẹn liên lạc lại", icon("calendar"), h("div", { className: "flex flex-wrap items-center gap-3" }, h("p", { className: "min-w-52 flex-1 [overflow-wrap:anywhere]" }, one.next ? [h("strong", { className: "font-semibold" }, day(one.next.date)), `: ${one.next.what}`] : "Chưa hẹn ngày nào."),
        one.next ? button("Đã xong", finish, "line", icon("check", "size-4")) : null, button(one.next ? "Đổi ngày" : "Đặt ngày", meet, "line"))),
    one.reach.length ? card("Liên lạc", icon("message-circle"), h("ul", { className: "divide-y divide-line" }, one.reach.map((it) => h("li", { className: "flex items-center gap-3 py-2" }, h("span", { className: "w-24 shrink-0 text-sm text-soft first-letter:uppercase" }, it.channel), h("span", { className: "min-w-0 flex-1 [overflow-wrap:anywhere]" }, it.address), small(`Chép địa chỉ ${it.channel}`, icon("copy", "size-4"), () => copied(it.address, "Đã chép.")))))) : null,
    one.facts.length ? card("Điều cần nhớ", h("span", { ariaHidden: "true" }, "💡"), h("ul", { className: "list-disc space-y-1 pl-5" }, one.facts.map((it) => h("li", { className: "[overflow-wrap:anywhere]" }, it.text)))) : null,
    one.samples.length ? card("Mẫu đã gửi", h("span", { ariaHidden: "true" }, "📦"), h("ul", { className: "divide-y divide-line" }, one.samples.map((it) => h("li", { className: "py-2.5" }, h("p", { className: "font-medium [overflow-wrap:anywhere]" }, it.what),
      h("p", { className: "text-sm text-soft [overflow-wrap:anywhere]" }, [`Gửi ${day(it.sent)}`, it.by, it.code && `mã vận đơn ${it.code}`, it.arrived ? `khách nhận ${day(it.arrived)}` : "chưa biết đã nhận chưa"].filter(Boolean).join(", "), "."), it.opinion ? h("p", { className: "text-sm [overflow-wrap:anywhere]" }, `Ý kiến: ${it.opinion}`) : null)))) : null,
    card("Đã trao đổi", h("span", { ariaHidden: "true" }, "💬"), one.history.length ? h("ul", { className: "space-y-3" }, one.history.map((it) => h("li", { className: `rounded-xl border px-4 py-3 ${it.ours ? "ml-6 border-work-line bg-work-soft md:ml-16" : "mr-6 border-line bg-subtle md:mr-16"}` },
      h("p", { className: "mb-1 text-xs text-soft" }, `${it.who}, ${it.channel}, ${day(it.date)}`), h("p", { className: "whitespace-pre-line [overflow-wrap:anywhere]" }, it.text)))) : h("p", { className: "text-soft" }, "Chưa ghi lần trao đổi nào."),
      button("Kể thêm", () => handOver(`Ghi thêm về khách ${one.name}: `), "plain", icon("plus", "size-4"))));
}

/** One message the assistant wrote. What the owner changes here is what is copied, and what is kept as sent. */
function suggestion(one, item) {
  const key = "message-" + item.id, text = () => (drafts[key] ?? item.text).trim();
  drafts[key] ??= item.text;
  const sent = () => (text() ? sure({ emoji: "📨", title: `Bạn đã gửi tin này qua ${item.channel}?`, yes: "Tôi đã gửi", body: [quote("Lời đã gửi", text()), h("p", {}, "Tin sẽ được lưu vào lịch sử của khách. Trợ lý không tự gửi gì."), one.due ? h("p", {}, "Việc đã hẹn cũng được coi là xong.") : null] },
    "customers/sent", { id: one.id, draft: item.id, text: text() }, "Đã lưu vào lịch sử.") : toast("Tin nhắn đang trống.", "need"));
  const drop = () => sure({ emoji: "🗑️", title: "Bỏ tin nhắn này?", yes: "Bỏ", danger: true, body: [quote("Tin nhắn", text()), h("p", {}, "Khách chưa nhận được gì.")] }, "customers/drop", { id: one.id, draft: item.id }, "Đã bỏ tin nhắn.");
  return card(item.purpose, h("span", { ariaHidden: "true" }, "✍️"), h("div", { className: "space-y-3" },
    field(key, { rows: Math.min(12, item.text.split("\n").length + 2), ariaLabel: `Tin nhắn: ${item.purpose}`, send: () => copied(text(), "Đã chép."), className: FIELD }),
    item.meaning ? h("div", { className: "rounded-xl bg-subtle px-4 py-3" }, h("p", { className: "mb-1 text-xs font-semibold text-soft" }, "Nghĩa tiếng Việt của bản Trợ lý soạn"), h("p", { className: "text-sm whitespace-pre-line [overflow-wrap:anywhere]" }, item.meaning)) : null,
    h("div", { className: "flex flex-wrap items-center justify-end gap-2" }, button("Bỏ", drop, "plain"), button("Tôi đã gửi", sent, "line", icon("check", "size-4")), button("Chép", () => copied(text(), `Đã chép. Hãy dán vào ${item.channel}.`), "main", icon("copy", "size-4")))),
    badge(`Gửi qua ${item.channel}`, "ask"), "border-ask-line bg-surface");
}

/* Expenses: what was spent each month, and which papers are missing. The assistant writes them down; this page only shows them. */

let month = "", onlyGaps = false;
const dong = (value) => `${value.toLocaleString("vi-VN")} đ`;

function expenses() {
  const page = pages.expenses, tell = button("Báo một khoản chi", () => handOver("Ghi khoản chi: "), "main", icon("plus", "size-4"));
  if (page.problem) return plain("Chi phí", null, note_("need", page.problem));
  if (!page.months.length) return plain("Chi phí", "Trợ lý ghi từng khoản chi, giữ giấy tờ và cho biết còn thiếu gì.", blank_("🧾", "Chưa ghi khoản chi nào", "Báo ngay khi vừa chi, ví dụ “Hôm nay đổ xăng 1.200.000đ, trả tiền mặt”, và gửi kèm hóa đơn.", tell));
  const at = Math.max(page.months.findIndex((one) => one.month === month), 0), now_ = page.months[at], [year, number] = now_.month.split("-");
  const turn = (to) => { month = page.months[to].month; render(true); }, bad = (one) => one.missing.length || one.warnings.length;
  const visible = now_.items.filter((one) => !onlyGaps || bad(one)), top = Math.max(...now_.kinds.map((one) => one.total), 1);
  const tile = (title, value, tone) => h("div", { className: `rounded-2xl border p-4 ${tone ? TONES[tone].box : "border-line bg-surface"}` }, h("p", { className: "text-sm text-soft" }, title), h("p", { className: `mt-1 text-xl font-semibold tabular-nums ${tone ? TONES[tone].text : ""}` }, value));
  const bar = (one) => { const fill_ = h("div", { className: "h-full rounded-full bg-brand" }); fill_.style.width = `${Math.max((one.total / top) * 100, 1)}%`; return h("li", {}, h("p", { className: "mb-1 flex justify-between gap-4 text-sm" }, h("span", {}, one.title), h("span", { className: "whitespace-nowrap tabular-nums" }, dong(one.total))), h("div", { className: "h-2 overflow-hidden rounded-full bg-wait-soft" }, fill_)); };
  return plain("Chi phí", "Trợ lý ghi từng khoản chi, giữ giấy tờ và cho biết còn thiếu gì. Người phụ trách kế toán quyết định khoản nào được tính.",
    h("div", { className: "flex flex-wrap items-center gap-2" }, h("button", { type: "button", id: "month-before", disabled: at === page.months.length - 1, ariaLabel: "Tháng trước", title: "Tháng trước", onclick: () => turn(at + 1), className: "grid size-10 place-items-center rounded-lg text-soft hover:bg-wait-soft disabled:opacity-30" }, icon("arrow-left", "size-4")),
      h("h2", { className: "min-w-32 text-center font-semibold" }, `Tháng ${Number(number)}/${year}`),
      h("button", { type: "button", id: "month-after", disabled: at === 0, ariaLabel: "Tháng sau", title: "Tháng sau", onclick: () => turn(at - 1), className: "grid size-10 place-items-center rounded-lg text-soft hover:bg-wait-soft disabled:opacity-30" }, icon("arrow-right", "size-4")),
      h("div", { className: "ml-auto flex flex-wrap gap-2" }, button("Nhờ cộng ra Excel", () => handOver(`Cộng chi phí tháng ${Number(number)}/${year} và làm file Excel cho tôi.`), "line", icon("file-text", "size-4")), tell)),
    h("div", { className: "grid gap-2 sm:grid-cols-3" }, tile(`Đã chi, ${now_.count} khoản`, dong(now_.total)), tile("Còn thiếu giấy tờ", `${now_.gaps} khoản`, now_.gaps ? "need" : "done"), tile("Cần xem lại", `${now_.look} khoản`, now_.look ? "ask" : "done")),
    now_.kinds.length ? card("Theo loại", h("span", { ariaHidden: "true" }, "📊"), h("ul", { className: "space-y-3" }, now_.kinds.map(bar))) : null,
    h("div", { className: "flex items-center justify-between gap-3 pt-2" }, h("h2", { className: "text-lg font-semibold" }, "Từng khoản"), h("label", { className: "flex items-center gap-3 text-sm text-soft" }, "Chỉ khoản còn vướng", toggle(onlyGaps, "Chỉ khoản còn vướng", () => { onlyGaps = !onlyGaps; render(true); }))),
    visible.length ? h("ul", { className: "space-y-2" }, visible.map(spending)) : h("p", { className: "py-10 text-center text-soft" }, "Tháng này không còn khoản nào vướng."));
}

function spending(one) {
  const state = one.cancelled ? badge("Đã hủy", "wait") : one.missing.length ? badge(`Thiếu ${one.missing.length} giấy tờ`, "need") : badge("Đủ giấy tờ", "done", icon("check", "size-3.5"));
  return h("li", { className: "rounded-2xl border border-line bg-surface p-4 md:px-5" },
    h("div", { className: "flex flex-wrap items-start gap-x-4 gap-y-1" }, h("div", { className: "min-w-48 flex-1" }, h("p", { className: `font-semibold [overflow-wrap:anywhere] ${one.cancelled ? "text-soft line-through" : ""}` }, one.what), h("p", { className: "text-sm text-soft [overflow-wrap:anywhere]" }, `${day(one.date)}, ${one.payee}, ${one.paid}`)),
      h("p", { className: `font-semibold whitespace-nowrap tabular-nums ${one.cancelled ? "text-soft line-through" : ""}` }, dong(one.amount))),
    h("div", { className: "mt-2 flex flex-wrap items-center gap-1.5" }, badge(one.kind, "wait"), state, one.warnings.length ? badge("Cần xem lại", "ask") : null, !one.counted && !one.cancelled ? badge("Không cộng vào chi phí", "wait") : null,
      h("div", { className: "ml-auto flex gap-1" }, one.cancelled ? null : button("Bổ sung", () => handOver(`Bổ sung cho khoản chi ${one.id} (${one.what}, ${day(one.date)}): `), "plain", icon("paperclip", "size-4")), button("Mở thư mục", () => act("expenses/folder", { id: one.id }), "plain", icon("folder-open", "size-4")))),
    one.cancelled ? h("p", { className: "mt-2 text-sm text-soft" }, `Lý do hủy: ${one.cancelled}`) : null,
    one.missing.length ? h("div", { className: "mt-3 text-sm" }, h("p", { className: "font-medium text-need" }, "Còn thiếu"), h("ul", { className: "list-disc pl-5" }, one.missing.map((text) => h("li", {}, text)))) : null,
    one.warnings.length ? h("div", { className: "mt-3 text-sm" }, h("p", { className: "font-medium text-ask" }, "Cần xem lại"), h("ul", { className: "list-disc pl-5 [overflow-wrap:anywhere]" }, one.warnings.map((text) => h("li", {}, text)))) : null);
}

/* What the plan allows. */

function meter(title, given) {
  if (!given) return null;
  const percent = Math.min(Math.round(given.used_percentage), 100), bar = h("div", { className: `h-full rounded-full ${percent >= 90 ? "bg-need" : percent >= 75 ? "bg-ask" : "bg-brand"}` });
  bar.style.width = `${percent}%`;
  const until = given.resets_at && new Date(given.resets_at * 1000);
  return h("div", { className: "p-4 md:px-5" }, h("p", { className: "mb-2 flex justify-between gap-4" }, h("span", { className: "font-medium" }, title), h("span", { className: "tabular-nums" }, `Đã dùng ${percent}%`)),
    h("div", { className: "h-2 overflow-hidden rounded-full bg-wait-soft", role: "img", ariaLabel: `${title}: đã dùng ${percent}%` }, bar),
    until ? h("p", { className: "mt-2 text-sm text-soft" }, `Có hạn mức mới lúc ${until.toLocaleTimeString("vi-VN", { hour: "2-digit", minute: "2-digit" })}, ${until.toLocaleDateString("vi-VN", { weekday: "long", day: "numeric", month: "numeric" }).toLowerCase()}.`) : null);
}

/** A row of choices, one of them in use. */
function choose(key, title, all, used, pick) {
  return h("div", { role: "radiogroup", ariaLabel: title, className: "flex flex-wrap gap-2" }, all.map((one) => { const on = one === used, words = every(one); return h("button", { type: "button", role: "radio", id: `${key}-${one}`, "aria-checked": String(on), disabled: busy, onclick: () => on || pick(one, words),
    className: `min-h-9 rounded-full border px-3.5 text-sm font-medium transition-colors ${on ? "border-brand-ink bg-brand-soft text-brand-ink" : "border-line text-soft hover:border-edge hover:text-text"}` }, words); }));
}
const every = (minutes) => (!minutes ? "Không tự kiểm tra" : minutes < 60 ? `Mỗi ${minutes} phút` : `Mỗi ${minutes / 60} giờ`);

function models() {
  const page = pages.claude, saved = pages.settings.model;
  if (!page) return waitingFor("Đang hỏi Claude Code, mất vài giây.");
  if (!page.models.length) return h("p", { className: "text-sm text-soft" }, page.version ? "Chưa hỏi được danh sách từ Claude Code. Trợ lý vẫn chạy với lựa chọn hiện tại." : "Máy chưa có Claude Code. Hãy chạy lại .\\setup.cmd.");
  const all = page.models.some((one) => one.value === saved) ? page.models : [...page.models, { value: saved, name: saved, note: "Đang dùng, nhưng không còn trong danh sách của gói." }];
  return h("div", { role: "radiogroup", ariaLabel: "Mô hình Claude", className: "grid gap-2 sm:grid-cols-2" }, all.map((one) => { const on = one.value === saved; return h("button", { type: "button", role: "radio", id: "model-" + one.value, "aria-checked": String(on), disabled: busy,
    onclick: () => on || sure({ emoji: "🧠", title: `Dùng ${one.value ? one.name : "mô hình Claude tự chọn"}?`, yes: "Đổi mô hình", body: [one.note ? h("p", {}, one.note) : null, h("p", {}, "Lựa chọn này áp dụng từ tin nhắn tiếp theo, cho cả trò chuyện và công việc.")] }, "settings/model", { value: one.value }, `Từ tin nhắn tiếp theo, Trợ lý dùng ${one.value ? one.name : "mô hình Claude tự chọn"}.`),
    className: `flex items-start gap-3 rounded-xl border bg-surface px-4 py-3 text-left transition-colors ${on ? "border-brand-ink ring-1 ring-brand-ink" : "border-line hover:border-edge"}` },
    h("span", { className: "min-w-0 flex-1" }, h("span", { className: "block font-medium" }, one.name), one.note ? h("span", { className: "block text-sm text-soft" }, one.note) : null), on ? h("span", { className: "text-brand-ink" }, icon("check")) : null); }));
}

const PAGES = {
  chat,
  work() {
    const task = data.tasks.find((one) => one.id === chosen);
    const back = h("button", { type: "button", onclick: () => { phone = "list"; render(true); }, className: "flex min-h-12 items-center gap-2 border-b border-line bg-surface px-4 text-sm font-semibold md:hidden" }, icon("arrow-left", "size-4"), "Danh sách việc");
    return h("div", { className: "grid h-full md:grid-cols-[20rem_minmax(0,1fr)] lg:grid-cols-[23rem_minmax(0,1fr)]" }, list(),
      h("div", { className: `min-h-0 min-w-0 flex-col ${phone === "list" ? "hidden md:flex" : "flex"}` }, back, h("div", { className: "min-h-0 flex-1" }, task ? detail(task) : h("div", { "data-scroll": "new", className: "h-full overflow-y-auto" }, compose()))));
  },
  knowledge() {
    const page = pages.knowledge, enough = page.areas.filter((one) => one.enough).length;
    const note = page.ready ? "Đủ để làm việc. Bạn sửa trực tiếp ở dưới, hoặc nhờ Trợ lý tìm hiểu lại."
      : page.started ? "Còn vài điểm chưa rõ. Bạn điền thêm ở dưới, hoặc để Trợ lý hỏi bạn." : "Trợ lý chưa biết gì. Nó sẽ đọc tài liệu bạn cho phép và hỏi bạn vài câu.";
    return plain("Trợ lý hiểu gì về bạn", note, page.draft ? proposal(page.draft) : null, progress(enough, page.areas.length, "phần đã đủ hiểu biết"),
      button(page.started ? "Nhờ Trợ lý tìm hiểu thêm" : "Bắt đầu tìm hiểu", () => say("/learn"), page.ready ? "line" : "main", icon("message-circle", "size-4")),
      page.guidelines ? guidelines(page.guidelines) : null,
      h("div", { className: "grid grid-flow-row-dense items-start gap-3 lg:grid-cols-2" }, page.areas.map(learned)));
  },
  replies() {
    const page = pages.replies, add = () => { editing = "reply new"; drafts.questions = drafts.reply = ""; render(true); document.getElementById("questions").focus(); };
    if (page.problem) return plain("Trả lời tự động", null, h("div", { className: `flex items-start gap-3 rounded-xl border px-4 py-3 text-sm ${TONES.need.box}` }, h("span", { className: "text-need" }, icon("circle-alert")), page.problem), templates(page, "mail"));
    return plain("Trả lời tự động", "Bạn viết sẵn câu trả lời cho những câu khách hay hỏi. Trợ lý không tự viết và không sửa lời của bạn.",
      data.page.live ? null : note_("ask", data.page.connected ? "Mọi câu trả lời còn chờ bạn duyệt. Khi đã đủ điều kiện, bạn bật tự trả lời ở trang Facebook." : "Page Facebook chưa kết nối, nên hiện chưa có câu nào đến tay khách. Bạn kết nối ở trang Facebook."),
      editing === "reply new" ? replyForm(null) : button("Thêm câu trả lời", add, "main", icon("plus", "size-4")),
      page.replies.length ? h("ul", { className: "space-y-3" }, page.replies.map(replyRow)) : editing ? null : h("div", { className: "rounded-2xl border border-dashed border-edge px-6 py-14 text-center" }, h("p", { className: "text-3xl", ariaHidden: "true" }, "💬"), h("p", { className: "mt-3 font-semibold" }, "Chưa có câu trả lời nào"), h("p", { className: "text-soft" }, "Mọi tin nhắn của khách đều chờ bạn.")),
      page.replies.length ? tryReply() : null, templates(page, "mail"));
  },
  page: facebook,
  customers,
  expenses,
  connections() {
    const { asked, services, others } = pages.connections;
    const link = (title, body, more) => sure({ emoji: "🔌", title: `Kết nối ${title}?`, yes: "Kết nối", body: [more, h("p", {}, "Trang đăng nhập sẽ mở trong trình duyệt. Kết nối xong, Trợ lý dùng dịch vụ này bằng tài khoản của bạn, và vẫn hỏi trước khi gửi hoặc thay đổi.")] }, "connect", body);
    const add = async () => {
      const service = (drafts["service-name"] || "").trim(), url = (drafts["service-url"] || "").trim();
      if (!service || !url) return toast("Hãy điền cả tên và địa chỉ của dịch vụ.", "need");
      if (await link(service, { service, url }, quote("Địa chỉ", url))) drafts["service-name"] = drafts["service-url"] = "";
    };
    const row_ = (picture_, title, note, state, tool) => h("li", { className: ROW }, h("span", { className: `grid size-10 shrink-0 place-items-center rounded-lg ${state === "connected" ? "bg-done-soft text-done" : "bg-wait-soft text-wait"}` }, picture_),
      h("div", { className: "min-w-40 flex-1" }, h("p", { className: "font-semibold [overflow-wrap:anywhere]" }, title), note ? h("p", { className: "text-sm text-soft" }, note) : null), LINKS[state] ? badge(LINKS[state].text, LINKS[state].tone) : null, tool);
    const again = button("Kiểm tra lại", () => open("connections"), "line", icon("refresh-cw", "size-4"));
    return plain("Kết nối", "Trợ lý làm việc trong những dịch vụ này bằng tài khoản của bạn. Khi muốn gửi hoặc thay đổi, nó luôn hỏi bạn trước.",
      asked ? null : h("div", { className: `flex items-start gap-3 rounded-xl border px-4 py-3 text-sm ${TONES.need.box}` }, h("span", { className: "text-need" }, icon("circle-alert")), "Chưa hỏi được Claude Code, nên chưa biết dịch vụ nào đang kết nối. Hãy bấm Kiểm tra lại."),
      section("Dịch vụ thường dùng", null, h("ul", { className: "divide-y divide-line rounded-2xl border border-line bg-surface" }, services.map((one) => row_(icon(SERVICES[one.key].icon), one.title, `Dùng để ${one.use}.`, one.state,
        one.state === "connected" ? null : button("Kết nối", () => link(one.title, { service: one.key }, h("p", {}, `Dùng để ${one.use}.`)), "main", icon("plug", "size-4")))))),
      others.length ? section("Dịch vụ khác của bạn", null, h("ul", { className: "divide-y divide-line rounded-2xl border border-line bg-surface" }, others.map((one) => row_(icon("plug"), one.name, null, one.state, null)))) : null,
      h("div", { className: "flex flex-wrap gap-2" }, again, button("Quản lý trên claude.ai", () => act("connections-page", {}, "Đã mở trang của Claude trong trình duyệt."), "line", icon("external-link", "size-4"))),
      h("details", { "data-key": "add-service", className: "group rounded-2xl border border-line bg-surface" }, h("summary", { className: "flex cursor-pointer list-none items-center gap-3 rounded-2xl p-4 font-semibold hover:bg-subtle md:px-5" }, icon("plus"), "Thêm dịch vụ khác", h("span", { className: "ml-auto text-soft transition-transform group-open:rotate-180" }, icon("chevron-down", "size-4"))),
        h("div", { className: "space-y-3 border-t border-line p-4 md:px-5" }, h("p", { className: "max-w-prose text-sm text-soft" }, "Nhiều dịch vụ có sẵn trong danh sách trên claude.ai. Chỉ dùng phần này khi dịch vụ cho bạn một địa chỉ MCP riêng, và khi bạn tin tưởng nơi cung cấp."),
          h("div", { className: "grid gap-2 sm:grid-cols-[12rem_1fr_auto]" }, line("service-name", "", { placeholder: "Tên, ví dụ slack", ariaLabel: "Tên dịch vụ" }, add), line("service-url", "", { placeholder: "https://…", ariaLabel: "Địa chỉ MCP" }, add), button("Kết nối", add, "line", icon("plug", "size-4"), "min-h-11")))));
  },
  settings() {
    const page = pages.settings, claude = pages.claude;
    const profile = async () => {
      const name = (drafts.name ?? page.name).trim(), work = (drafts.work ?? page.work).trim();
      if (name === page.name && work === page.work) return toast("Bạn chưa đổi gì.", "ask");
      if (await sure({ emoji: "👤", title: "Lưu thông tin về bạn?", yes: "Lưu", body: [change("Tên của bạn", page.name, name), change("Công việc", page.work, work)] }, "settings/profile", { name, work }, "Đã lưu.")) { delete drafts.name; delete drafts.work; render(true); }
    };
    const allow = async (given) => {
      const folder = given.trim();
      if (!folder) return toast("Hãy chọn hoặc dán đường dẫn một thư mục.", "need");
      if (await sure({ emoji: "📁", title: "Cho Trợ lý xem thư mục này?", yes: "Cho phép xem", body: [quote("Thư mục", folder), h("p", {}, "Trợ lý sẽ tìm và đọc được tài liệu trong đó. Tài liệu nào được đọc thì nội dung sẽ được gửi đến Claude để xử lý.")] }, "settings/allow-folder", { folder }, "Đã cho phép xem thư mục này.")) { drafts.folder = ""; render(true); }
    };
    const pick = async () => { const found = await outside("settings/pick-folder", "Hãy chọn trong hộp vừa mở trên màn hình."); if (found && found.folder) await allow(found.folder); };
    const forbid = (folder) => sure({ emoji: "📁", title: "Không cho xem thư mục này nữa?", yes: "Không cho xem", body: [quote("Thư mục", folder), h("p", {}, "Tài liệu trong đó vẫn còn nguyên trên máy của bạn.")] }, "settings/forbid-folder", { folder }, "Trợ lý không xem thư mục này nữa.");
    const quit = () => sure({ emoji: "🌙", title: "Tắt Trợ lý?", yes: "Tắt", body: [h("p", {}, "Việc đang làm dở sẽ dừng lại, và mọi nội dung vẫn được giữ."), h("p", {}, "Muốn dùng lại, bạn bấm biểu tượng Trợ lý.")] }, "quit");
    const row_ = (title, note, tool) => h("div", { className: ROW }, h("div", { className: "min-w-48 flex-1" }, h("p", { className: "font-medium [overflow-wrap:anywhere]" }, title), note ? h("p", { className: "text-sm text-soft" }, note) : null), tool);
    const link = (kind, title, note, on, off, asks) => row_(title, note, toggle(page.links[kind], title, () => { const [question_, yes, words] = asks[page.links[kind] ? 1 : 0]; return sure({ emoji: "💻", title: question_, yes, body: h("p", {}, words) }, `settings/${kind}`, { on: !page.links[kind] }, page.links[kind] ? off : on); }));
    return plain("Cài đặt", null,
      section("Gửi và thay đổi thật", null, h("div", { className: `flex flex-wrap items-center gap-x-4 gap-y-3 rounded-2xl border px-5 py-4 ${TONES[data.sending ? "ask" : "done"].box}` }, h("span", { className: TONES[data.sending ? "ask" : "done"].text }, data.sending ? icon("send", "size-6") : icon("shield-check", "size-6")),
        h("div", { className: "min-w-52 flex-1" }, h("p", { className: "font-semibold" }, data.sending ? "Trợ lý được phép gửi" : "Trợ lý chỉ đọc và soạn"), h("p", { className: "text-sm" }, data.sending ? "Trước mỗi lần gửi hoặc thay đổi, nó hỏi bạn." : "Nó chưa gửi hay thay đổi được gì trong các dịch vụ của bạn.")),
        button(data.sending ? "Dừng gửi" : "Cho phép gửi", sending, data.sending ? "danger" : "main"))),
      section("Tự kiểm tra thư Gmail", "Trợ lý xem thư mới, soạn sẵn thư trả lời rồi đưa vào trang Công việc. Lúc này nó chỉ đọc, và không gửi gì khi bạn chưa đồng ý. Mỗi lần kiểm tra dùng một phần hạn mức Claude, và chỉ chạy khi máy và Trợ lý đang mở.",
        choose("watch", "Tự kiểm tra thư", page.watch.choices, page.watch.minutes, (one, words) => sure({ emoji: "✉️", title: one ? `Tự kiểm tra thư ${words.toLowerCase()}?` : "Thôi tự kiểm tra thư?", yes: one ? "Tự kiểm tra" : "Thôi tự kiểm tra", body: [change("Tự kiểm tra thư", every(page.watch.minutes), words), one ? h("p", {}, "Nội dung thư được đọc sẽ gửi đến Claude để xử lý. Trợ lý bắt đầu kiểm tra ngay sau khi bạn đồng ý.") : null] }, "settings/mail-watch", { minutes: one }, "Đã lưu."))),
      section("Mức sử dụng gói Claude", "Tính chung mọi nơi bạn dùng Claude, không chỉ Trợ lý.", !claude ? waitingFor("Đang hỏi Claude Code, mất vài giây.") : Object.keys(claude.usage).length ? box(meter("5 giờ gần đây", claude.usage.five_hour), meter("7 ngày", claude.usage.seven_day))
        : h("p", { className: "text-sm text-soft" }, claude.version && !claude.signed_in ? "Bạn chưa đăng nhập Claude. Hãy chạy lại .\\setup.cmd để đăng nhập." : "Claude Code chưa cho biết mức sử dụng.")),
      section("Mô hình Claude", "Mô hình mạnh hơn thường làm tốt việc khó, nhưng dùng hết hạn mức nhanh hơn. Lựa chọn này áp dụng cho cả trò chuyện và công việc.", models()),
      section("Về bạn", null, h("div", { className: "space-y-3 rounded-2xl border border-line bg-surface p-4 md:p-5" }, h("div", { className: "grid gap-3 sm:grid-cols-2" },
        h("label", { className: "flex flex-col gap-1.5 text-sm font-medium" }, "Tên của bạn", line("name", page.name, {}, profile)), h("label", { className: "flex flex-col gap-1.5 text-sm font-medium" }, "Công việc", line("work", page.work, { placeholder: "Ví dụ: kế toán, bán hàng" }, profile))), h("div", { className: "flex justify-end" }, button("Lưu", profile, "line", icon("check", "size-4"))))),
      section("Thư mục tài liệu", "Trợ lý chỉ tìm và đọc tài liệu trong những thư mục này. Tài liệu nào được đọc thì nội dung sẽ được gửi đến Claude để xử lý.", box(
        page.folders.length ? page.folders.map((one) => row_(one, null, small("Không cho xem nữa", icon("x", "size-4"), () => forbid(one)))) : h("p", { className: "p-4 text-soft md:px-5" }, "Bạn chưa chọn thư mục nào."),
        h("div", { className: "space-y-3 p-4 md:px-5" }, h("div", { className: "flex flex-wrap gap-2" }, button("Chọn thư mục", pick, "line", icon("folder-open", "size-4")), page.usual.map((one) => button(one.split(/[\\/]/).pop(), () => allow(one), "plain", icon("plus", "size-4")))),
          h("div", { className: "flex gap-2" }, line("folder", "", { placeholder: "Hoặc dán đường dẫn, ví dụ D:\\Cong viec", ariaLabel: "Đường dẫn thư mục" }, () => allow(drafts.folder || "")), button("Thêm", () => allow(drafts.folder || ""), "line"))))),
      section("Trên máy này", null, box(
        page.windows ? [link("startup", "Tự mở khi đăng nhập Windows", "Trợ lý sẵn sàng ngay khi bạn mở máy.", "Trợ lý sẽ tự mở khi bạn đăng nhập Windows.", "Trợ lý sẽ không tự mở nữa.",
          [["Tự mở Trợ lý cùng Windows?", "Tự mở", "Mỗi khi bạn đăng nhập Windows, Trợ lý sẽ tự mở và sẵn sàng làm việc."], ["Thôi tự mở cùng Windows?", "Thôi tự mở", "Bạn vẫn mở Trợ lý được bằng biểu tượng hoặc file tro-ly.cmd."]]), link("icon", "Biểu tượng ngoài màn hình và trong Start", null, "Đã đặt biểu tượng Trợ lý.", "Đã gỡ biểu tượng Trợ lý.",
          [["Đặt biểu tượng Trợ lý?", "Đặt biểu tượng", "Biểu tượng sẽ nằm ngoài màn hình và trong Start."], ["Gỡ biểu tượng Trợ lý?", "Gỡ biểu tượng", "Bạn vẫn mở Trợ lý được bằng file tro-ly.cmd trong thư mục của Trợ lý."]])] : null,
        row_("Hướng dẫn cài đặt", "Trợ lý dẫn bạn đi tiếp các bước còn thiếu trong trang Trò chuyện.", button("Mở hướng dẫn", () => say("/setup"))),
        row_("Tắt Trợ lý", claude && claude.version ? `Đang chạy bằng Claude Code ${claude.version}.` : null, button("Tắt", quit, "line", icon("power", "size-4"))))));
  },
  activity() {
    const { events } = pages.activity, days = Map.groupBy ? Map.groupBy(events, (one) => (one.at || "").slice(0, 10)) : new Map([["", events]]);
    const look = (one) => (one.real && one.kind !== "send" ? ["need", icon("mail", "size-4")] : one.kind === "approval" ? [one.result === "yes" ? "done" : "wait", one.result === "yes" ? icon("check", "size-4") : icon("x", "size-4")] : one.kind === "kill_switch" ? ["ask", icon("shield-check", "size-4")] : one.kind.startsWith("knowledge") ? ["wait", icon("book-open", "size-4")] : one.kind === "reply_changed" ? ["wait", icon("message-square-reply", "size-4")] : one.kind.startsWith("page_") || one.kind === "post_template_changed" ? [one.result === "failed" ? "need" : "wait", icon("megaphone", "size-4")] : one.kind === "send" ? ["done", icon("send", "size-4")] : one.kind === "send_failed" ? ["need", icon("circle-alert", "size-4")] : one.kind === "mode_change" ? ["ask", icon("play", "size-4")] : one.kind.startsWith("mail_") ? [one.result === "failed" ? "need" : "wait", icon("mail", "size-4")]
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

/** Redraws a part of the page without closing what the owner opened there or taking away the cursor. */
function keep(place, draw) {
  const opened = Object.fromEntries([...place.querySelectorAll("details")].map((one) => [one.dataset.key, one.open]));
  const { id, selectionStart } = document.activeElement || {};
  draw();
  const again = id && document.activeElement.id !== id && place.contains(document.getElementById(id)) && document.getElementById(id);
  if (again) { again.focus({ preventScroll: true }); if (typeof selectionStart === "number") again.setSelectionRange(selectionStart, selectionStart); }
  place.querySelectorAll("details").forEach((one) => { if (one.dataset.key in opened) one.open = opened[one.dataset.key]; });
}

function render(force) {
  if (!data) return;
  const minute = Math.floor(Date.now() / 60000), next = JSON.stringify([tab, phone, chosen, filter, data, busy, minute]);
  if (!force && (next === shown || composing || !getSelection().isCollapsed)) return; // never drop what the owner is typing or selecting
  shown = next;
  const page = document.getElementById("page"), active = document.activeElement, id = active && active.id, at = active && active.selectionStart;
  const was = active && active !== document.body && active.isConnected ? { tag: active.tagName, text: active.textContent, label: active.ariaLabel } : null;
  const places = Object.fromEntries([...page.querySelectorAll("[data-scroll]")].map((one) => [one.dataset.scroll, one.scrollTop]));
  side();
  keep(page, () => page.replaceChildren(["work", "chat"].includes(tab) || pages[tab] ? PAGES[tab]() : plain(TABS.find((one) => one.key === tab).title, null, h("p", { className: "flex items-center gap-3 text-soft" }, icon("loader-circle"), "Đang kiểm tra, mất vài giây."))));
  const where = `${tab} ${chosen}`;
  page.querySelectorAll("[data-scroll]").forEach((one) => {
    one.scrollTop = places[one.dataset.scroll] || 0;
    if (where !== entered && one.dataset.scroll !== "list") one.firstChild.classList.add("animate-enter");
  });
  if (where !== entered) stick = true;
  entered = where;
  fill(true);
  if (waiting && talkKey() !== talk.key) waiting.abort();
  const again = id ? document.getElementById(id) : was && [...document.querySelectorAll(`#page ${was.tag}, #side ${was.tag}`)].find((one) => one.textContent === was.text && one.ariaLabel === was.label);
  if (again && again !== document.activeElement) {
    again.focus({ preventScroll: true });
    if (at !== undefined && at !== null) again.setSelectionRange(at, at);
  }
}

async function open(key) {
  if (key === tab) { phone = "list"; past = false; }
  if (key === tab) person = "";
  if (key !== tab) { editing = ""; person = ""; tried = null; choices = null; for (const one of ["fb-key", "fb-app", "fb-secret"]) delete drafts[one]; }
  tab = key;
  if (["work", "chat"].includes(key)) return render(true);
  delete pages[key];
  if (key === "settings") delete pages.claude;
  render(true);
  await load(key);
  if (key === "settings") await load("claude");
}

async function load(key) {
  try { pages[key] = await call(key); } catch (error) { toast(error.message, "need"); return; }
  if ([tab, "claude", "chats"].includes(key)) render(true);
}

async function refresh(force) {
  try {
    const before = data && JSON.stringify(data.page), known = data && data.customers.mark;
    data = await call("overview");
    problem("");
    if (tab === "page" && !force && !composing && before !== JSON.stringify(data.page)) await load("page"); // a message came in, or one went out
    if (tab === "customers" && !force && !composing && known !== data.customers.mark) await load("customers"); // the assistant wrote something down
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
follow();
addEventListener("hashchange", () => location.reload()); // the browser reused this tab for a new ticket
document.addEventListener("compositionstart", () => { composing = true; });
document.addEventListener("compositionend", () => { composing = false; popup(); });
document.addEventListener("visibilitychange", () => {
  if (document.hidden || busy) return;
  refresh(false);
  if (tab === "connections") load(tab); // the owner may just have signed in to a service in another tab
});
