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
let submitting = false;
form.onsubmit = event => {
  if (pending || dirty || conflict || submitting) return false;
  const action = event.submitter?.value || 'submit';
  const checked = form.querySelector('input[name="answer"]:checked');
  const hasSkip = !!form.querySelector('button[value="skip"]');
  if (hasSkip && action !== 'skip' && action !== 'unknown' && action !== 'pause' && !checked) {
    statusText.textContent = 'Please choose an answer, or click Skip.';
    const firstOpt = form.querySelector('input[name="answer"]');
    if (firstOpt) firstOpt.focus();
    return false;
  }
  submitting = true;
  if (submitButton) submitButton.disabled = true;
  return true;
};
window.addEventListener('pageshow', () => {
  submitting = false;
  if (submitButton && !pending && !conflict) submitButton.disabled = false;
});
const timer = document.querySelector('[data-seconds]');
if (timer) {
  let deadline = Date.now() + Number(timer.dataset.seconds) * 1000;
  const tick = () => {
    if (deadline === null) return;
    const left = Math.max(0, Math.ceil((deadline - Date.now()) / 1000));
    timer.textContent = Math.floor(left / 60) + ':' + String(left % 60).padStart(2, '0');
  };
  tick();
  setInterval(tick, 1000);
  let sending = false;
  async function heartbeat() {
    if (document.hidden || sending) return;
    sending = true;
    try {
      const body = new FormData();
      body.set('action', 'heartbeat');
      body.set('csrfmiddlewaretoken', form.elements.csrfmiddlewaretoken.value);
      const response = await fetch(location.href, {method: 'POST', body});
      if (!response.ok || response.redirected) throw Error();
      const {seconds} = await response.json();
      deadline = Date.now() + seconds * 1000;
      tick();
    } catch {
      timer.textContent = 'Reconnecting…';
      deadline = null;
    } finally {
      sending = false;
    }
  }
  setInterval(heartbeat, 10000);
  document.addEventListener('visibilitychange', heartbeat);
  window.addEventListener('online', heartbeat);
}
