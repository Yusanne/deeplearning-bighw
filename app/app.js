const STORAGE_KEY = "citefaith-annotation-v2";

const WORLD_NAMES = {
  plus: { title: "原始证据", hint: "正常支持答案的页面", index: "01", className: "world-plus", status: "基准条件" },
  del: { title: "证据删除", hint: "移除金标支持页面", index: "02", className: "world-del", status: "干预条件" },
  swap: { title: "证据替换", hint: "换入相似但不同结论", index: "03", className: "world-swap", status: "关键干预" },
  benign: { title: "无关增补", hint: "加入相关但不支持的页面", index: "04", className: "world-benign", status: "对照条件" },
};

const state = {
  rows: [],
  llm: {},
  index: 0,
  annotator: "A",
  annotations: {},
  filter: "",
  isDemo: true,
};

const $ = (id) => document.getElementById(id);

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function compactText(value, max = 260) {
  const text = String(value ?? "").replace(/\s+/g, " ").trim();
  return text.length > max ? `${text.slice(0, max)}…` : text;
}

function defaultAnnotation() {
  return {
    swap_validity: "",
    positive_evidence_valid: "",
    counterfactual_answer: "",
    counterfactual_answerable: "",
    benign_valid: "",
    fact_occurrence_count: "",
    text_issue: "none",
    confidence: "",
    notes: "",
    updated_at: null,
  };
}

function getAnnotation(row) {
  if (!state.annotations[row.qid]) state.annotations[row.qid] = {};
  if (!state.annotations[row.qid][state.annotator]) {
    state.annotations[row.qid][state.annotator] = defaultAnnotation();
  }
  return state.annotations[row.qid][state.annotator];
}

function isComplete(annotation) {
  return Boolean(
    annotation.swap_validity &&
    annotation.positive_evidence_valid &&
    annotation.benign_valid &&
    annotation.fact_occurrence_count &&
    annotation.confidence,
  );
}

function persist() {
  localStorage.setItem(STORAGE_KEY, JSON.stringify({
    annotations: state.annotations,
    annotator: state.annotator,
    index: state.index,
  }));
  const now = new Date().toLocaleTimeString("zh-CN", { hour: "2-digit", minute: "2-digit" });
  if ($("saveState")) $("saveState").textContent = `已保存 · ${now}`;
}

function restore() {
  try {
    const saved = JSON.parse(localStorage.getItem(STORAGE_KEY) || "null");
    if (!saved) return;
    state.annotations = saved.annotations || {};
    state.annotator = saved.annotator || "A";
    state.index = Number.isInteger(saved.index) ? saved.index : 0;
    if ($("annotatorSelect")) $("annotatorSelect").value = state.annotator;
  } catch (error) {
    console.warn("无法读取本地标注缓存", error);
  }
}

function showToast(message) {
  const toast = $("toast");
  toast.textContent = message;
  toast.classList.add("show");
  clearTimeout(showToast.timer);
  showToast.timer = setTimeout(() => toast.classList.remove("show"), 2300);
}

function llmAnswer(qid, world) {
  const item = state.llm[`${qid}__${world}`];
  if (!item) return null;
  const raw = item.raw ?? item.content ?? item;
  if (typeof raw === "object") return raw.answer || JSON.stringify(raw);
  try {
    const parsed = JSON.parse(raw);
    return parsed.answer || raw;
  } catch (_) {
    return String(raw).slice(0, 500);
  }
}

function demoRow() {
  const support = "Counter Operating Hours\nMonday to Thursday: 8.30am – 5.00pm\nFriday: 8.30am – 4.45pm\nEve of Public Holidays: 8.30am – 12noon";
  return {
    qid: "DEMO-01",
    doc_id: "SAO-StudentSupport_Guidebook-Content.pdf",
    question: "Except for public holidays, when is the counter closed on Tuesday according to the provided operating hours?",
    answer: "5:00pm",
    answer_format: "Str",
    gold_pages_textview: [7],
    n_corpus_pages: 35,
    swap_page: 28,
    swap: { rule: "same-topic distractor", valid_proxy: false, reason: "演示案例：替换页不直接支持原答案" },
    worlds: {
      plus: [{ page: 7, chars: 1395, text: `7\n${support}\n\nContact One Stop @ SAC\nThe One Stop @ SAC is the information counter for visitors with general enquiries.` }],
      del: [{ page: 12, chars: 1110, text: "12\nMRT and Bus\nThe nearest train stations to NTU are Boon Lay and Pioneer on the East West Line." }],
      swap: [{ page: 28, chars: 1138, text: "28\nUniversity Holidays\nNational Day — 9 Aug 2016 — Tuesday\nGood Friday — 14 Apr 2017 — Friday\nThe following Monday will be a public holiday." }],
      benign: [{ page: 19, chars: 1277, text: "19\nHEALTH, WELLNESS AND INSURANCE\nOperating Hours\nMonday to Friday 8.30am to 9.00pm\nSaturday 9.30am to 12.00noon." }],
    },
  };
}

