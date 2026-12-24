"use strict";
// The key arrives after # so it is never sent in a request line; it is kept for the next visit.
if (location.hash.length > 10) {
  localStorage.setItem("key", location.hash.slice(1));
  history.replaceState(null, "", "/");
}
const TABS = { work: "Công việc", knowledge: "Hiểu biết", setup: "Kết nối", activity: "Nhật ký" };
const GROUPS = [
  ["needs", "Cần bạn", ["approve", "stopped", "review"]],
  ["doing", "Trợ lý đang làm", ["doing"]],
  ["todo", "Chưa giao", ["todo"]],
  ["done", "Đã xong", ["done"]],
];
const SITUATION = {
  approve: "Đang chờ bạn đồng ý", stopped: "Bị dừng giữa chừng", review: "Có kết quả để xem",
  doing: "Đang làm", todo: "Chưa giao", done: "Đã xong",
};
const drafts = {}; // what the owner is typing, kept while the page refreshes
const pages = {}; // slower pages, once loaded
let tab = "work", chosen = null, data = null, shown = "", allDone = false, busy = false;

function h(tag, props, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(props || {})) {
    if (value === undefined || value === false || value === null) continue;
    if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
    else if (key in node && key !== "list") node[key] = value;
    else node.setAttribute(key, value === true ? "" : value);
  }
  node.append(...children.flat().filter((one) => one !== null && one !== undefined && one !== false));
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

function notice(text) {
  const box = document.getElementById("notice");
  box.hidden = !text;
  box.replaceChildren(...(text ? [h("span", {}, text), h("button", { className: "button plain", onclick: () => notice("") }, "Đóng")] : []));
}

async function act(path, body = {}) {
  if (busy) return null;
  busy = true;
  render(true);
  try {
    const result = await call(path, body);
    notice(result.warning || result.message || "");
    return result;
  } catch (error) {
    notice(error.message);
    return null;
  } finally {
    busy = false;
    await refresh(true);
  }
}

const button = (text, run, kind = "") => h("button", { className: `button ${kind}`, disabled: busy, onclick: run }, text);
const day = (text) => (text ? text.slice(0, 10).split("-").reverse().join("/") : "");
const moment = (text) => (text ? `${text.slice(11, 16)}, ${day(text)}` : "");
const today = () => { const now = new Date(); return new Date(now - now.getTimezoneOffset() * 60000).toISOString().slice(0, 10); };

