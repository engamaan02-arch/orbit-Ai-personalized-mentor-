const mentorForm = document.querySelector("#mentor-form");
if (mentorForm) {
  const button = mentorForm.querySelector("button[type=submit]");
  const status = mentorForm.querySelector("output");
  let sending = false;
  mentorForm.addEventListener("submit", (event) => {
    if (sending) {
      event.preventDefault();
      return;
    }
    sending = true;
    if (button) button.disabled = true;
    if (status) status.textContent = "Checking authorized sources…";
  });
  window.addEventListener("pageshow", () => {
    sending = false;
    if (button && !mentorForm.querySelector("textarea")?.disabled) {
      button.disabled = false;
    }
    if (status) status.textContent = "";
  });
}
const thread = document.querySelector(".mentor-thread");
if (thread) {
  thread.scrollTop = thread.scrollHeight;
}
