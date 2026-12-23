// The submit event runs after native validation, including keyboard submissions.
for (const form of document.querySelectorAll("form[data-submit-once]")) {
  const button = form.querySelector('button[type="submit"]');
  form.addEventListener("submit", (event) => {
    if (event.defaultPrevented) return;
    if (button.disabled) {
      event.preventDefault();
      return;
    }
    button.disabled = true;
  });

  // Back/forward navigation may restore the disabled button from the page cache.
  window.addEventListener("pageshow", () => { button.disabled = false; });
}