function field(key, props) {
  return h("textarea", { ...props, id: key, value: drafts[key] || "", oninput: (event) => { drafts[key] = event.target.value; } });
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
      out.push(h("div", { className: "scroll" }, h("table", {}, h("thead", {}, h("tr", {}, cells(head).map((one) => h("th", {}, inline(one))))),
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

const asks = (task) => task.situation === "review" && /^#+\s*Cần bạn trả lời/m.test(task.result);
const written = (text) => h("div", { className: "text" }, blocks(text));

/* ---- Work ---- */

function compose() {
  const send = async (start) => {
    const result = await act("tasks", { request: drafts.new || "", due: drafts.due || "", start });
    if (!result) return;
    drafts.new = drafts.due = "";
    chosen = result.id;
    render(true);
  };
  return h("section", { className: "compose" },
    field("new", { placeholder: "Viết việc bạn muốn giao cho Trợ lý", ariaLabel: "Việc mới" }),
    h("div", { className: "row" }, button("Giao việc", () => send(true), "main"), button("Để sau", () => send(false)),
      h("label", { className: "due" }, "Hạn", h("input", { type: "date", id: "due", value: drafts.due || "", oninput: (event) => { drafts.due = event.target.value; } }))),
    data.ideas.length && !data.tasks.length ? h("div", {}, h("p", { className: "quiet" }, "Lấy từ những việc bạn hay làm:"),
      h("ul", { className: "ideas" }, data.ideas.map((idea) => h("li", {}, h("button", { onclick: () => { drafts.new = idea; render(true); document.getElementById("new").focus(); } }, idea))))) : null);
}

function group([kind, title, situations]) {
  const all = data.tasks.filter((one) => situations.includes(one.situation));
  if (!all.length) return null;
  if (kind === "todo") all.sort((a, b) => (a.due || "9") < (b.due || "9") ? -1 : 1);
  const visible = kind === "done" && !allDone ? all.slice(0, 5) : all;
  return h("section", { className: `group ${kind}` }, h("h2", {}, kind === "done" ? title : `${title} (${all.length})`),
    h("ul", {}, visible.map((task) => {
      const late = task.due && task.due < today() && kind !== "done";
      const notes = [kind === "needs" ? (asks(task) ? "Có câu hỏi cho bạn" : SITUATION[task.situation]) : "", task.due && kind !== "done" ? `${late ? "Quá hạn" : "Hạn"} ${day(task.due)}` : ""].filter(Boolean);
      return h("li", {}, h("button", { className: "item", "aria-current": String(task.id === chosen), onclick: () => {
        chosen = task.id;
        render(true);
        if (matchMedia("(max-width: 860px)").matches) document.querySelector(".sheet").scrollIntoView();
      } }, h("strong", {}, task.title), notes.length ? h("small", { className: late ? "late" : "" }, notes.join(". ")) : null));
    })),
    visible.length < all.length ? button(`Xem cả ${all.length} việc`, () => { allDone = true; render(true); }, "plain") : null);
}

function sheet(task) {
  const go = (what, body) => act(`tasks/${task.id}/${what}`, body);
  const now = task.situation;
  const key = "reply-" + task.id;
  const reply = async (event) => { if (await go("tell", { text: drafts[key] || "" })) { drafts[key] = ""; render(true); } };
  const remove = async () => {
    if (confirm(`Xóa “${task.title}” cùng kết quả và các tài liệu trong đó? Không lấy lại được.`) && await go("delete")) chosen = null;
  };
  const actions = {
    todo: [button("Giao cho Trợ lý", () => go("start"), "main")],
    doing: [task.session ? button("Xem Trợ lý làm", () => go("window")) : null],
    approve: [button("Mở để trả lời", () => go("window"), "main")],
    stopped: [button("Làm tiếp", () => go("start"), "main")],
    review: [button("Đã xong", () => go("done"), "main"), task.session ? button("Xem cuộc trò chuyện", () => go("window")) : null],
    done: [button("Mở lại việc này", () => go("review"))],
  }[now];
  const state = {
    approve: "Trợ lý muốn gửi hoặc thay đổi gì đó và đang chờ bạn đồng ý. Hãy mở cửa sổ, đọc kỹ rồi trả lời.",
    stopped: "Việc này bị dừng giữa chừng, có thể vì máy đã tắt.",
    review: asks(task) ? "Trợ lý cần bạn trả lời vài câu ở cuối kết quả để làm cho trọn." : task.result ? "Trợ lý làm xong. Hãy xem kết quả, rồi đánh dấu đã xong hoặc nhắn chỗ cần sửa." : "Trợ lý đã dừng nhưng chưa ghi kết quả. Hãy xem cuộc trò chuyện.",
    doing: "Trợ lý đang làm. Bạn có thể đóng trang này, việc vẫn chạy tiếp.", todo: "Chưa giao cho Trợ lý.", done: `Xong lúc ${moment(task.updated)}.`,
  }[now];
  return h("article", { className: "sheet" },
    h("header", { className: "head" }, h("h2", {}, task.title), h("p", { className: GROUPS[0][2].includes(now) ? "red" : "quiet" }, state)),
    h("div", { className: "part row" }, actions, now !== "doing" ? button("Xóa", remove, "plain") : null),
    task.result ? h("section", { className: "part" }, h("h3", {}, "Kết quả"), written(task.result)) : null,
    task.files.length ? h("section", { className: "part" }, h("h3", {}, "Tài liệu kèm theo"), h("ul", {}, task.files.map((one) => h("li", {}, one))), button("Mở thư mục", () => go("folder"))) : null,
    ["review", "stopped"].includes(now) ? h("section", { className: "part reply" }, h("h3", {}, "Nhắn cho Trợ lý"),
      field(key, { placeholder: "Trả lời câu hỏi, hoặc nói chỗ cần sửa", ariaLabel: "Lời nhắn" }), h("div", {}, button("Gửi lời nhắn", reply))) : null,
    h("section", { className: "part" }, h("h3", {}, "Bạn đã giao"), h("p", { className: "said" }, task.request),
      task.messages.map((one) => h("p", { className: "said" }, h("span", { className: "quiet" }, `Nhắn thêm lúc ${moment(one.at)}`), h("br"), one.text))));
}

function welcome() {
  return h("article", { className: "sheet" },
    h("header", { className: "head" }, h("h2", {}, data.known ? "Giao một việc để bắt đầu" : "Trợ lý chưa biết công việc của bạn")),
    h("div", { className: "part text" }, data.known
      ? [h("p", {}, "Viết việc ở bên trái như khi nhờ một đồng nghiệp. Mỗi việc chạy riêng, và kết quả hiện ngay tại đây."), h("p", {}, "Việc nào cần bạn trả lời hoặc đồng ý sẽ lên đầu danh sách, đánh dấu đỏ.")]
      : [h("p", {}, "Trợ lý cần tìm hiểu công việc của bạn trước khi làm tốt được. Bạn trả lời vài câu, nó tóm tắt lại để bạn kiểm tra."), button("Tiếp tục cài đặt", () => act("chat"), "main")]));
}

/* ---- Other pages ---- */

function plain(title, note, ...parts) {
  return h("article", { className: "sheet" }, h("header", { className: "head" }, h("h2", {}, title), note ? h("p", { className: "quiet" }, note) : null), ...parts);
}

const PAGES = {
  work() {
    const task = data.tasks.find((one) => one.id === chosen);
    return h("div", { className: "work" }, h("div", {}, compose(), GROUPS.map(group)), task ? sheet(task) : welcome());
  },
  knowledge() {
    const page = pages.knowledge;
    const note = page.ready ? "Đủ để làm việc. Khi có thay đổi, hãy nói với Trợ lý trong cuộc trò chuyện."
      : page.started ? "Còn vài điểm chưa rõ. Mở cuộc trò chuyện rồi gõ /learn để bổ sung." : "Chưa có gì. Mở cuộc trò chuyện rồi gõ /learn để bắt đầu.";
    return plain("Trợ lý hiểu gì về công việc của bạn", note,
      h("div", { className: "part" }, button("Mở cuộc trò chuyện", () => act("chat"), page.ready ? "" : "main")),
      page.guidelines ? h("section", { className: "part" }, h("h3", {}, "Hướng dẫn làm việc"), written(page.guidelines.replace(/^# .*\n/, ""))) : null,
      h("section", { className: "part" }, h("h3", {}, "Chi tiết và nguồn"), page.areas.map((area) => h("details", {},
        h("summary", {}, h("strong", {}, area.title), h("span", { className: "quiet" }, area.enough ? "" : area.text ? ", còn thiếu" : ", chưa có")),
        area.text ? written(area.text.replace(/^# .*\n/, "")) : h("p", { className: "text quiet" }, area.ask)))));
  },
  setup() {
    const { steps, services } = pages.setup;
    const next = steps.find((one) => ["todo", "unknown"].includes(one.state));
    const button_ = (one) => ["done", "skipped"].includes(one.state) && !services.includes(one.key) ? null
      : services.includes(one.key) ? (one.state === "done" ? null : button("Kết nối", () => act("connect", { service: one.key })))
      : one.key === "sending" ? null : button("Làm bước này", () => act("chat"));
    return plain("Kết nối và cài đặt", next ? `Bước tiếp theo: ${next.title}.` : "Mọi thứ đã sẵn sàng.",
      h("div", { className: "part" }, h("ol", { className: "steps" }, steps.map((one) => h("li", { className: one.state === "done" ? "ok" : one === next ? "next" : "" },
        h("div", {}, h("strong", {}, one.title), h("p", {}, inline(one.detail))), button_(one)))),
        h("p", { className: "part" }, button("Kiểm tra lại", () => open("setup")))));
  },
  activity() {
    const { events } = pages.activity;
    return plain("Nhật ký", "Các việc đã giao và những thay đổi thật trong dịch vụ của bạn.",
      h("div", { className: "part" }, events.length ? h("ul", { className: "log" }, events.map((one) => h("li", {}, h("span", { className: "quiet" }, moment(one.at)), h(one.real ? "strong" : "span", {}, one.text))))
        : h("p", {}, "Chưa có gì. Khi Trợ lý gửi thư hoặc hoàn thành một việc, bạn sẽ thấy ở đây.")));
  },
};

function top() {
  const count = (kinds) => data.tasks.filter((one) => kinds.includes(one.situation)).length;
  const needs = count(GROUPS[0][2]), doing = count(["doing"]);
  document.title = needs ? `(${needs}) Sổ việc` : "Sổ việc";
  document.getElementById("name").textContent = data.name ? `Sổ việc của ${data.name}` : "Sổ việc";
  const said = [needs ? `${needs} việc cần bạn` : "", doing ? `Trợ lý đang làm ${doing} việc` : ""].filter(Boolean).join(", ") || "Không có việc nào đang chờ";
  const box = document.getElementById("summary");
  if (box.textContent !== said) box.textContent = said;
  document.getElementById("tabs").replaceChildren(
    ...Object.entries(TABS).map(([key, title]) => h("button", { className: "tab", "aria-current": key === tab ? "page" : undefined, onclick: () => open(key) }, title)),
    button("Trò chuyện", () => act("chat")),
    data.sending ? button("Dừng gửi", () => { if (confirm("Chặn mọi thao tác gửi và thay đổi? Trợ lý vẫn đọc và soạn được. Muốn cho gửi lại, bạn chạy kill-switch.cmd --off trong terminal.")) act("sending-off"); })
      : button("Đang chặn gửi", () => notice("Trợ lý chỉ đọc và soạn, chưa gửi hay thay đổi được gì. Để cho phép, bạn tự chạy kill-switch.cmd --off trong terminal. Trang này không làm thay được, để không chương trình nào khác bật giúp bạn."), "plain"));
}

function render(force) {
  if (!data) return;
  const next = JSON.stringify([tab, chosen, data, busy]);
  if (!force && next === shown) return;
  shown = next;
  const active = document.activeElement, id = active && active.id, at = active && active.selectionStart;
  const opened = [...document.querySelectorAll("details")].map((one) => one.open);
  top();
  document.getElementById("page").replaceChildren(tab === "work" || pages[tab] ? PAGES[tab]() : plain(TABS[tab], "Đang kiểm tra, mất vài giây."));
  document.querySelectorAll("details").forEach((one, index) => { one.open = Boolean(opened[index]); });
  const again = id && document.getElementById(id);
  if (again && again !== document.activeElement) {
    again.focus({ preventScroll: true });
    if (again.tagName === "TEXTAREA") again.setSelectionRange(at, at);
  }
}

async function open(key) {
  tab = key;
  if (key === "work") return render(true);
  delete pages[key];
  render(true);
  try { pages[key] = await call(key); } catch (error) { notice(error.message); return; }
  if (tab === key) render(true);
}

let wasProblem = "";
async function refresh(force) {
  try {
    data = await call("overview");
    if (data.problem || wasProblem) notice(data.problem);
    wasProblem = data.problem;
    // Open what needs the owner first, once, and otherwise leave the choice to them.
    if (chosen === null) chosen = (GROUPS[0][2].flatMap((kind) => data.tasks.filter((one) => one.situation === kind))[0] || {}).id || "";
    render(force);
  } catch (error) {
    wasProblem = error.message;
    notice(error.message);
  }
}

(async function loop() {
  if (!busy) await refresh(false);
  setTimeout(loop, document.hidden ? 15000 : 3000);
})();
document.addEventListener("visibilitychange", () => { if (!document.hidden && !busy) refresh(false); });