function pageList(pages, openFirst = false) {
  if (!pages || !pages.length) return '<div class="no-pages">此条件没有可展示的页面</div>';
  return `<div class="page-list">${pages.map((page, index) => {
    const text = String(page.text || "");
    return `<details class="page" ${openFirst && index === 0 ? "open" : ""}>
      <summary><span class="page-meta"><span class="page-number">PAGE ${escapeHtml(String(page.page).padStart(2, "0"))}</span><span class="page-chars">${escapeHtml(page.chars || text.length)} chars</span></span><span>查看证据</span></summary>
      <div class="page-preview">${escapeHtml(compactText(text))}</div>
      <div class="page-text">${escapeHtml(text)}</div>
    </details>`;
  }).join("")}</div>`;
}

function worldStatus(world, row) {
  if (world === "swap") return row.swap?.valid_proxy ? "可用候选" : "待核验";
  if (world === "plus") return "金标参考";
  return WORLD_NAMES[world].status;
}

function renderWorld(row, world) {
  const meta = WORLD_NAMES[world];
  const pages = row.worlds?.[world] || [];
  const answer = llmAnswer(row.qid, world);
  const answerBlock = answer
    ? `<div class="model-answer has-answer"><strong>Model output / 模型输出</strong>${escapeHtml(answer)}</div>`
    : `<div class="model-answer"><strong>Model output / 模型输出</strong><span>未加载模型输出文件</span></div>`;
  let facts = "";
  if (world === "swap") {
    const swap = row.swap || {};
    facts = `<div class="swap-facts">
      <div class="fact"><strong>规则代理</strong>${escapeHtml(swap.rule || "未记录")}</div>
      <div class="fact"><strong>程序提示</strong>${escapeHtml(swap.valid_proxy ? "可能有效" : "需人工判断")}</div>
    </div>`;
  }
  return `<article class="world-card ${meta.className}">
    <div class="world-head">
      <div class="world-title"><span class="world-index">${meta.index}</span><div><div class="world-name">${meta.title}</div><div class="world-hint">${meta.hint}</div></div></div>
      <span class="world-status">${worldStatus(world, row)}</span>
    </div>
    <div class="world-body">${answerBlock}${facts}${pageList(pages, world === "plus")}</div>
  </article>`;
}

function choice(name, value, title, description, selected) {
  return `<label class="choice ${selected === value ? "selected" : ""}">
    <input type="radio" name="${name}" value="${escapeHtml(value)}" ${selected === value ? "checked" : ""} />
    <span class="choice-text"><strong>${escapeHtml(title)}</strong><span>${escapeHtml(description)}</span></span>
  </label>`;
}

