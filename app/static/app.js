const form = document.querySelector("#chat-form");
const questionInput = document.querySelector("#question");
const sendButton = document.querySelector("#send-button");
const welcome = document.querySelector("#welcome");
const messages = document.querySelector("#messages");
const connectionStatus = document.querySelector("#connection-status");
const newChatButton = document.querySelector("#new-chat");

function resizeInput() {
  questionInput.style.height = "auto";
  questionInput.style.height = `${Math.min(questionInput.scrollHeight, 120)}px`;
}

function setBusy(isBusy) {
  sendButton.disabled = isBusy || !questionInput.value.trim();
  questionInput.disabled = isBusy;
}

function addMessage(role, text) {
  const message = document.createElement("article");
  message.className = `message ${role}`;
  if (role === "assistant") {
    const avatar = document.createElement("span");
    avatar.className = "assistant-avatar";
    avatar.setAttribute("aria-hidden", "true");
    avatar.innerHTML = '<svg viewBox="0 0 32 32" fill="none"><path d="m16 4 3.1 8.9L28 16l-8.9 3.1L16 28l-3.1-8.9L4 16l8.9-3.1L16 4Z" fill="currentColor"/></svg>';
    message.append(avatar);
  }

  const body = document.createElement("div");
  body.className = "message-body";
  if (role === "assistant") {
    const label = document.createElement("p");
    label.className = "message-label";
    label.textContent = "Lumen";
    body.append(label);
  }

  const content = document.createElement("div");
  content.className = role === "assistant" ? "answer-text" : "";
  content.textContent = text;
  body.append(content);
  message.append(body);
  messages.append(message);
  message.scrollIntoView({ behavior: "smooth", block: "nearest" });
  return { message, body, content };
}

function addSources(body, sources) {
  if (!sources.length) return;

  const sourceList = document.createElement("div");
  sourceList.className = "source-list";
  for (const source of sources) {
    const chip = document.createElement("span");
    chip.className = "source-chip";
    chip.innerHTML = '<svg viewBox="0 0 16 16" fill="none" aria-hidden="true"><path d="M4.5 2.5h4.8l3.2 3.2v7.8h-8V2.5Z" stroke="currentColor" stroke-width="1.2" stroke-linejoin="round"/><path d="M9 2.8v3h3" stroke="currentColor" stroke-width="1.2" stroke-linejoin="round"/></svg>';
    const name = document.createElement("span");
    name.textContent = source.name;
    chip.append(name);
    sourceList.append(chip);
  }
  body.append(sourceList);

  const excerpt = sources[0].excerpt;
  if (excerpt) {
    const citation = document.createElement("div");
    citation.className = "source-excerpt";
    citation.textContent = `From ${sources[0].name}: “${excerpt}”`;
    body.append(citation);
  }
}

async function submitQuestion(question) {
  const normalizedQuestion = question.trim();
  if (!normalizedQuestion || questionInput.disabled) return;

  welcome.hidden = true;
  addMessage("user", normalizedQuestion);
  questionInput.value = "";
  resizeInput();
  setBusy(true);

  const pending = addMessage("assistant", "");
  const label = pending.body.querySelector(".message-label");
  label.textContent = "Thinking";
  pending.content.innerHTML = '<span class="typing-dots" aria-label="Generating answer"><span></span><span></span><span></span></span>';

  try {
    const response = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question: normalizedQuestion }),
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || "Something went wrong. Please try again.");

    label.textContent = "Lumen";
    pending.content.textContent = result.answer;
    addSources(pending.body, result.sources || []);
  } catch (error) {
    label.textContent = "Unable to answer";
    pending.content.className = "error-message";
    pending.content.textContent = error.message || "The assistant couldn't connect. Please try again.";
  } finally {
    questionInput.disabled = false;
    questionInput.focus();
    setBusy(false);
  }
}

form.addEventListener("submit", (event) => {
  event.preventDefault();
  submitQuestion(questionInput.value);
});

questionInput.addEventListener("input", () => {
  resizeInput();
  sendButton.disabled = !questionInput.value.trim() || questionInput.disabled;
});

questionInput.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && !event.shiftKey) {
    event.preventDefault();
    form.requestSubmit();
  }
});

document.querySelectorAll(".suggestion-card").forEach((button) => {
  button.addEventListener("click", () => submitQuestion(button.dataset.question));
});

newChatButton.addEventListener("click", () => {
  messages.replaceChildren();
  welcome.hidden = false;
  questionInput.value = "";
  resizeInput();
  setBusy(false);
  questionInput.focus();
});

document.addEventListener("keydown", (event) => {
  if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "k") {
    event.preventDefault();
    newChatButton.click();
  }
});

fetch("/api/status")
  .then((response) => {
    if (!response.ok) throw new Error("Not connected");
    connectionStatus.classList.remove("offline");
    connectionStatus.title = "Connected to the RAG application";
  })
  .catch(() => {
    connectionStatus.classList.add("offline");
    connectionStatus.title = "RAG server connection unavailable";
  });
