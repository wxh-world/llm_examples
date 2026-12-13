/* ============================================================
   Filely — 前端逻辑
   仅使用原生 fetch / XMLHttpRequest，无需构建步骤
   ============================================================ */

const API = "/api/v1/files";
const MAX_DESCRIPTION = 500;

const state = {
  files: [],
  contentFilter: "",
  query: "",
  selectedFile: null,
  uploading: false,
  listController: null,
  page: 1,
  pageSize: 10,
  total: 0,
  totalSize: 0,
  pages: 1,
};

/* ---------- 图标（内联 SVG，跟随文字颜色） ---------- */

const svg = (paths) =>
  `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"
        stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${paths}</svg>`;

const ICONS = {
  upload: svg(
    '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/>'
  ),
  image: svg(
    '<rect x="3" y="3" width="18" height="18" rx="2"/><circle cx="8.5" cy="8.5" r="1.5"/><path d="m21 15-5-5L5 21"/>'
  ),
  video: svg(
    '<rect x="2" y="2" width="20" height="20" rx="2.5"/><path d="M7 2v20M17 2v20M2 12h20"/>'
  ),
  audio: svg(
    '<path d="M9 18V5l12-2v13"/><circle cx="6" cy="18" r="3"/><circle cx="18" cy="16" r="3"/>'
  ),
  pdf: svg(
    '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><path d="M14 2v6h6"/><path d="M9 15h6"/><path d="M9 18h4"/>'
  ),
  text: svg(
    '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><path d="M14 2v6h6"/><path d="M16 13H8M16 17H8M10 9H8"/>'
  ),
  archive: svg(
    '<path d="M21 8v13H3V8"/><path d="M1 3h22v5H1z"/><path d="M10 12h4"/>'
  ),
  code: svg('<polyline points="16 18 22 12 16 6"/><polyline points="8 6 2 12 8 18"/>'),
  file: svg(
    '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><path d="M14 2v6h6"/>'
  ),
  download: svg(
    '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/>'
  ),
  edit: svg(
    '<path d="M12 20h9"/><path d="M16.5 3.5a2.121 2.121 0 0 1 3 3L7 19l-4 1 1-4 12.5-12.5z"/>'
  ),
  trash: svg(
    '<polyline points="3 6 5 6 21 6"/><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/>'
  ),
  search: svg('<circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/>'),
  close: svg('<line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/>'),
  check: svg('<path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/>'),
  alert: svg('<circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/>'),
  info: svg('<circle cx="12" cy="12" r="10"/><line x1="12" y1="16" x2="12" y2="12"/><line x1="12" y1="8" x2="12.01" y2="8"/>'),
  inbox: svg(
    '<polyline points="22 12 16 12 14 15 10 15 8 12 2 12"/><path d="M5.45 5.11 2 12v6a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-6l-3.45-6.89A2 2 0 0 0 16.76 4H7.24a2 2 0 0 0-1.79 1.11z"/>'
  ),
};

/* ---------- DOM ---------- */

const $ = (id) => document.getElementById(id);

const els = {
  uploadDialog: $("upload-dialog"),
  form: $("upload-form"),
  dropzone: $("dropzone"),
  fileInput: $("file-input"),
  preview: $("file-preview"),
  previewIcon: $("preview-icon"),
  previewName: $("preview-name"),
  previewSize: $("preview-size"),
  removeFile: $("remove-file"),
  description: $("description"),
  charCount: $("char-count"),
  uploadBtn: $("upload-btn"),
  progressWrap: $("progress-wrap"),
  progressFill: $("progress-fill"),
  progressLabel: $("progress-label"),

  grid: $("file-grid"),
  empty: $("empty-state"),
  emptyUpload: $("empty-upload"),
  pagination: $("pagination"),
  prevPage: $("prev-page"),
  nextPage: $("next-page"),
  pageInfo: $("page-info"),
  countBadge: $("count-badge"),
  statCount: $("stat-count"),
  statSize: $("stat-size"),
  statRecent: $("stat-recent"),

  search: $("search-input"),
  searchClear: $("search-clear"),
  filters: $("filters"),

  toasts: $("toasts"),

  editDialog: $("edit-dialog"),
  editFilename: $("edit-filename"),
  editDescription: $("edit-description"),
  editCount: $("edit-count"),
  editSave: $("edit-save"),

  confirmDialog: $("confirm-dialog"),
  confirmFilename: $("confirm-filename"),
  confirmDelete: $("confirm-delete"),
};