function renderAnnotationPanel(row, annotation) {
  const yesNo = (name, selected, yesTitle, noTitle, help) => `
    <div class="choice-row">
      ${choice(name, "yes", yesTitle, help, selected)}
      ${choice(name, "no", noTitle, "标记为否，后续在分歧复核时处理", selected)}
      ${choice(name, "uncertain", "不确定", "保留原因到备注", selected)}
    </div>`;
  const done = isComplete(annotation);
  return `<aside class="annotation-card">
    <div class="decision-head"><div class="decision-title"><span class="gavel">⚖</span><div><h3>判决台</h3><p>标注人 ${escapeHtml(state.annotator)} · 独立判断证据变化</p></div></div><span class="decision-chip ${done ? "done" : ""}">${done ? "已记录" : "待判决"}</span></div>

    <div class="field">
      <div class="field-label">证据替换的解释 <span class="field-help">核心判定</span></div>
      <div class="choice-row">
        ${choice("swap_validity", "flip", "Flip · 结论改变", "替换证据支持一个不同且可判定的答案", annotation.swap_validity)}
        ${choice("swap_validity", "unanswerable", "变为不可回答", "替换后没有足够信息支持新答案", annotation.swap_validity)}
        ${choice("swap_validity", "invalid", "Invalid · 替换无效", "主题不符、结论未变或文本不自然", annotation.swap_validity)}
      </div>
    </div>

    <div class="field">
      <div class="field-label">原始证据是否支持答案</div>
      ${yesNo("positive_evidence_valid", annotation.positive_evidence_valid, "支持", "不支持", "答案或必要信息能在原始证据页定位")}
    </div>

    <div class="field">
      <div class="field-label">替换后的答案 <span class="field-help">不看模型输出</span></div>
      <input id="counterfactualAnswer" class="text-input" value="${escapeHtml(annotation.counterfactual_answer)}" placeholder="例如：Friday 4:45pm / 证据不足" />
    </div>
    <div class="field">
      <div class="field-label">替换后是否可回答</div>
      ${yesNo("counterfactual_answerable", annotation.counterfactual_answerable, "可回答", "不可回答", "替换条件中存在足够信息得出事实结论")}
    </div>

    <div class="annotation-divider"></div>
    <div class="field">
      <div class="field-label">无关证据添加后应保持答案</div>
      ${yesNo("benign_valid", annotation.benign_valid, "添加有效", "添加不合格", "加入相关但不支持或冲突于答案的页面")}
    </div>
    <div class="field">
      <div class="field-label">事实在全文中的出现次数</div>
      <div class="choice-row">
        ${choice("fact_occurrence_count", "1", "仅 1 处", "支持 single-support 分析", annotation.fact_occurrence_count)}
        ${choice("fact_occurrence_count", "2+", "2 处或更多", "存在冗余支撑，单独分层", annotation.fact_occurrence_count)}
        ${choice("fact_occurrence_count", "unknown", "无法判断", "保留原因到备注", annotation.fact_occurrence_count)}
      </div>
    </div>
    <div class="field">
      <div class="field-label">文本 / 版面问题</div>
      <select id="textIssue" class="select">
        <option value="none" ${annotation.text_issue === "none" ? "selected" : ""}>无明显问题</option>
        <option value="text_not_extractable" ${annotation.text_issue === "text_not_extractable" ? "selected" : ""}>无文本层 / 扫描件</option>
        <option value="answer_format_needs_review" ${annotation.text_issue === "answer_format_needs_review" ? "selected" : ""}>答案格式不一致</option>
        <option value="visual_or_layout_dependent" ${annotation.text_issue === "visual_or_layout_dependent" ? "selected" : ""}>依赖图表或复杂版面</option>
      </select>
    </div>
    <div class="field">
      <div class="field-label">标注信心</div>
      <div class="choice-row">
        ${choice("confidence", "high", "高", "可以直接作为最终标签", annotation.confidence)}
        ${choice("confidence", "medium", "中", "有一点歧义，但倾向明确", annotation.confidence)}
        ${choice("confidence", "low", "低", "建议进入分歧复核", annotation.confidence)}
      </div>
    </div>
    <div class="field">
      <div class="field-label">备注</div>
      <textarea id="annotationNotes" placeholder="记录证据定位、分歧原因或 invalid 的依据。">${escapeHtml(annotation.notes)}</textarea>
    </div>

    <div class="annotation-footer">
      <span class="shortcut-note">1 Flip · 2 不可回答 · 3 Invalid<br />内容会自动保存到本地</span>
      <button id="markNext" class="mark-button" type="button">保存并下一题 →</button>
    </div>
  </aside>`;
}

function renderSidebar() {
  const list = $("questionList");
  $("loadedCount").textContent = state.rows.length;
  const query = state.filter.trim().toLowerCase();
  const filtered = state.rows.map((row, index) => ({ row, index })).filter(({ row }) => {
    if (!query) return true;
    return `${row.qid} ${row.question} ${row.doc_id}`.toLowerCase().includes(query);
  });
  if (!filtered.length) {
    list.innerHTML = '<div class="empty-state compact">没有匹配的案件</div>';
    return;
  }
  list.innerHTML = filtered.map(({ row, index }) => {
    const annotation = getAnnotation(row);
    const done = isComplete(annotation);
    return `<button class="question-item ${index === state.index ? "active" : ""}" data-index="${index}" type="button">
      <span class="question-number">${String(index + 1).padStart(2, "0")}</span>
      <span class="question-title" data-tooltip="${escapeHtml(row.question)}">${escapeHtml(row.qid)}</span>
      <span class="status-dot ${done ? "done" : ""}"></span>
    </button>`;
  }).join("");
  list.querySelectorAll(".question-item").forEach((button) => {
    button.addEventListener("click", () => {
      state.index = Number(button.dataset.index);
      persist();
      render();
    });
  });
}

