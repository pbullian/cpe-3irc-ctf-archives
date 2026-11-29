'use strict';
const find = id => document.getElementById(id);
const history = [];
const buttons = [...document.querySelectorAll('button')];

function label(packet) {
  return packet.from + ' → ' + packet.to + '  ·  ' + packet.message + '  ·  ID ' + packet.id;
}
function drawPackets(packets) {
  const area = find('packets');
  area.replaceChildren();
  if (!packets.length) area.textContent = 'Aucun paquet RADIUS observé entre R1 et AAA.';
  for (const packet of packets) {
    const detail = document.createElement('details');
    detail.className = 'pt';
    const summary = document.createElement('summary');
    summary.textContent = label(packet);
    const fields = document.createElement('pre');
    fields.textContent = packet.attributes.join('\n') || 'Aucun des attributs suivis dans ce paquet.';
    detail.append(summary, fields);
    area.append(detail);
  }
}
async function submit(action, data) {
  const output = find(action + '-result');
  output.hidden = false;
  output.textContent = 'En cours…';
  for (const button of buttons) button.disabled = true;
  if (action === 'login') find('packets').textContent = 'Capture en cours…';
  try {
    const response = await fetch('/' + action, {method: 'POST',
      headers: {'Content-Type': 'application/json'}, body: JSON.stringify(data)});
    const result = await response.json();
    if (!response.ok) throw Error(result.error || 'Manipulation impossible.');
    output.textContent = result.output;
    if (action === 'login') drawPackets(result.packets);
    const name = {server: 'Configuration AAA', router: 'Configuration R1',
      login: 'Essai SSH · ' + data.user + ' · ' + data.action, journal: 'Journal AAA'}[action];
    const lines = [new Date().toISOString() + ' · ' + name, result.output];
    for (const p of result.packets) lines.push(label(p), ...p.attributes.map(a => '  ' + a));
    history.push(lines.join('\n'));
  } catch (error) {
    output.textContent = error.message;
    if (action === 'login') find('packets').textContent = 'Capture indisponible pour cet essai.';
  } finally {
    for (const button of buttons) button.disabled = false;
    find('export').disabled = history.length === 0;
  }
}
for (const form of document.forms) {
  form.addEventListener('submit', event => {
    event.preventDefault();
    submit(form.id, Object.fromEntries(new FormData(form)));
  });
}
find('journal').onclick = () => submit('journal', {});
find('export').onclick = () => {
  const url = URL.createObjectURL(new Blob([history.join('\n\n') + '\n'], {type: 'text/plain;charset=utf-8'}));
  const anchor = document.createElement('a');
  anchor.href = url;
  anchor.download = 'mes-essais-radius.txt';
  anchor.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
};