let editingId = null;
let pendingDeleteId = null;
let searchTimer = null;

/* ---------- 启动 ---------- */

init();

function init() {
  els.uploadBtn.innerHTML = ICONS.upload + " 上传文件";
  bindEvents();
  loadFiles();
}

/* ---------- 事件绑定 ---------- */

function bindEvents() {
  // 选择文件
  els.dropzone.addEventListener("click", () => els.fileInput.click());
  els.dropzone.addEventListener("keydown", (event) => {
    if (event.key === "Enter" || event.key === " ") {
      event.preventDefault();
      els.fileInput.click();
    }
  });
  els.fileInput.addEventListener("change", () => {
    setSelectedFile(els.fileInput.files?.[0] ?? null);
  });
  els.removeFile.addEventListener("click", clearSelectedFile);

  // 拖拽
  ["dragenter", "dragover"].forEach((type) => {
    els.dropzone.addEventListener(type, (event) => {
      event.preventDefault();
      els.dropzone.classList.add("is-dragover");
    });
  });
  ["dragleave", "drop"].forEach((type) => {
    els.dropzone.addEventListener(type, (event) => {
      event.preventDefault();
      els.dropzone.classList.remove("is-dragover");
    });
  });
  els.dropzone.addEventListener("drop", (event) => {
    const file = event.dataTransfer?.files?.[0];
    if (file) setSelectedFile(file);
  });
  // 防止拖到页面其他位置时浏览器直接打开文件
  window.addEventListener("dragover", (event) => event.preventDefault());
  window.addEventListener("drop", (event) => event.preventDefault());

  // 描述字数
  els.description.addEventListener("input", () => {
    els.charCount.textContent = els.description.value.length;
  });

  // 上传
  els.form.addEventListener("submit", handleUpload);

  // 搜索（防抖，重新从第 1 页开始）
  els.search.addEventListener("input", () => {
    state.query = els.search.value.trim();
    state.page = 1;
    els.searchClear.hidden = !state.query;
    clearTimeout(searchTimer);
    searchTimer = setTimeout(() => loadFiles({ withSkeleton: false }), 280);
  });
  els.searchClear.addEventListener("click", () => {
    els.search.value = "";
    state.query = "";
    state.page = 1;
    els.searchClear.hidden = true;
    loadFiles({ withSkeleton: false });
    els.search.focus();
  });

  // 类型筛选
  els.filters.addEventListener("click", (event) => {
    const chip = event.target.closest(".chip");
    if (!chip) return;
    state.contentFilter = chip.dataset.filter ?? "";
    state.page = 1;
    [...els.filters.children].forEach((item) =>
      item.classList.toggle("is-active", item === chip)
    );
    loadFiles({ withSkeleton: false });
  });

  // 分页
  els.prevPage.addEventListener("click", () => setPage(state.page - 1));
  els.nextPage.addEventListener("click", () => setPage(state.page + 1));

  // 文件卡片操作（事件委托）
  els.grid.addEventListener("click", (event) => {
    const button = event.target.closest("[data-action]");
    if (!button) return;
    const card = button.closest(".file-card");
    const file = findFile(Number(card?.dataset.id));
    if (!file) return;
    if (button.dataset.action === "edit") openEdit(file);
    if (button.dataset.action === "delete") openDelete(file);
  });

  // 打开上传弹窗（英雄区、工具栏、空状态共用）
  document.querySelectorAll("[data-open-upload]").forEach((button) => {
    button.addEventListener("click", openUploadDialog);
  });

  // 上传弹窗：上传中不允许关闭
  els.uploadDialog.addEventListener("cancel", (event) => {
    if (state.uploading) event.preventDefault();
  });
  els.uploadDialog.addEventListener("close", () => {
    if (!state.uploading) resetUploadForm();
  });
  els.uploadDialog.addEventListener("click", closeOnBackdrop);

  // 编辑弹窗
  els.editDescription.addEventListener("input", updateEditCount);
  els.editSave.addEventListener("click", saveDescription);
  els.editDialog.addEventListener("click", closeOnBackdrop);

  // 删除弹窗
  els.confirmDelete.addEventListener("click", confirmDelete);
  els.confirmDialog.addEventListener("click", closeOnBackdrop);

  // 所有 data-close 按钮
  document.querySelectorAll("[data-close]").forEach((button) => {
    button.addEventListener("click", () => {
      const dialog = button.closest("dialog");
      if (dialog === els.uploadDialog && state.uploading) return;
      dialog?.close();
    });
  });
}

