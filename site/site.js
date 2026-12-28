for (const button of document.querySelectorAll("[data-copy]")) {
  const prompt = document.getElementById(button.dataset.copy);
  const feedback = button.parentElement.querySelector(".feedback");
  const icon = button.querySelector("use");
  button.hidden = false;
  button.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(prompt.textContent.trim());
      icon.setAttribute("href", "#check");
      feedback.textContent = "Copied. Paste into your agent to begin.";
    } catch {
      icon.setAttribute("href", "#copy");
      const details = prompt.closest("details");
      details.open = true;
      const selection = window.getSelection();
      selection.selectAllChildren(prompt);
      feedback.textContent = "Select and copy the prompt above, then paste it into your agent.";
    }
  });
}

const dog = document.querySelector(".dog");
const caption = document.querySelector(".mascot span");
const questions = [
  "What would change your mind?",
  "Does “more rain” mean more minutes or more millimetres?",
  "Would you get the same answer at a different station?",
  "Could someone else repeat your test?",
  caption.textContent,
];
let question = 0;
dog.disabled = false;
dog.addEventListener("click", () => {
  caption.textContent = questions[question];
  dog.closest(".mascot").classList.toggle("engaged", question !== questions.length - 1);
  question = (question + 1) % questions.length;
});
