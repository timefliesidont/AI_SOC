const replayForm = document.querySelector("[data-replay-form]");

if (replayForm) {
  const button = replayForm.querySelector("button[type=submit]");
  replayForm.addEventListener("submit", () => {
    replayForm.setAttribute("aria-busy", "true");
    button.textContent = "Running replay…";
    button.disabled = true;
  });
  window.addEventListener("pageshow", () => {
    replayForm.removeAttribute("aria-busy");
    button.textContent = "Run replay";
    button.disabled = false;
  });
}