function openUploadDialog() {
  if (!els.uploadDialog.open) els.uploadDialog.showModal();
  els.dropzone.focus();
}

/* ---------- 数据加载 ---------- */

async function loadFiles({ withSkeleton = true } = {}) {
  state.listController?.abort();
  const controller = new AbortController();
  state.listController = controller;

  if (withSkeleton && state.files.length === 0) renderSkeletons();
  els.grid.classList.add("is-loading");

  const params = new URLSearchParams({
    page: String(state.page),
    page_size: String(state.pageSize),
  });
  if (state.query) params.set("q", state.query);
  if (state.contentFilter) params.set("content_type", state.contentFilter);

  try {
    const response = await fetch(`${API}?${params}`, { signal: controller.signal });
    const body = await readJson(response);
    if (!response.ok) throw new Error(errorMessage(body, response.status));

    state.files = body.items ?? [];
    state.total = body.total ?? 0;
    state.totalSize = body.total_size ?? 0;
    state.page = body.page ?? 1;
    state.pages = body.pages ?? 1;
    render();
  } catch (error) {
    if (error.name === "AbortError") return;
    state.files = [];
    state.total = 0;
    state.totalSize = 0;
    state.page = 1;
    state.pages = 1;
    render();
    toast(error.message || "加载文件列表失败", "error");
  } finally {
    if (state.listController === controller) {
      els.grid.classList.remove("is-loading");
    }
  }
}

/* ---------- 渲染 ---------- */

function render() {
  els.countBadge.textContent = String(state.total);
  renderStats();

  if (state.files.length === 0) {
    els.grid.innerHTML = "";
    els.empty.hidden = false;
    els.pagination.hidden = true;
    updateEmptyCopy();
    return;
  }

  els.empty.hidden = true;
  els.grid.innerHTML = state.files.map(fileCard).join("");
  els.pagination.hidden = state.pages <= 1;
  els.pageInfo.textContent = `${state.page} / ${state.pages}`;
  els.prevPage.disabled = state.page <= 1;
  els.nextPage.disabled = state.page >= state.pages;
}

function setPage(page) {
  if (page < 1 || page > state.pages || page === state.page) return;
  state.page = page;
  loadFiles({ withSkeleton: false });
  window.scrollTo({ top: els.grid.offsetTop - 120, behavior: "smooth" });
}

function fileCard(file) {
  const meta = describeFile(file);
  const description = file.description
    ? escapeHtml(file.description)
    : "暂无描述";

  return `
    <article class="file-card" data-id="${file.id}">
      <div class="file-main">
        <div class="file-icon tone-${meta.tone}">${ICONS[meta.icon]}</div>
        <div class="file-title">
          <h3 title="${escapeAttr(file.filename)}">${escapeHtml(file.filename)}</h3>
          <p>${escapeHtml(meta.label)} · ${formatBytes(file.size_bytes)}</p>
        </div>
      </div>
      <p class="file-description${file.description ? "" : " is-empty"}"
         title="${escapeAttr(file.description || "")}">${description}</p>
      <div class="file-footer">
        <time datetime="${escapeAttr(file.uploaded_at)}"
              title="${escapeAttr(formatFullDate(file.uploaded_at))}">${relativeTime(file.uploaded_at)}</time>
        <div class="file-actions">
          <a class="icon-btn" href="${escapeAttr(file.download_path)}"
             download title="下载" aria-label="下载 ${escapeAttr(file.filename)}">${ICONS.download}</a>
          <button type="button" class="icon-btn" data-action="edit"
                  title="修改描述" aria-label="修改描述">${ICONS.edit}</button>
          <button type="button" class="icon-btn danger" data-action="delete"
                  title="删除" aria-label="删除">${ICONS.trash}</button>
        </div>
      </div>
    </article>`;
}

