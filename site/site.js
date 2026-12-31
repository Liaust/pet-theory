const root = document.documentElement;
const theme = document.querySelector(".theme");
const system = window.matchMedia("(prefers-color-scheme: dark)");
function applyTheme() {
  const dark = root.dataset.theme === "dark" || (!root.dataset.theme && system.matches);
  root.classList.toggle("dark", dark);
  document.querySelector('[name="theme-color"]').content = dark ? "#14130F" : "#FF501B";
  theme.title = dark ? "Switch to light mode" : "Switch to dark mode";
  theme.setAttribute("aria-label", theme.title);
}

theme.addEventListener("click", () => {
  root.dataset.theme = root.classList.contains("dark") ? "light" : "dark";
  try { localStorage.setItem("pet-theme", root.dataset.theme); } catch {}
  applyTheme();
});
system.addEventListener("change", applyTheme);
window.addEventListener("pageshow", () => {
  try {
    const saved = localStorage.getItem("pet-theme");
    if (saved === "dark" || saved === "light") root.dataset.theme = saved;
  } catch {}
  applyTheme();
});
applyTheme();
theme.hidden = false;

const dog = document.querySelector(".dog");
if (dog) {
  const caption = document.querySelector(".mascot span");
  const questions = [
    "What would change your mind?",
    "More rain in minutes or millimetres?",
    "Which assumptions are doing the work?",
    "Can somebody else repeat your test?",
    caption.textContent,
  ];
  let question = 0;
  dog.title = "Ask Reviewer 2";
  dog.setAttribute("aria-label", "Ask Reviewer 2");
  dog.disabled = false;
  dog.addEventListener("click", () => {
    caption.textContent = questions[question];
    dog.closest(".mascot").classList.toggle("engaged", question !== questions.length - 1);
    question = (question + 1) % questions.length;
  });
}

for (const field of document.querySelectorAll("fieldset")) {
  const panels = field.nextElementSibling.querySelectorAll("figure");
  function select() {
    const chosen = field.querySelector("input:checked").value;
    for (const panel of panels) panel.hidden = chosen !== panel.id;
  }
  field.addEventListener("change", select);
  window.addEventListener("pageshow", select);
  select();
  field.hidden = false;
}

function enableCopy(buttonId, messageId) {
  const copy = document.getElementById(buttonId);
  const message = document.getElementById(messageId);
  if (!copy || !message || !navigator.clipboard?.writeText) return;
  copy.hidden = false;
  const label = copy.textContent;
  let reset;
  copy.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(message.textContent);
      copy.textContent = "Copied";
    } catch {
      window.getSelection()?.selectAllChildren(message);
      copy.textContent = "Copy manually";
    }
    clearTimeout(reset);
    reset = setTimeout(() => { copy.textContent = label; }, 2300);
  });
}
enableCopy("copy-message", "install-message");
enableCopy("copy-challenge", "challenge-message");

document.fonts.ready.then(() => {
  if (!document.fonts.check("16px Anton")) document.body.classList.add("system-type");
});
