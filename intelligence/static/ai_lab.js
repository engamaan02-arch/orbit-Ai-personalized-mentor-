const form = document.querySelector("#ask");
form.addEventListener("submit", () => {
  form.querySelector("button").disabled = true;
  form.querySelector("output").textContent = "Checking sources…";
});
window.addEventListener("pageshow", () => {
  form.querySelector("button").disabled = false;
  form.querySelector("output").textContent = "";
});