function renderSkeletons(count = 6) {
  els.empty.hidden = true;
  els.grid.innerHTML = Array.from(
    { length: count },
    () => `
      <div class="skeleton-card" aria-hidden="true">
        <div class="sk-row">
          <div class="sk sk-icon"></div>
          <div style="flex:1;display:flex;flex-direction:column;gap:8px">
            <div class="sk sk-line wide"></div>
            <div class="sk sk-line mid"></div>
          </div>
        </div>
        <div class="sk sk-block"></div>
        <div class="sk sk-footer"></div>
        <div class="sk sk-line mid"></div>
      </div>`
  ).join("");
}

function renderStats() {
  els.statCount.textContent = String(state.total);
  els.statSize.textContent = formatBytes(state.totalSize);
  els.statRecent.textContent = `${state.page} / ${state.pages}`;
}

function updateEmptyCopy() {
  const filtering = Boolean(state.query || state.contentFilter);
  const title = els.empty.querySelector("h3");
  const text = els.empty.querySelector("p");
  if (filtering) {
    title.textContent = "没有匹配的文件";
    text.textContent = "换一个关键词或类型试试，也可以直接上传新文件。";
    els.emptyUpload.textContent = "上传文件";
  } else {
    title.textContent = "文件库还是空的";
    text.textContent = "打开上传窗口拖一个文件进去，几秒钟就能看到它出现在这里。";
    els.emptyUpload.textContent = "上传第一个文件";
  }
}

/* ---------- 文件选择 ---------- */

function setSelectedFile(file) {
  if (!file) return;
  state.selectedFile = file;
  const meta = describeFile({ filename: file.name, content_type: file.type });
  els.previewIcon.className = `file-icon tone-${meta.tone}`;
  els.previewIcon.innerHTML = ICONS[meta.icon];
  els.previewName.textContent = file.name;
  els.previewSize.textContent = `${meta.label} · ${formatBytes(file.size)}`;
  els.preview.hidden = false;
  els.dropzone.hidden = true;
  els.uploadBtn.innerHTML = ICONS.upload + " 上传文件";
  els.uploadBtn.disabled = state.uploading;
  els.fileInput.value = "";
}

function clearSelectedFile() {
  state.selectedFile = null;
  els.preview.hidden = true;
  els.dropzone.hidden = false;
  els.uploadBtn.disabled = true;
  els.fileInput.value = "";
}

/* ---------- 上传 ---------- */

async function handleUpload(event) {
  event.preventDefault();
  if (state.uploading || !state.selectedFile) return;

  const formData = new FormData();
  formData.append("file", state.selectedFile, state.selectedFile.name);
  formData.append("description", els.description.value.trim());

  state.uploading = true;
  setUploadingUI(true);

  try {
    const created = await uploadWithProgress(formData);
    toast(`已上传「${created.filename}」`, "success");
    resetUploadForm();
    els.uploadDialog.close();
    resetFilters();
    state.page = 1;
    await loadFiles({ withSkeleton: false });
  } catch (error) {
    toast(error.message || "上传失败，请稍后重试", "error");
  } finally {
    state.uploading = false;
    setUploadingUI(false);
  }
}

