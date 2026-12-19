// Логика страницы: проверка ввода, запрос к серверу, показ результата и ошибок.

const SAMPLE_TEXT =
  "Договорились выпустить первую версию в пятницу. Аня подготовит макет, Борис проверит форму.";
const DRAFT_KEY = "meeting-notes-draft";

const el = (id) => document.getElementById(id);
const textarea = el("meeting-text");
const submitButton = el("submit-button");
const inputError = el("input-error");
const states = {
  empty: el("state-empty"),
  loading: el("state-loading"),
  error: el("state-error"),
  result: el("state-result"),
};

let lastResult = null;
let inFlight = false;

function showState(name) {
  for (const [key, node] of Object.entries(states)) node.hidden = key !== name;
  el("copy-button").hidden = name !== "result";
}

function setLoading(isLoading) {
  inFlight = isLoading;
  submitButton.disabled = isLoading;
  submitButton.classList.toggle("loading", isLoading);
  submitButton.querySelector(".button-label").textContent = isLoading ? "Обрабатываю…" : "Получить итоги";
}

function showInputError(message) {
  inputError.textContent = message;
  inputError.hidden = !message;
  textarea.classList.toggle("invalid", Boolean(message));
}

function renderResult(data) {
  el("summary-text").textContent = data.summary;

  const list = el("task-list");
  list.replaceChildren();
  for (const task of data.tasks) {
    const item = document.createElement("li");
    item.className = "task";

    const check = document.createElement("span");
    check.className = "task-check";

    const body = document.createElement("div");
    const title = document.createElement("div");
    title.className = "task-title";
    title.textContent = task.title;
    body.append(title);

    // Ответственного и срок показываем только если модель их нашла в тексте.
    const meta = document.createElement("div");
    meta.className = "task-meta";
    if (task.assignee) meta.append(chip(`👤 ${task.assignee}`));
    if (task.deadline) meta.append(chip(`📅 ${task.deadline}`));
    if (meta.children.length) body.append(meta);

    item.append(check, body);
    list.append(item);
  }

  const hasTasks = data.tasks.length > 0;
  el("no-tasks").hidden = hasTasks;
  el("task-count").textContent = hasTasks ? data.tasks.length : "";
  showState("result");
}

function chip(text) {
  const node = document.createElement("span");
  node.className = "chip";
  node.textContent = text;
  return node;
}

async function submit() {
  if (inFlight) return;

  // Пустой текст или одни пробелы — подсказываем и НЕ отправляем запрос.
  const text = textarea.value.trim();
  if (!text) {
    showInputError("Вставьте текст встречи — без него нечего разбирать.");
    textarea.focus();
    return;
  }
  showInputError("");

  setLoading(true);
  showState("loading");
  try {
    const response = await fetch("/api/summarize", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text }),
    });
    const data = await response.json().catch(() => null);

    if (!response.ok) {
      throw new Error(errorMessage(response.status, data));
    }
    lastResult = data;
    renderResult(data);
  } catch (error) {
    el("error-message").textContent =
      error instanceof TypeError ? "Нет связи с сервером. Проверьте интернет и повторите." : error.message;
    showState("error");
  } finally {
    setLoading(false);
  }
}

function errorMessage(status, data) {
  if (status === 422) return "Текст слишком длинный. Сократите его и попробуйте снова.";
  if (data && typeof data.detail === "string") return data.detail;
  return "Не получилось обработать встречу. Попробуйте ещё раз.";
}

function resultAsText(data) {
  const lines = ["Резюме встречи", data.summary, "", "Задачи"];
  if (!data.tasks.length) lines.push("На встрече задачи не обсуждались.");
  for (const task of data.tasks) {
    const parts = [task.assignee, task.title].filter(Boolean).join(" — ");
    lines.push(`• ${parts}${task.deadline ? ` (до: ${task.deadline})` : ""}`);
  }
  return lines.join("\n");
}

// --- События ---

submitButton.addEventListener("click", submit);
el("retry-button").addEventListener("click", submit);

textarea.addEventListener("keydown", (event) => {
  if ((event.ctrlKey || event.metaKey) && event.key === "Enter") submit();
});

textarea.addEventListener("input", () => {
  el("char-count").textContent = textarea.value.length.toLocaleString("ru-RU");
  if (textarea.value.trim()) showInputError("");
  try { localStorage.setItem(DRAFT_KEY, textarea.value); } catch { /* хранилище недоступно — не страшно */ }
});

el("sample-button").addEventListener("click", () => {
  textarea.value = SAMPLE_TEXT;
  textarea.dispatchEvent(new Event("input"));
  textarea.focus();
});

el("copy-button").addEventListener("click", async () => {
  if (!lastResult) return;
  const button = el("copy-button");
  try {
    await navigator.clipboard.writeText(resultAsText(lastResult));
    button.textContent = "Скопировано ✓";
  } catch {
    button.textContent = "Не удалось скопировать";
  }
  setTimeout(() => (button.textContent = "Скопировать"), 1800);
});

// Восстанавливаем черновик, если страницу случайно перезагрузили.
try {
  const draft = localStorage.getItem(DRAFT_KEY);
  if (draft) {
    textarea.value = draft;
    textarea.dispatchEvent(new Event("input"));
  }
} catch { /* без черновика тоже работает */ }
