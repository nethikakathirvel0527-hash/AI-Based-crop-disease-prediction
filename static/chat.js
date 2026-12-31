(() => {
  const toggleBtn = document.getElementById("chatToggle");
  const chatBox = document.getElementById("chatBox");
  const chatForm = document.getElementById("chatForm");
  const chatInput = document.getElementById("chatInput");
  const chatMessages = document.getElementById("chatMessages");

  if (!toggleBtn || !chatBox || !chatForm || !chatInput || !chatMessages) return;

  toggleBtn.addEventListener("click", () => {
    chatBox.hidden = !chatBox.hidden;
    if (!chatBox.hidden) chatInput.focus();
  });

  function appendMsg(text, cls) {
    const div = document.createElement("div");
    div.className = `chat-msg ${cls}`;
    div.textContent = text;
    chatMessages.appendChild(div);
    chatMessages.scrollTop = chatMessages.scrollHeight;
  }

  appendMsg("Hi! Ask about NPK, spray, or prevention for your crop.", "bot");

  chatForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const message = chatInput.value.trim();
    if (!message) return;

    appendMsg(message, "user");
    chatInput.value = "";

    const diseaseEl = document.querySelector("[data-disease]");
    const disease = window.lastDetectedDisease || diseaseEl?.dataset.disease || "";

    try {
      const res = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message, disease })
      });
      const data = await res.json();
      appendMsg(data.reply || "No response received.", "bot");
    } catch {
      appendMsg("Chat server is busy. Please try again.", "bot");
    }
  });
})();
