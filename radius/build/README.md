# Atelier RADIUS sous v86

Le poste, le NAS et le serveur ont trois adresses locales dans un invité Alpine Linux x86. SSH se connecte au service OpenSSH de R1 ; PAM appelle radclient avec l’adresse source du NAS. Le serveur FreeRADIUS lit le client déclaré et les comptes saisis. Il renvoie le profil Filter-Id ; la commande imposée par SSH l’applique à la bannière du routeur. L’ouverture et la fermeture de session PAM envoient les requêtes de comptabilité. Aucun relais réseau externe n’est configuré.

Les programmes et les fichiers de configuration de l’atelier figurent dans `overlay/`. Les fichiers de configuration client et utilisateurs sont créés dans la mémoire de l’invité à partir des valeurs du formulaire. Les identifiants de démonstration ne sont pas enregistrés sur un serveur. Les valeurs que vous entrez dans un onglet sont perdues à son rechargement.

## Construction de l’image

1. Construire le Dockerfile pour `linux/386` sur la base alpine:3.22. Le manifeste `alpine-packages.json` recense les versions et commits aports de la distribution de référence.
2. Exporter le système de fichiers du conteneur avec `docker export`, l’extraire dans un dossier vide, y superposer `overlay/`, puis générer une archive initramfs : depuis le dossier racine extrait, `find . -print0 | cpio --null -o -H newc --owner=0:0 | gzip -2 > ../lab.gz`.
3. Charger cette initramfs et le noyau Linux x86 Alpine 6.12.115-r0 dans v86 0.5.494 (3d290f2), avec 128 Mio, SeaBIOS et VGA BIOS fournis par v86. Utiliser `console=tty0 console=ttyS0,115200 rdinit=/init tsc=reliable mitigations=off random.trust_cpu=on`.
4. Au message série `@@SEED`, arrêter l’émulateur avec `await emulator.stop()`, capturer `await emulator.save_state()`, puis compresser par Zstandard. Placer le résultat dans `assets/atelier.zst`. Le point de reprise contient les comptes système préparés. Le navigateur génère une nouvelle clé hôte SSH P-256 et l’envoie à son invité via la console série locale avant le démarrage de SSH.
5. Servir l’ensemble du répertoire avec un serveur HTTP statique. La page fournit la clé hôte et un aléa propre à chaque nouvelle session via Web Crypto au démarrage.