function uploadWithProgress(formData) {
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    xhr.open("POST", API);
    xhr.responseType = "json";

    xhr.upload.addEventListener("progress", (event) => {
      if (!event.lengthComputable) return;
      setProgress(Math.round((event.loaded / event.total) * 100));
    });

    xhr.addEventListener("load", () => {
      const body = xhr.response ?? safeParse(xhr.responseText);
      if (xhr.status >= 200 && xhr.status < 300) {
        setProgress(100);
        resolve(body);
      } else {
        reject(new Error(errorMessage(body, xhr.status)));
      }
    });
    xhr.addEventListener("error", () =>
      reject(new Error("网络错误：请确认后端服务正在运行"))
    );
    xhr.addEventListener("timeout", () => reject(new Error("上传超时")));

    xhr.send(formData);
  });
}

function setUploadingUI(uploading) {
  els.uploadBtn.disabled = uploading || !state.selectedFile;
  els.uploadBtn.innerHTML = uploading
    ? '<span class="spinner" aria-hidden="true"></span> 上传中…'
    : ICONS.upload + " 上传文件";
  if (uploading) {
    els.progressWrap.hidden = false;
    setProgress(0);
  } else {
    els.progressWrap.hidden = true;
    setProgress(0);
  }
}

function setProgress(percent) {
  const value = Math.max(0, Math.min(100, percent));
  els.progressFill.style.width = `${value}%`;
  els.progressLabel.textContent = `${value}%`;
}

function resetFilters() {
  state.query = "";
  state.contentFilter = "";
  state.page = 1;
  els.search.value = "";
  els.searchClear.hidden = true;
  [...els.filters.children].forEach((chip, index) =>
    chip.classList.toggle("is-active", index === 0)
  );
}

function resetUploadForm() {
  state.selectedFile = null;
  els.form.reset();
  els.charCount.textContent = "0";
  els.preview.hidden = true;
  els.dropzone.hidden = false;
  els.progressWrap.hidden = true;
  setProgress(0);
  els.uploadBtn.innerHTML = ICONS.upload + " 上传文件";
  els.uploadBtn.disabled = true;
}

/* ---------- 编辑描述 ---------- */

function openEdit(file) {
  editingId = file.id;
  els.editFilename.textContent = file.filename;
  els.editDescription.value = file.description || "";
  updateEditCount();
  els.editDialog.showModal();
  els.editDescription.focus();
  els.editDescription.setSelectionRange(
    els.editDescription.value.length,
    els.editDescription.value.length
  );
}

function updateEditCount() {
  els.editCount.textContent = String(els.editDescription.value.length);
}

