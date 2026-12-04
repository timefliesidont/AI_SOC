const replayForm = document.querySelector("[data-replay-form]");

if (replayForm) {
  const buttons = [...replayForm.querySelectorAll("button[type=submit]")];
  const captions = buttons.map((button) => button.textContent);
  replayForm.addEventListener("submit", (event) => {
    if (replayForm.getAttribute("aria-busy") === "true") {
      event.preventDefault();
      return;
    }
    replayForm.setAttribute("aria-busy", "true");
    const submitter = event.submitter || buttons[0];
    submitter.textContent = submitter.dataset.working;
  });
  window.addEventListener("pageshow", () => {
    replayForm.removeAttribute("aria-busy");
    buttons.forEach((button, index) => { button.textContent = captions[index]; });
  });
}
