# Qui peut modifier le routeur ?

Lea doit pouvoir lire la bannière du routeur du campus. Sam doit aussi pouvoir la modifier. À vous de configurer leurs droits, de tester les deux comptes et de retrouver la preuve de chaque décision dans les échanges RADIUS.

## Démarrer

1. Démarrez Docker Desktop (conteneurs Linux) ou Docker Engine avec Docker Compose. La première construction télécharge Alpine Linux et les logiciels du TP.
2. [Téléchargez le kit Docker](https://pbullian.github.io/cpe-3irc-ctf-archives/radius/atelier-docker.zip), décompressez-le et ouvrez un terminal dans le dossier contenant `compose.yaml`. Si vous avez cloné le dépôt, ce fichier se trouve dans `radius/`.
3. Exécutez la commande suivante.

   ```sh
   docker compose up --build -d
   ```

4. Ouvrez [l’atelier local](http://localhost:8787). Chaque binôme utilise son propre conteneur. L’énoncé, les réglages et le lecteur de paquets sont dans la page.

## Observer

L’atelier lance OpenSSH et FreeRADIUS dans un seul conteneur. Le poste, R1 et le serveur ont chacun une adresse de boucle locale. Le rôle de R1 est assuré par un service SSH qui applique le profil reçu. Le lecteur capture les datagrammes RADIUS entre R1 et AAA pendant chaque essai. Cliquez sur un paquet pour déplier ses attributs. Le bouton d’export conserve vos essais et les extraits du journal que vous avez consultés.

Avant de fermer l’onglet, exportez vos essais. Pour arrêter le TP et supprimer sa configuration, exécutez `docker compose down` dans le même dossier.
