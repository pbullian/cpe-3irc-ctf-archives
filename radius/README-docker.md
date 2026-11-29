# Atelier AAA · Qui peut modifier le routeur du campus ?

Lea supervise le réseau. Elle doit pouvoir lire la bannière du routeur. Sam assure la maintenance. Il doit pouvoir la lire et la modifier. Votre mission est de mettre cette règle en service, puis de prouver ce qui s’est réellement passé lors de vos essais.

## 1. Repérez les trois machines

[Téléchargez le kit Docker](https://pbullian.github.io/cpe-3irc-ctf-archives/radius/atelier-docker.zip) et décompressez-le. Avec Docker Compose, construisez et lancez en arrière-plan les services décrits dans `compose.yaml`. Ouvrez un terminal interactif dans chacun des trois conteneurs en choisissant le shell `sh`. La construction initiale nécessite un accès à Internet. [Démarrer des services avec Compose](https://docs.docker.com/reference/cli/docker/compose/up/) · [Ouvrir un terminal dans un service](https://docs.docker.com/reference/cli/docker/compose/exec/)

| Conteneur | Votre travail |
| --- | --- |
| `pc` | Vous jouez le rôle de Lea ou de Sam. Tous les essais de connexion partent de ce poste. |
| `r1` | Vous administrez l’équipement qui reçoit la connexion SSH et applique les droits. |
| `aaa` | Vous administrez FreeRADIUS, observez les paquets et consultez le journal de comptabilité. |

Relevez le nom et l’adresse IPv4 de chaque machine sur son interface réseau. Les outils `hostname` et `ip` sont disponibles. Dessinez deux flèches entre les trois machines, une pour SSH et une pour RADIUS. **Du point de vue de FreeRADIUS, quelle machine est son client ?** Justifiez votre choix avant de configurer le serveur.

## 2. Configurez le serveur dans `aaa`

L’éditeur `nano` est installé. Les fichiers actifs de ce TP se trouvent dans **`/etc/atelier/`**. Le serveur attend que vous prépariez sa configuration.

- Dans **`/etc/atelier/clients.conf`**, déclarez un seul équipement autorisé à envoyer des requêtes. Utilisez son adresse IPv4 précise, inventez un secret partagé et exigez la vérification de `Message-Authenticator`. Le fichier commenté de la distribution, `/etc/raddb/clients.conf`, décrit les directives `ipaddr`, `secret` et `require_message_authenticator`. [Format des déclarations de clients](https://www.freeradius.org/radiusd/man/clients.conf.html)
- Dans **`/etc/atelier/users`**, créez les comptes `lea` et `sam`. Choisissez deux mots de passe de TP distincts, composés de lettres, chiffres, points, tirets ou traits de soulignement. FreeRADIUS utilise `Cleartext-Password` pour vérifier le mot de passe et renvoie le profil dans `Filter-Id`. R1 comprend les profils `lecture` et `admin`. À vous de les attribuer. Dans la documentation, repérez ce qui figure sur la ligne du compte et ce qui figure sur la ligne de réponse indentée. [Format du fichier utilisateurs](https://www.freeradius.org/radiusd/man/users.html)
- Consultez **`/etc/atelier/radiusd.conf`** pour retrouver les deux ports d’écoute. Avec `radiusd`, vérifiez la syntaxe en indiquant le répertoire actif du TP. Lancez ensuite le serveur au premier plan avec ce même répertoire et laissez ce terminal ouvert. Si vous modifiez ses fichiers, arrêtez le processus, vérifiez la syntaxe et relancez-le. [Options de FreeRADIUS](https://www.freeradius.org/radiusd/man/radiusd.html)

## 3. Configurez l’équipement dans `r1`

Dans **`/etc/r1/radius.conf`**, complétez les trois champs existants. `server` désigne le serveur AAA, par son nom de service ou son IPv4. `auth_port` et `acct_port` désignent les ports UDP des deux services relevés à l’étape précédente. Écrivez chaque valeur après le signe égal, sans espaces.

Dans **`/etc/r1/shared.secret`**, inscrivez sur une seule ligne le secret que R1 utilisera pour communiquer avec AAA. Expliquez à votre binôme qui connaît ce secret et qui connaît le mot de passe de Lea. Le service SSH de R1 est déjà actif et relit ces deux fichiers à chaque essai.

## 4. Testez depuis `pc` et observez depuis `aaa`

Ouvrez un deuxième terminal dans `aaa` et lancez l’outil **`observer-radius`**. Passez dans `pc` pour faire vos essais SSH. Le terminal de `aaa` affiche les paquets RADIUS en direct avec `tcpdump`. Revenez dans ce terminal et appuyez sur **Ctrl+C** pour terminer la capture.

**Pour examiner un paquet dans Wireshark (facultatif)**, ouvrez le dossier **`captures`**, à côté de `compose.yaml`, dans l’Explorateur Windows ou le Finder sur Mac. Ouvrez le fichier `.pcap` dans Wireshark, sélectionnez un paquet et dépliez **RADIUS** pour lire ses attributs. Chaque capture crée un nouveau fichier. Utilisez Docker Desktop en mode conteneurs Linux et décompressez le kit dans votre dossier utilisateur, sur un lecteur Windows ou dans votre dossier personnel macOS. [Wireshark pour Windows et macOS](https://www.wireshark.org/download.html) · [Ouvrir une capture](https://www.wireshark.org/docs/wsug_html_chunked/ChIOOpenSection.html)

Depuis `pc`, utilisez le client SSH pour vous connecter à `r1` sous l’identité choisie et demander une action distante. R1 reconnaît les deux mots **`lire`** et **`changer`**. Relevez l’empreinte de la clé publique **`/run/atelier_hostkey.pub`** dans `r1` pour vérifier l’identité du serveur lors de la première connexion. [Connexion SSH et action distante](https://man.openbsd.org/ssh) · [Empreinte d’une clé](https://man.openbsd.org/ssh-keygen)

Pour chaque essai, **prédisez d’abord** si la connexion va réussir, puis si l’action sera autorisée. Notez séparément ce que le PC affiche, ce que le serveur répond à R1 et ce qui est enregistré dans **`/var/log/radius/registre`** sur `aaa`. Ce journal apparaît à la première session comptabilisée.

1. Avec leurs bons mots de passe, faites essayer la lecture et la modification à chacun des deux agents. Relisez la bannière après une tentative de modification. Quel équipement a effectivement appliqué la règle ?
2. Refaites une tentative avec un mot de passe erroné. Ensuite, remettez le bon mot de passe et changez uniquement le secret partagé dans `r1`. Comparez les deux captures. Le PC permet-il à lui seul de distinguer les deux pannes ? Rétablissez le secret et vérifiez la réparation.
3. Choisissez une session dans votre capture. Associez une requête à sa réponse grâce à l’identifiant du paquet, puis retrouvez le début et la fin de la session avec `Acct-Session-Id`. Que permet de prouver le journal si quelqu’un affirme que cette personne a modifié la bannière ?

## À remettre

- Votre schéma annoté, avec le sens des échanges, les protocoles et les ports.
- Votre tableau de prédictions et de résultats, accompagné des extraits bruts correspondants. Choisissez vous-mêmes les colonnes qui permettent de comparer les essais. Masquez les secrets et mots de passe dans tout extrait de configuration ou de diagnostic.
- Une conclusion qui rattache **authentification**, **autorisation** et **comptabilité** à trois observations précises de votre essai. Citez un identifiant de paquet et un identifiant de session.

Sauvegardez vos preuves sur votre machine avant de supprimer l’atelier. Les fichiers de configuration et le registre sont dans des volumes Docker. À la fin, retirez les conteneurs et les volumes de ce projet. [Cycle de vie des services et des volumes](https://docs.docker.com/reference/cli/docker/compose/down/)
