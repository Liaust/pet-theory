const interest = document.getElementById("interest");
const topic = document.getElementById("topic");
const emptyTopic = topic.textContent;
const examples = Array.from(document.querySelectorAll("[data-example]"));
const preferences = Array.from(document.querySelectorAll(".preferences select"));

function updateBrief() {
  const subject = interest.value.trim();
  const choices = preferences.filter(field => field.value).map(field => field.value);
  document.getElementById("choices").textContent = choices.length
    ? "My preferences are “" + choices.join("”, “") + "”. "
    : "";
  const example = examples.find(button => button.dataset.example === subject);
  const approach = /[?？]$/.test(subject)
    ? "Look for existing answers and check what they leave unresolved."
    : "Help me turn this interest into questions I could help answer.";
  topic.textContent = subject
    ? "My starting point is “" + subject + "”\n" + (example?.dataset.angle || approach)
    : emptyTopic;
  document.querySelector("#start .feedback").textContent = "";
  document.querySelector("#start [data-copy] use").setAttribute("href", "#copy");
}

interest.addEventListener("input", updateBrief);
for (const field of preferences) field.addEventListener("change", updateBrief);
for (const button of examples) {
  button.addEventListener("click", () => {
    interest.value = button.dataset.example;
    updateBrief();
    interest.focus({ preventScroll: true });
  });
}
document.querySelector(".compose").hidden = false;

for (const button of document.querySelectorAll("[data-copy]")) {
  const prompt = document.getElementById(button.dataset.copy);
  const feedback = button.parentElement.querySelector(".feedback");
  const icon = button.querySelector("use");
  button.hidden = false;
  button.addEventListener("click", async () => {
    const text = prompt.textContent.trim();
    try {
      await navigator.clipboard.writeText(text);
      if (text !== prompt.textContent.trim()) return;
      icon.setAttribute("href", "#check");
      feedback.textContent = "Copied. Paste into your agent to begin.";
    } catch {
      icon.setAttribute("href", "#copy");
      prompt.closest("details").open = true;
      window.getSelection().selectAllChildren(prompt);
      feedback.textContent = "Copy the selected text and paste it into your agent.";
    }
  });
}

const dog = document.querySelector(".dog");
const caption = document.querySelector(".mascot span");
const questions = [
  "What would change your mind?",
  "Does “more rain” mean more minutes or more millimetres?",
  "Do the crows show up at dawn, or do the birdwatchers?",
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

const measures = document.querySelector(".comparison fieldset");
function updateChart() {
  const selected = measures.querySelector("input:checked").value;
  for (const chart of document.querySelectorAll(".chart")) chart.hidden = chart.id !== selected;
}
measures.addEventListener("change", updateChart);
updateChart();
measures.hidden = false;
window.addEventListener("pageshow", () => {
  updateBrief();
  updateChart();
});

document.fonts.ready.then(() => {
  if (!document.fonts.check("16px Anton")) document.body.classList.add("system-type");
});
