const button = document.querySelector("button");
const promptText = document.querySelector("#prompt");
const statusLine = document.querySelector('[role="status"]');
button.hidden = false;
button.addEventListener("click", async () => {
    try {
        await navigator.clipboard.writeText(promptText.textContent);
        statusLine.textContent = "Prompt copied.";
    } catch {
        promptText.parentElement.open = true;
        const range = document.createRange();
        range.selectNodeContents(promptText);
        const selection = window.getSelection();
        selection.removeAllRanges();
        selection.addRange(range);
        statusLine.textContent = "Prompt selected. Press Ctrl+C or ⌘C to copy.";
    }
});

const links = [...document.querySelectorAll("nav a")];
const sections = links.map(a => document.querySelector(a.hash));
function markSection() {
    const bottom = window.scrollY + window.innerHeight >= document.body.scrollHeight - 2;
    let active = 0;
    for (const [i, section] of sections.entries()) {
        if (bottom || section.getBoundingClientRect().top <= window.innerHeight * 0.3) active = i;
    }
    links.forEach((link, i) => {
        if (i === active) link.setAttribute("aria-current", "location");
        else link.removeAttribute("aria-current");
    });
}
window.addEventListener("scroll", markSection, {passive: true});
window.addEventListener("resize", markSection);
markSection();
