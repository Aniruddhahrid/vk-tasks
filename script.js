const chatWindow = document.getElementById("chat-window");
const input = document.getElementById("prompt_box");

function addMessage(role, text) {
  const div = document.createElement("div");
  div.className = `message ${role}`;
  div.innerHTML = marked.parse(text);
  chatWindow.appendChild(div);
  chatWindow.scrollTop = chatWindow.scrollHeight;
}

async function sendMessage() {
  const text = input.value.trim();
  if (!text) return;

  addMessage("user", text);
  input.value = "";

  const thinking = document.createElement("div");
  thinking.className = "message assistant thinking";
  thinking.textContent = "...";
  chatWindow.appendChild(thinking);

  try {
    const res = await fetch("/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message: text }),
    });

    const data = await res.json();
    chatWindow.removeChild(thinking);

    if (!res.ok || data.error) {
      addMessage("assistant", `⚠️ ${data.error || "Something went wrong."}`);
    } else {
      addMessage("assistant", data.reply);
    }
  } catch (e) {
    chatWindow.removeChild(thinking);
    addMessage("assistant", `⚠️ Network error: ${e.message}`);
  }
}

document.getElementById("button").addEventListener("click", sendMessage);
input.addEventListener("keydown", (e) => { if (e.key === "Enter") sendMessage(); });

document.getElementById("reset-btn").addEventListener("click", async () => {
  await fetch("/reset", { method: "POST" });
  chatWindow.innerHTML = "";
});
