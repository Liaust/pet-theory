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
dog.title = "Ask Reviewer 2";
dog.setAttribute("aria-label", "Get a question from Reviewer 2");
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
window.addEventListener("pageshow", updateChart);

const copy = document.getElementById("copy-command");
if (navigator.clipboard?.writeText) {
  copy.hidden = false;
  let reset;
  copy.addEventListener("click", async () => {
    const command = document.getElementById("install-command");
    try {
      await navigator.clipboard.writeText(command.textContent);
      copy.textContent = "Copied";
    } catch {
      window.getSelection()?.selectAllChildren(command);
      copy.textContent = "Selected";
    }
    clearTimeout(reset);
    reset = setTimeout(() => { copy.textContent = "Copy"; }, 2300);
  });
}

document.fonts.ready.then(() => {
  if (!document.fonts.check("16px Anton")) document.body.classList.add("system-type");
});
