const form = document.querySelector('#quiz');
const statusText = form.querySelector('output');
const submitButton = form.querySelector('#submitAnswer');
const retryButton = document.querySelector('#retry');
const compare = document.querySelector('#compare');
retryButton.onclick = save;
let pending = false, dirty = false, conflict = false;
async function save() {
  dirty = true;
  if (pending || conflict) return;
  retryButton.hidden = true;
  pending = true;
  submitButton.disabled = true;
  while (dirty) {
    dirty = false;
    statusText.textContent = 'Saving…';
    const data = new FormData(form);
    data.set('action', 'save');
    try {
      const response = await fetch(location.href, {method:'POST', body:data});
      if (response.status === 409) {
        conflict = true;
        pending = false;
        dirty = true;
        compare.hidden = false;
        statusText.textContent = 'Saved version changed. Compare both tabs, then continue in the saved tab.';
        return;
      }
      if (!response.ok || response.redirected) throw Error();
      const saved = await response.json();
      if (saved.revision !== Number(data.get('revision')) + 1) throw Error();
      form.elements.revision.value = saved.revision;
      statusText.textContent = 'Saved';
    } catch {
      statusText.textContent = 'Save unconfirmed. Keep this tab open and retry.';
      retryButton.hidden = false;
      pending = false;
      dirty = true;
      return;
    }
  }
  pending = false;
  submitButton.disabled = false;
}
form.onchange = save;
document.querySelector('#clear').onclick = () => {
  for (const option of form.elements.answer) option.checked = false;
  save();
};
window.addEventListener('online', () => { if (dirty) save(); });
window.addEventListener('beforeunload', event => {
  if (pending || dirty || conflict) {
    event.preventDefault();
    event.returnValue = true;
  }
});
form.onsubmit = () => !pending && !dirty && confirm(form.elements.answer.value ? 'Submit this answer?' : 'Submit unanswered?');
