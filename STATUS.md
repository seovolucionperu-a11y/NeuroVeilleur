# État vérifiable — 1.6.0

## Implémenté dans le dépôt
- [x] Structure Python et interface de bureau Tkinter
- [x] Base SQLite, DOI unique et migrations additives
- [x] Collecte OpenAlex et référentiel thématique FR/EN/ES
- [x] Triage lexical explicable (à ne pas confondre avec l'analyse IA)
- [x] Rapport quotidien Markdown
- [x] Recherche Unpaywall, téléchargement PDF ouvert et extraction PyMuPDF
- [x] Détection indicative des PDF nécessitant un OCR (OCR non exécuté)
- [x] Analyse structurée par adaptateur llama.cpp local
- [x] Validation des scores et vérification littérale des extraits de preuve
- [x] Enregistrement de la portée, du modèle et de la version du prompt dans SQLite
- [x] Gestionnaire de téléchargement du modèle GGUF avec reprise HTTP Range
- [x] Contrôle de signature GGUF, SHA-256 attendu et espace disque minimal
- [x] Préparation de paramètres d'inférence prudents pour 6 Go de VRAM
- [x] Déclenchement du téléchargement du modèle génératif au premier démarrage et barre de progression
- [x] Interface : analyse de la publication sélectionnée
- [x] Interface : affichage séparé des résultats, limites, interprétations, hypothèses et incertitudes
- [x] Lecture prioritaire du texte intégral extrait, sinon de l'abstract
- [x] Conservation du moteur génératif chargé entre les analyses pendant la session
- [x] Recherche sémantique multilingue BGE-M3 (FR/EN/ES)
- [x] Stockage persistant des vecteurs dans SQLite avec identifiant de modèle et dimension
- [x] Indexation incrémentale des publications nouvelles
- [x] Interface de recherche sémantique et affichage du score de similarité
- [x] Tests unitaires de l’analyse, du téléchargement, de la traçabilité, de la recherche sémantique et du planificateur
- [x] Workflow Windows configuré pour embarquer les dépendances runtime et embeddings

## Non terminé — ne pas présenter comme disponible
- [ ] Test d'exécution réel du moteur llama.cpp avec le GGUF téléchargé
- [ ] Détection matérielle réelle et réglage automatique validé de l'offload GPU/CPU sur RTX 2060 6 Go
- [ ] Accélération CUDA sur Windows confirmée (la compilation actuelle ne garantit pas CUDA)
- [ ] Test réel du téléchargement et de l'inférence BGE-M3 sur Windows 11
- [ ] Indexation sémantique des textes intégraux et découpage en segments (l'index actuel utilise titres et résumés)
- [x] Intégration du pipeline OCR des PDF numérisés via Tesseract local (binaire et packs de langue à installer séparément ; test réel Windows restant à faire)
- [x] Planificateur quotidien local, rattrapage au prochain lancement et historique SQLite
- [x] Réglage de l’heure et activation/désactivation dans l’interface
- [x] Notifications Windows via winotify (avec solution de repli dans l’interface)
- [x] Enregistrement facultatif du démarrage utilisateur Windows (clé HKCU\Run) depuis l’interface ; lancement au logon, sans droits administrateur
- [x] Contrôle qualité hebdomadaire humain, échantillon plafonné à cinq analyses, avec commentaires et historique daté
- [x] Rapport thématique fondé sur les analyses enregistrées, avec séparation des résultats auteurs / interprétations IA / hypothèses / limites
- [x] Export CSV/JSON de la bibliothèque avec analyses et provenance
- [ ] Exécution effective du workflow sur runner Windows, test Windows 11 et installateur final

Les tests locaux ne prouvent pas encore le bon fonctionnement sur Windows 11. Le dépôt reste un livrable de développement, pas un installateur prêt à l'emploi. Les deux modèles locaux sont distincts : le GGUF génératif (environ 4,68 Go) et BGE-M3 (taille variable, téléchargé au premier usage de la recherche sémantique). Prévoir plusieurs gigaoctets d'espace disque supplémentaires et une connexion Internet pour les téléchargements initiaux.


## Version 0.8.0 — planification quotidienne

- Planificateur local : collecte quotidienne à l'heure définie (08:00 par défaut).
- Paramètres de l'heure et activation/désactivation depuis l'interface.
- Rattrapage au prochain démarrage après une interruption ou fermeture, dès que l'heure quotidienne est passée.
- Historique SQLite des exécutions, succès et erreurs ; pas de répétition en boucle le même jour après un échec.
- Notification Windows via winotify si disponible, sinon message dans l'interface.
- Limite connue : l'application doit être ouverte pour que le planificateur surveille l'heure ; aucune tâche Windows au démarrage n'est encore installée.
- Tests automatisés du premier lancement, du rattrapage, de l'attente avant l'heure prévue et de l'enregistrement des échecs.


## Version 0.9.0 — rapports thématiques et export

- Export CSV (UTF-8 avec BOM pour compatibilité tableur) et JSON de la bibliothèque, incluant métadonnées, état des textes intégraux et dernière analyse disponible.
- Rapport thématique local filtrant les titres, résumés et thèmes issus des analyses enregistrées.
- Rubriques séparées pour résultats rapportés par les auteurs, interprétations IA, hypothèses exploratoires et limites/incertitudes.
- Indication explicite que le rapport est une synthèse documentaire et non une méta-analyse ; la pertinence et la qualité méthodologique restent distinctes.
- Boutons d'accès depuis l'interface principale.
- Limite : le filtrage thématique est lexical et repose sur les éléments présents dans la bibliothèque ; il ne prétend pas recenser exhaustivement toute la littérature sur un thème.


## Version 1.0.0 — OCR et contrôle qualité

- OCR local des PDF numérisés : rendu des pages par PyMuPDF puis reconnaissance par Tesseract via pytesseract. Langues par défaut `eng+fra+spa`.
- L'OCR ne démarre que sur les PDF identifiés comme numérisés. Le PDF source est conservé ; le texte OCR remplace le fichier texte associé uniquement si le résultat dépasse le seuil minimal.
- Si Tesseract ou un pack linguistique manque, l'erreur est enregistrée et présentée sans effacer le PDF. Tesseract n'est pas embarqué dans ce dépôt ni dans l'installateur préparé.
- Échantillon de contrôle humain hebdomadaire plafonné à cinq analyses récentes. Verdict binaire qualitatif et commentaire facultatif enregistrés dans `paper_reviews`.
- Les retours humains ne réécrivent pas les analyses et ne constituent pas une validation indépendante.
- Tests : couverture du plafonnement hebdomadaire, persistance des retours et signalement explicite de l'absence de Tesseract.


## Version 1.1.0 — démarrage avec Windows

- Option « Démarrer avec Windows » dans l'interface principale.
- Enregistrement/suppression de la commande dans `HKCU\Software\Microsoft\Windows\CurrentVersion\Run` : pas de privilèges administrateur requis.
- Prise en charge de l'exécutable PyInstaller et du lancement depuis les sources.
- Option désactivée par défaut ; l'utilisateur garde le contrôle.
- Tests automatisés de construction de commande et du comportement hors Windows.
- Limite : ce mécanisme démarre l'application dans la session utilisateur ; il ne crée pas un service Windows ni une tâche d'arrière-plan indépendante.


## Version 1.2.0 — gestion du vocabulaire de veille

- Vocabulaire de veille stocké dans SQLite et modifiable depuis une fenêtre dédiée.
- Ajout, modification, suppression et activation/désactivation des mots-clés.
- Organisation par thèmes/catégories et métadonnées de langue (fr, es, en ou multilingue).
- Plusieurs variantes linguistiques peuvent être conservées sous un même thème ; un terme peut aussi être associé à plusieurs thèmes.
- Les collectes utilisent désormais la liste active en base, et non plus une liste codée en dur.
- Les suppressions et désactivations ne suppriment aucune publication déjà enregistrée ; elles affectent les recherches futures.
- Migration additive : les mots-clés par défaut sont insérés uniquement si la table est vide.
- Tests : initialisation du vocabulaire, CRUD, activation/désactivation, doublons et utilisation effective par le collecteur.
- Limite : le champ de langue est une métadonnée déclarative ; la recherche OpenAlex est toujours lancée avec les termes exacts. L'expansion automatique par traduction/synonymes n'est pas encore intégrée.


## Version 1.3.0 — localisation trilingue, première tranche
- [x] Choix FR/ES/EN pour l'interface et mémorisation locale
- [x] Choix distinct de la langue de restitution des analyses et rapports
- [x] Instruction du LLM dans la langue de restitution ; citations exactes maintenues dans la langue source
- [x] Cadres et libellés des rapports quotidiens et thématiques en FR/ES/EN
- [x] Langues du programme d'installation Inno Setup (français, espagnol, anglais) et transmission de la langue initiale
- [ ] Traduction exhaustive de toutes les fenêtres secondaires, notifications et erreurs
- [ ] Relecture linguistique native des trois interfaces
- [ ] Exécution du workflow Windows et validation de l'installateur sur Windows 11

Tests locaux de cette version : 54 réussis. Ces tests vérifient le code et les fonctions de localisation, mais ne valident ni l'exécution de modèles locaux ni le comportement réel sous Windows.


## Version 1.4.0 — localisation étendue

- Extension du catalogue de traductions FR/ES/EN pour les fenêtres secondaires, messages de validation, recherche sémantique, OCR, contrôle qualité et exports.
- Les titres de colonnes des tableaux Treeview sont désormais retraduits lors d'un changement de langue, en conservant leur libellé source.
- Ajout de tests de non-régression pour les traductions secondaires et les messages contenant des valeurs dynamiques.
- Limite restante : certains messages construits dynamiquement et les contenus de rapports/analyses dépendent encore de leur propre couche de génération ; une revue complète de chaque écran reste nécessaire avant de qualifier la localisation d'exhaustive.


## Version 1.5.0 — audit complémentaire de localisation

- Extension du catalogue FR/ES/EN aux fenêtres de gestion des mots-clés, contrôle qualité, exports et rapports.
- Traduction des titres de fenêtres secondaires et des widgets statiques lors de leur création.
- Tests supplémentaires sur les libellés et dialogues.
- Limites restantes : certains messages dynamiques d'erreur/statut et le contenu des fenêtres textuelles d'analyse/recherche restent à traduire ou à vérifier ; aucune relecture native complète n'a été effectuée.


## Version 1.6.0 — robustesse de la configuration locale

- Validation et normalisation des paramètres chargés : langues autorisées, heure quotidienne, seuil de pertinence, période historique, limite de résultats et booléens.
- Migration des anciennes configurations : si la langue des rapports n'était pas définie, elle hérite désormais de la langue de l'interface, ce qui évite une bascule implicite vers le français.
- Écriture atomique de `config.json` dans le même répertoire, avec synchronisation du fichier temporaire avant remplacement.
- Si le JSON est endommagé, conservation du premier fichier invalide sous `config.json.invalid` puis recréation d'une configuration saine par défaut.
- Tests ajoutés pour les valeurs hors limites, les types invalides, les fichiers corrompus, la migration et l'écriture sans fichier temporaire résiduel.
- Cette version améliore la résilience des paramètres ; elle ne valide toujours pas la compilation Windows ni les modèles réels.


## v1.7.0 — priorité livraison Windows
- PyInstaller préparé en mode onedir.
- Workflow Windows installe les dépendances natives, exécute les tests et produit un artefact Inno Setup.
- Tesseract + packs eng/fra/spa copiés dans le répertoire de l'application ; résolution de chemin embarqué ajoutée.
- Installateur configuré en installation utilisateur sans élévation.
- Limite bloquante restante : workflow Windows non exécuté ici ; la production du Setup et son test sur Windows 11 restent obligatoires.
- Build llama.cpp configuré CPU pour fiabiliser la première livraison ; CUDA RTX 2060 non inclus/non validé.