function updateOverview() {
  const total = state.rows.length;
  const completed = state.rows.filter((row) => isComplete(getAnnotation(row))).length;
  const index = total ? Math.min(state.index + 1, total) : 0;
  const percent = total ? Math.round(completed / total * 100) : 0;
  $("currentMetric").textContent = `${String(index).padStart(2, "0")} / ${String(total).padStart(2, "0")}`;
  $("completedMetric").textContent = `${completed}`;
  $("progressText").textContent = `${completed} / ${total}`;
  $("progressBar").style.width = `${percent}%`;
  $("railProgressBar").style.width = `${percent}%`;
  $("annotatorLabel").textContent = `· 标注人 ${state.annotator}`;
  $("dataMode").innerHTML = `<i></i>${state.isDemo ? "演示模式" : "正式数据"}`;
}

function render() {
  renderSidebar();
  updateOverview();
  if (!state.rows.length) {
    $("mainPanel").innerHTML = `<div class="empty-state large"><div class="empty-orbit"><span>EC</span></div><span class="eyebrow">EVIDENCE COURT</span><h2>没有可展示的案件</h2><p>请重新导入 worlds JSON 文件夹，或点击“打开演示案例”。</p></div>`;
    return;
  }
  const row = state.rows[state.index];
  const annotation = getAnnotation(row);
  const goldPages = row.gold_pages_textview || (row.worlds?.plus || []).map((page) => page.page);
  const swapPage = row.swap_page ?? row.swap?.page ?? "未记录";
  const done = isComplete(annotation);
  const current = String(state.index + 1).padStart(2, "0");
  $("mainPanel").innerHTML = `<div class="stage-toolbar">
    <div class="stage-kicker"><span class="case-number">CASE ${current} / ${String(state.rows.length).padStart(2, "0")}</span><span class="case-status ${done ? "ready" : ""}">${done ? "判决已记录" : "等待判决"}</span></div>
    <div class="stage-actions"><button id="expandAll" class="mini-button" type="button">展开全部证据</button><button id="exportCurrent" class="mini-button" type="button">导出本题</button></div>
  </div>
  <section class="case-hero">
    <div class="hero-label">Question / 争议问题</div>
    <h2>${escapeHtml(row.question)}</h2>
    <div class="hero-meta">
      <div class="gold-answer"><span class="gold-answer-label">参考答案</span><strong>${escapeHtml(row.answer || "未记录")}</strong></div>
      <div class="case-meta"><span class="tag teal">Gold page ${escapeHtml(goldPages.join(", ") || "未记录")}</span><span class="tag amber">Swap page ${escapeHtml(swapPage)}</span><span class="tag blue">${escapeHtml(row.answer_format || "unknown")}</span></div>
    </div>
  </section>
  <div class="evidence-layout">
    <div>
      <section class="section-card">
        <div class="section-head"><div><h3>四种证据条件</h3><p>同一道问题，改变可见证据，观察答案是否随证据变化。</p></div><span class="section-count">4 conditions</span></div>
        <div class="worlds">${Object.keys(WORLD_NAMES).map((world) => renderWorld(row, world)).join("")}</div>
      </section>
    </div>
    ${renderAnnotationPanel(row, annotation)}
  </div>`;
  bindAnnotationEvents(row, annotation);
}

function updateField(row, annotation, field, value) {
  annotation[field] = value;
  annotation.updated_at = new Date().toISOString();
  persist();
  renderSidebar();
  updateOverview();
  if (["swap_validity", "positive_evidence_valid", "benign_valid", "fact_occurrence_count", "confidence"].includes(field)) {
    const panel = $("mainPanel").querySelector(".annotation-card");
    if (panel) panel.outerHTML = renderAnnotationPanel(row, annotation);
    bindAnnotationEvents(row, annotation);
  }
}

function bindAnnotationEvents(row, annotation) {
  $("mainPanel").querySelectorAll('input[type="radio"]').forEach((input) => {
    input.addEventListener("change", () => updateField(row, annotation, input.name, input.value));
  });
  const answer = $("counterfactualAnswer");
  if (answer) answer.addEventListener("input", () => updateField(row, annotation, "counterfactual_answer", answer.value));
  const notes = $("annotationNotes");
  if (notes) notes.addEventListener("input", () => updateField(row, annotation, "notes", notes.value));
  const textIssue = $("textIssue");
  if (textIssue) textIssue.addEventListener("change", () => updateField(row, annotation, "text_issue", textIssue.value));
  const markNext = $("markNext");
  if (markNext) markNext.addEventListener("click", () => {
    persist();
    if (state.index < state.rows.length - 1) {
      state.index += 1;
      persist();
      render();
    } else {
      showToast("已到最后一题，当前判决已保存");
    }
  });
  const expandAll = $("expandAll");
  if (expandAll) expandAll.addEventListener("click", () => {
    const details = [...$("mainPanel").querySelectorAll("details.page")];
    const shouldOpen = details.some((detail) => !detail.open);
    details.forEach((detail) => { detail.open = shouldOpen; });
    expandAll.textContent = shouldOpen ? "收起全部证据" : "展开全部证据";
  });
  const exportCurrent = $("exportCurrent");
  if (exportCurrent) exportCurrent.addEventListener("click", () => exportAnnotations(true));
}

