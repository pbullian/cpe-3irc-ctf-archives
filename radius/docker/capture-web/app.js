'use strict';
const byId = id => document.getElementById(id);
const labels = {
  idle: 'Prêt à capturer.', starting: 'Ouverture de la capture…',
  running: 'Capture en cours. Faites votre essai depuis le PC.',
  stopping: 'Enregistrement du fichier…', done: 'Capture terminée. Le fichier est prêt.',
  error: 'La capture a échoué. Consultez la sortie de tcpdump ci-dessous.'
};
let activeName = null;
let pending;
function render(state) {
  activeName = state.name;
  byId('status').textContent = labels[state.phase];
  byId('start').disabled = !['idle','done','error'].includes(state.phase);
  byId('stop').disabled = state.phase !== 'running';
  const download = byId('download');
  download.hidden = !state.download;
  if (state.download) download.href = '/captures/' + state.download;
  else download.removeAttribute('href');
  const trace = byId('trace');
  const follow = trace.scrollHeight - trace.clientHeight - trace.scrollTop < 12;
  const text = state.lines.join('\n') || 'En attente des premiers paquets.';
  if (trace.textContent !== text) {
    trace.textContent = text;
    if (follow) trace.scrollTop = trace.scrollHeight;
  }
}
function update(action) {
  if (pending) return action ? pending.then(() => update(action)) : pending;
  pending = requestState(action).finally(() => { pending = null; });
  return pending;
}
async function requestState(action) {
  if (action) byId('start').disabled = byId('stop').disabled = true;
  try {
    const response = await fetch(action || '/state', action
      ? {method:'POST', headers:{'X-Atelier':'capture'}} : {});
    if (!response.ok) throw Error('capture');
    render(await response.json());
  } catch {
    byId('status').textContent = 'Connexion au conteneur aaa interrompue. Vérifiez que le TP est démarré.';
    byId('start').disabled = byId('stop').disabled = true;
  }
}
byId('start').onclick = () => update('/start');
byId('stop').onclick = () => update('/stop/' + activeName);
update();
setInterval(() => update(), 750);
