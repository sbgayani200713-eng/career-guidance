document.addEventListener("DOMContentLoaded", () => {
  const { escapeHtml, fetchJson } = window.CareerPathUI;

  const messagesEl = document.getElementById("chat-messages");
  const chatForm = document.getElementById("chat-form");
  const chatInput = document.getElementById("chat-input");
  const sendBtn = document.getElementById("chat-send");
  const errorBox = document.getElementById("chat-error");
  const promptButtons = document.querySelectorAll("[data-prompt]");

  const sessionToken =
    sessionStorage.getItem("careerpath_chat_session") ||
    `cp_${Math.random().toString(36).slice(2, 12)}`;
  sessionStorage.setItem("careerpath_chat_session", sessionToken);

  const history = [];

  function appendMessage(role, text, modeLabel = "") {
    const bubble = document.createElement("div");
    bubble.className = `chat-bubble ${role === "user" ? "user" : "bot"}`;

    if (role === "assistant") {
      const tag = modeLabel || "AI Guidance • Verify facts on official portals";
      bubble.innerHTML = `
        <div style="margin-bottom:0.4rem;">
          <span class="badge badge-ai">${escapeHtml(tag)}</span>
        </div>
        <div>${escapeHtml(text)}</div>
      `;
    } else {
      bubble.textContent = text;
    }

    messagesEl.appendChild(bubble);
    messagesEl.scrollTop = messagesEl.scrollHeight;
  }

  async function sendQuestion(question) {
    const clean = question.trim();
    if (clean.length < 2) {
      errorBox.textContent = "Please type a short question (at least 2 characters).";
      errorBox.classList.remove("hidden");
      return;
    }

    errorBox.classList.add("hidden");
    appendMessage("user", clean);
    chatInput.value = "";
    sendBtn.disabled = true;
    sendBtn.textContent = "Thinking...";

    try {
      const data = await fetchJson("/api/chat", {
        method: "POST",
        body: JSON.stringify({
          message: clean,
          session_token: sessionToken,
          history: history.slice(-6),
        }),
      });

      const badge =
        data.generation_mode === "gemini_ai"
          ? "Gemini AI Guidance • Verify on official portals"
          : "Offline Guidance Mode • Verify on official portals";

      appendMessage("assistant", data.reply, badge);
      history.push({ role: "user", content: clean });
      history.push({ role: "assistant", content: data.reply });
    } catch (err) {
      errorBox.textContent = `Chat error: ${err.message}`;
      errorBox.classList.remove("hidden");
    } finally {
      sendBtn.disabled = false;
      sendBtn.textContent = "Send";
      chatInput.focus();
    }
  }

  chatForm.addEventListener("submit", (e) => {
    e.preventDefault();
    sendQuestion(chatInput.value);
  });

  promptButtons.forEach((btn) => {
    btn.addEventListener("click", () => {
      sendQuestion(btn.dataset.prompt || "");
    });
  });
});