async function saveDescription() {
  if (editingId == null) return;
  const description = els.editDescription.value.trim();
  els.editSave.disabled = true;

  try {
    const response = await fetch(`${API}/${editingId}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ description }),
    });
    const body = await readJson(response);
    if (!response.ok) throw new Error(errorMessage(body, response.status));
    els.editDialog.close();
    toast("描述已更新", "success");
    await loadFiles({ withSkeleton: false });
  } catch (error) {
    toast(error.message || "更新失败", "error");
  } finally {
    els.editSave.disabled = false;
  }
}

/* ---------- 删除 ---------- */

function openDelete(file) {
  pendingDeleteId = file.id;
  els.confirmFilename.textContent = file.filename;
  els.confirmDialog.showModal();
}

async function confirmDelete() {
  if (pendingDeleteId == null) return;
  els.confirmDelete.disabled = true;

  try {
    const response = await fetch(`${API}/${pendingDeleteId}`, { method: "DELETE" });
    if (!response.ok) {
      const body = await readJson(response);
      throw new Error(errorMessage(body, response.status));
    }
    els.confirmDialog.close();
    toast("文件已删除", "success");
    await loadFiles({ withSkeleton: false });
  } catch (error) {
    toast(error.message || "删除失败", "error");
  } finally {
    els.confirmDelete.disabled = false;
  }
}

/* ---------- Toast ---------- */

function toast(message, type = "info") {
  const icon = type === "success" ? ICONS.check : type === "error" ? ICONS.alert : ICONS.info;
  const item = document.createElement("div");
  item.className = `toast toast-${type}`;
  item.setAttribute("role", type === "error" ? "alert" : "status");
  item.innerHTML = `
    <span class="toast-icon">${icon}</span>
    <p>${escapeHtml(message)}</p>
    <button type="button" class="toast-close" aria-label="关闭通知">${ICONS.close}</button>`;

  const remove = () => {
    if (!item.isConnected) return;
    item.classList.add("is-leaving");
    setTimeout(() => item.remove(), 220);
  };

  item.querySelector(".toast-close").addEventListener("click", remove);
  els.toasts.append(item);
  setTimeout(remove, 4200);
}

/* ---------- 工具函数 ---------- */

function describeFile({ filename = "", content_type = "" } = {}) {
  const type = String(content_type || "").toLowerCase();
  const ext = filename.includes(".")
    ? filename.split(".").pop().toLowerCase()
    : "";

  if (type.startsWith("image/")) return { label: "图片", icon: "image", tone: "pink" };
  if (type.startsWith("video/")) return { label: "视频", icon: "video", tone: "violet" };
  if (type.startsWith("audio/")) return { label: "音频", icon: "audio", tone: "amber" };
  if (type.includes("pdf") || ext === "pdf") return { label: "PDF", icon: "pdf", tone: "red" };
  if (["zip", "rar", "7z", "tar", "gz", "bz2"].includes(ext) || type.includes("zip"))
    return { label: "压缩包", icon: "archive", tone: "orange" };
  if (["js", "mjs", "ts", "tsx", "jsx", "py", "html", "css", "sh", "sql", "java", "go", "rs", "c", "cpp"].includes(ext))
    return { label: "代码", icon: "code", tone: "teal" };
  if (type.startsWith("text/") || ["txt", "md", "csv", "json", "log", "xml", "yaml", "yml"].includes(ext))
    return { label: "文本", icon: "text", tone: "blue" };
  return { label: "文件", icon: "file", tone: "slate" };
}

function formatBytes(bytes) {
  if (!Number.isFinite(bytes) || bytes < 0) return "—";
  if (bytes < 1024) return `${bytes} B`;
  const units = ["KB", "MB", "GB", "TB"];
  let value = bytes / 1024;
  let index = 0;
  while (value >= 1024 && index < units.length - 1) {
    value /= 1024;
    index += 1;
  }
  return `${value >= 100 ? value.toFixed(0) : value.toFixed(1)} ${units[index]}`;
}

function relativeTime(iso) {
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return "—";
  const seconds = Math.round((Date.now() - date.getTime()) / 1000);
  if (seconds < 60) return "刚刚";
  const minutes = Math.round(seconds / 60);
  if (minutes < 60) return `${minutes} 分钟前`;
  const hours = Math.round(minutes / 60);
  if (hours < 24) return `${hours} 小时前`;
  const days = Math.round(hours / 24);
  if (days < 30) return `${days} 天前`;
  return date.toLocaleDateString("zh-CN", {
    year: "numeric",
    month: "short",
    day: "numeric",
  });
}

function formatFullDate(iso) {
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return "";
  return date.toLocaleString("zh-CN", {
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  });
}

function findFile(id) {
  return state.files.find((file) => file.id === id) || null;
}

async function readJson(response) {
  try {
    return await response.json();
  } catch {
    return null;
  }
}

function safeParse(text) {
  try {
    return JSON.parse(text);
  } catch {
    return null;
  }
}

function errorMessage(body, status) {
  const detail = body?.detail;
  if (typeof detail === "string" && detail) return detail;
  if (Array.isArray(detail) && detail.length) {
    return detail.map((item) => item.msg || "参数不合法").join("；");
  }
  if (status === 413) return "文件超过大小限制";
  if (status === 404) return "文件不存在或已被删除";
  return `请求失败（HTTP ${status}）`;
}

function escapeHtml(value) {
  return String(value ?? "").replace(/[&<>"']/g, (char) => {
    return {
      "&": "&amp;",
      "<": "&lt;",
      ">": "&gt;",
      '"': "&quot;",
      "'": "&#39;",
    }[char];
  });
}

function escapeAttr(value) {
  return escapeHtml(value);
}

function closeOnBackdrop(event) {
  if (event.target !== event.currentTarget) return;
  if (event.currentTarget === els.uploadDialog && state.uploading) return;
  event.currentTarget.close();
}
