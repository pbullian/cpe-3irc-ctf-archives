'use strict';
const $ = id => document.getElementById(id);
let machine, ready = false, busy = false, partial = '', transcript = [], response = [], active = '', timer;
const forms = ['server','router','login'];
function controls() {
 for (const id of forms) $(id).querySelector('fieldset').disabled = !ready || busy;
 $('journal').disabled = !ready || busy;
 $('export').disabled = transcript.length === 0;
}
function write(label, lines) {
 transcript.push('[' + new Date().toLocaleTimeString('fr-FR') + '] ' + label + '\n' + lines.join('\n'));
 $('trace').textContent = transcript.join('\n\n');
 $('trace').scrollTop = $('trace').scrollHeight;
 controls();
}
function fail(text) {
 clearTimeout(timer);ready=false;busy=false;
 if(machine) machine.destroy();
 machine=undefined;
 $('start').disabled=false;$('start').textContent='Redémarrer mon réseau';$('status').textContent=text;controls();
}
function receive(byte) {
 const ch=String.fromCharCode(byte);
 if(ch!=='\n'){if(ch!=='\r') partial+=ch;return;}
 const line=new TextDecoder().decode(Uint8Array.from(partial,c=>c.charCodeAt(0)));partial='';
 if(line.startsWith('@@FAIL')){fail('SSH n’a pas démarré. Vous pouvez relancer la machine.');return;}
 if(line==='@@READY'){clearTimeout(timer);ready=true;busy=false;$('status').textContent='Réseau prêt. Commencez par le serveur AAA.';controls();return;}
 if(line==='@@BEGIN'){response=[];return;}
 if(line==='@@END'){clearTimeout(timer);busy=false;const out=document.querySelector('output[data-active]');if(out)out.textContent=response.join('\n');write(active,response);$('status').textContent='Manipulation terminée. Résultat dans les traces.';return;}
 if(busy)response.push(line);
}
$('start').onclick=()=>{
 $('start').disabled=true;$('status').textContent='Téléchargement de la machine (environ 24 Mio)…';partial='';
 try {
  machine=new V86({wasm_path:'assets/v86.wasm',memory_size:128*1024*1024,bios:{url:'assets/seabios.bin'},vga_bios:{url:'assets/vgabios.bin'},initial_state:{url:'assets/atelier.zst'},disable_keyboard:true,disable_speaker:true,autostart:true});
  let seeded=false;
  machine.add_listener('serial0-output-byte',receive);
  machine.add_listener('download-error',()=>fail('Téléchargement interrompu. Relancez le réseau.'));
  machine.add_listener('emulator-started',async()=>{
   if(seeded)return;seeded=true;
   const seed=Array.from(crypto.getRandomValues(new Uint8Array(32)),b=>b.toString(16).padStart(2,'0')).join('');
   try {
    const pair=await crypto.subtle.generateKey({name:'ECDSA',namedCurve:'P-256'},true,['sign','verify']);
    const der=new Uint8Array(await crypto.subtle.exportKey('pkcs8',pair.privateKey));
    const key='-----BEGIN PRIVATE KEY-----\n'+btoa(String.fromCharCode(...der))+'\n-----END PRIVATE KEY-----\n';
    machine.serial0_send('seed-'+seed+' '+btoa(key)+'\n');
    $('status').textContent='Démarrage de SSH avec une nouvelle clé hôte…';
   }catch{fail('La création de la clé SSH a échoué. Ouvrez le lien HTTPS de l’atelier.');}
  });
  timer=setTimeout(()=>fail('La machine ne répond pas. Essayez de relancer dans un onglet actif.'),180000);
 }catch{fail('Le navigateur n’a pas pu démarrer WebAssembly. Essayez Chromium ou Firefox sur ordinateur.');}
};
function send(label,args) {
 if(!ready||busy)return;
 busy=true;active=label;response=[];controls();
 const output=$(args[0]+'-result');
 for(const id of forms) $(id+'-result').removeAttribute('data-active');
 if(output){output.dataset.active='yes';output.textContent='En cours…';}
 $('status').textContent=label+' en cours…';
 $('trace').textContent=transcript.concat(label+' …').join('\n\n');
 machine.serial0_send(args.join(' ')+'\n');
 timer=setTimeout(()=>fail('La commande ne répond pas. Les traces précédentes restent exportables.'),180000);
}
for(const id of forms){
 $(id).addEventListener('submit',e=>{
  e.preventDefault();const f=new FormData(e.target);
  const values=id==='server'?['nas','secret','lea','roleLea','sam','roleSam']:id==='router'?['server','auth','acct','secret']:['user','pass','action'];
  const args=values.map(name=>String(f.get(name)||'').trim());
  if(args.some(s=>!/^[-a-zA-Z0-9_.]{1,48}$/.test(s))){$('status').textContent='Utilisez les caractères indiqués sous le premier formulaire.';return;}
  if(id!=='login' && (!/^(\d{1,3}\.){3}\d{1,3}$/.test(args[0]) || args[0].split('.').some(n=>Number(n)>255))){
   $('status').textContent='Vérifiez le format de l’adresse IPv4.';return;
  }
  send({server:'Configuration du serveur AAA',router:'Configuration de R1',login:'Essai SSH : '+args[0]+' / '+args[2]}[id],[id,...args]);
 });
}
$('journal').onclick=()=>send('Journal de comptabilité',['journal']);
$('export').onclick=()=>{const u=URL.createObjectURL(new Blob([transcript.join('\n\n')+'\n'],{type:'text/plain;charset=utf-8'}));const a=document.createElement('a');a.href=u;a.download='campus-radius-traces.txt';a.click();setTimeout(()=>URL.revokeObjectURL(u),1000);};