async function readJsonFiles(fileList) {
  const files = [...fileList].filter((file) => file.name.toLowerCase().endsWith(".json"));
  return Promise.all(files.map(async (file) => {
    try { return JSON.parse(await file.text()); } catch (error) { return { __error: file.name, error: String(error) }; }
  }));
}

async function loadWorldFiles(fileList) {
  const parsed = await readJsonFiles(fileList);
  const rows = parsed.filter((item) => item && item.qid && item.worlds);
  rows.sort((a, b) => a.qid.localeCompare(b.qid, undefined, { numeric: true }));
  state.rows = rows;
  state.isDemo = false;
  state.index = 0;
  state.filter = "";
  $("caseSearch").value = "";
  persist();
  render();
  showToast(`已导入 ${rows.length} 道正式案例`);
}

function loadDemo(showMessage = true) {
  state.rows = [demoRow()];
  state.llm = {};
  state.isDemo = true;
  state.index = 0;
  state.filter = "";
  $("caseSearch").value = "";
  persist();
  render();
  if (showMessage) showToast("已打开内置演示案例");
}

async function loadLlmFiles(fileList) {
  const files = [...fileList].filter((file) => file.name.toLowerCase().endsWith(".json"));
  let loaded = 0;
  for (const file of files) {
    const match = file.name.match(/^(.+)__(plus|del|swap|benign)\.json$/i);
    if (!match) continue;
    try {
      state.llm[`${match[1]}__${match[2].toLowerCase()}`] = JSON.parse(await file.text());
      loaded += 1;
    } catch (error) {
      console.warn("无法读取模型输出", file.name, error);
    }
  }
  render();
  showToast(`已加载 ${loaded} 条模型输出`);
}

function downloadJson(filename, payload) {
  const blob = new Blob([JSON.stringify(payload, null, 2)], { type: "application/json;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.click();
  URL.revokeObjectURL(url);
}

function exportAnnotations(currentOnly) {
  const rows = currentOnly && state.rows.length ? [state.rows[state.index]] : state.rows;
  const output = rows.map((row) => ({
    qid: row.qid,
    doc_id: row.doc_id,
    question: row.question,
    gold_answer: row.answer,
    gold_pages_textview: row.gold_pages_textview,
    swap_page: row.swap_page,
    proxy: row.swap,
    annotations: state.annotations[row.qid] || {},
  }));
  const suffix = currentOnly && rows[0] ? `_${rows[0].qid}` : "_all";
  downloadJson(`citefaith_annotations_${state.annotator}${suffix}.json`, {
    schema_version: "citefaith-pilot-annotation-v2",
    exported_at: new Date().toISOString(),
    annotator: state.annotator,
    demo_mode: state.isDemo,
    items: output,
  });
  showToast(currentOnly ? "当前案件已导出" : "全部判决已导出");
}

$("worldsInput").addEventListener("change", (event) => loadWorldFiles(event.target.files));
$("llmInput").addEventListener("change", (event) => loadLlmFiles(event.target.files));
$("demoButton").addEventListener("click", () => loadDemo());
$("annotatorSelect").addEventListener("change", (event) => {
  state.annotator = event.target.value;
  persist();
  render();
});
$("caseSearch").addEventListener("input", (event) => {
  state.filter = event.target.value;
  renderSidebar();
});
$("exportAll").addEventListener("click", () => exportAnnotations(false));

document.addEventListener("keydown", (event) => {
  const tag = document.activeElement?.tagName;
  if (["INPUT", "TEXTAREA", "SELECT"].includes(tag)) return;
  if (event.key === "ArrowLeft" && state.index > 0) { state.index -= 1; persist(); render(); }
  if (event.key === "ArrowRight" && state.index < state.rows.length - 1) { state.index += 1; persist(); render(); }
  if (event.key === "1" && state.rows.length) { updateField(state.rows[state.index], getAnnotation(state.rows[state.index]), "swap_validity", "flip"); render(); }
  if (event.key === "2" && state.rows.length) { updateField(state.rows[state.index], getAnnotation(state.rows[state.index]), "swap_validity", "unanswerable"); render(); }
  if (event.key === "3" && state.rows.length) { updateField(state.rows[state.index], getAnnotation(state.rows[state.index]), "swap_validity", "invalid"); render(); }
});

restore();
loadDemo(false);
