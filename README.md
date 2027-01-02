# Lumio SP548E pour Home Assistant

Pilote un contrôleur de ruban LED **SP548E** déjà connecté au Wi-Fi. Après installation, Home Assistant dialogue directement avec le contrôleur sur le réseau local. Le Mac, Node-RED et BanlanX peuvent rester fermés.

Intégration communautaire indépendante. Le profil testé est le SP548E SPI RGB, code 0x63, type 06, firmware V3.0.19. Les autres profils sont refusés. Cette intégration ne provisionne pas le Wi-Fi et ne remplace pas le firmware.

## Installation depuis le Marketplace

[![Ouvrir Lumio SP548E dans le Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=lbrecl&repository=home-assistant-sp548e&category=integration)

Ouvrir la fiche avec le bouton ci-dessus, puis continuer à l’étape 3. Si la redirection ne fonctionne pas, utiliser le dépôt GitHub comme suit.

1. Dans Home Assistant 2026.11 ou ultérieur, ouvrir **Paramètres → Marketplace → Ajouter depuis un lien**. Utiliser un compte administrateur et autoriser la connexion GitHub si elle est demandée.
2. Coller cette adresse et sélectionner **Intégration** si le choix est proposé.

   `https://github.com/lbrecl/home-assistant-sp548e`

3. Ouvrir la fiche **Lumio SP548E**, installer puis redémarrer Home Assistant si demandé.
4. Dans **Paramètres → Appareils et services → Ajouter une intégration**, rechercher **Lumio SP548E**.
5. Sélectionner le ruban détecté et confirmer son IP et sa MAC. Pour saisir une adresse, choisir **IP / MAC**. Si la liste est vide, le formulaire manuel apparaît directement. Seule l’IPv4 est nécessaire.

La recherche SpNet démarre à l’ouverture de l’assistant. Elle utilise les interfaces IPv4 privées activées dans Home Assistant et dure environ une à trois secondes. Les VLAN, l’isolation Wi-Fi ou un réseau Docker peuvent bloquer la diffusion. Le modèle et le firmware sont vérifiés avant l’ajout. Les entrées existantes restent inchangées.

Une lumière RGB et des capteurs de diagnostic apparaissent. Laisser les effets expérimentaux désactivés pour commencer. Pour mettre à jour le composant, utiliser le Marketplace. Ne pas installer deux copies du même domaine. Sauvegarder Home Assistant avant une migration.

## Carte intégrée · v1.5.1

Lumio reprend le thème clair ou sombre du tableau de bord. Le bandeau présente le nom, l’état et la luminosité du ruban. Les tuiles restent natives.

Après mise à jour, redémarrer Home Assistant puis actualiser le navigateur ou rouvrir Companion. Dans un tableau de bord modifiable, choisir **Modifier → Ajouter une carte → Par carte** et rechercher **Lumio SP548E**. Sélectionner le ruban si plusieurs sont présents et enregistrer. L’intégration charge la carte localement. Aucune ressource externe ni saisie YAML.

La carte suit l’identifiant de l’appareil pour retrouver la lumière, même si son nom change. Toucher la tuile pour accéder aux effets si l’option expérimentale est active. Les commandes facultatives suivent le mode et l’effet. Elles restent visibles comme indisponibles dans la fiche système de l’appareil. Les cinq ambiances rappellent une couleur fixe et une luminosité. Extinction éteint le ruban.

Une ancienne pile verticale reste indépendante. Ajouter d’abord la carte intégrée, la vérifier et retirer ensuite l’ancienne pile si souhaité. Les tableaux de bord existants restent intacts.

## Ce qui fonctionne

- Marche, arrêt, couleur fixe et luminosité. La limite est de 84 sur 255 en niveau absolu. La jauge de Home Assistant affiche donc au maximum environ 33 % pour les commandes limitées.
- Interrogation locale toutes les dix secondes. L’identification SpNet utilise UDP 6454 et les commandes SPTECH utilisent TCP 8587. Réserver une IP stable dans le routeur est conseillé.
- Diagnostics de transition, mode, effet, source et durée TCP. Si Bluetooth est présent, lecture du cache d’annonces pour le signal. Aucune commande Bluetooth.
- Les effets, la musique et les réglages associés sont expérimentaux. Certains peuvent clignoter. La musique contrôle sa propre luminosité. Le plafond logiciel ne garantit pas la puissance électrique du ruban.

## Dépannage

Si le contrôleur ne répond pas, vérifier la même adresse dans le routeur et dans Home Assistant, la disponibilité des ports et l’absence d’isolement entre les appareils. Ne pas ouvrir les ports sur Internet. En cas d’écart après une commande, relire l’état avant de réessayer.

## Références

Le protocole repose sur les observations du matériel et sur [UniLED, branche dev_v3](https://github.com/monty68/uniled/tree/897679f3f9e2f67180367bf5c9ef6fb17107f899/custom_components/uniled/lib). Les éléments issus de ce projet sont couverts par [la licence MIT de Phil M](custom_components/avcx_sp548e/LICENSE-UniLED.txt).
