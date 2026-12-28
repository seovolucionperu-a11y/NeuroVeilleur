# NeuroVeilleur — dépôt de développement v1.7.0

Application Windows de veille scientifique locale. Cette version prépare le paquetage Windows autonome. Le build Windows doit encore être exécuté et validé par GitHub Actions avant toute diffusion comme installateur final.

## Ce qui est implémenté
- Interface de bureau Tkinter (aucun navigateur requis).
- Base SQLite avec DOI unique et historique bibliographique.
- Recherche OpenAlex et reconstruction des résumés depuis l'index inversé.
- Référentiel multilingue initial des thèmes.
- Triage lexical explicable ; absence de résumé = score non attribué.
- Rapport quotidien Markdown.
- Tests automatisés de base et workflow GitHub Actions pour tests + exécutable Windows.

## Ce qui reste à intégrer avant la version complète
- Analyse locale LLM llama.cpp et embeddings BGE-M3 (les dépendances optionnelles sont déclarées, mais les modèles et pipelines ne sont pas encore branchés).
- Téléchargement Unpaywall/PDF, extraction et OCR de secours.
- Recherche sémantique, contrôle qualité hebdomadaire et rapports thématiques avancés.
- Planificateur quotidien avec rattrapage après arrêt et notifications Windows.
- Interface de configuration complète et installateur Inno Setup.

## Développement local (pour les développeurs)
```bash
python -m pip install -e ".[test]"
pytest -q
python -m neuroveilleur.app
```

## Compilation et installateur Windows (préparation 1.7.0)
Le workflow `.github/workflows/windows-build.yml` est désormais configuré pour :
- installer les outils de compilation natifs et construire `llama-cpp-python` en mode CPU compatible ;
- installer Tesseract avec les données linguistiques anglaise, française et espagnole ;
- exécuter les tests automatisés ;
- construire l'application en mode PyInstaller `onedir` (plus fiable pour les bibliothèques natives volumineuses) ;
- intégrer Tesseract et ses packs linguistiques au dossier de l'application ;
- produire un installateur Inno Setup par utilisateur, sans demander de droits administrateur.

Le workflow est déclenchable manuellement ou par tag `v*`. **Il n'a pas encore été exécuté dans cette session** : aucun fichier Setup ne doit être considéré comme disponible tant que l'artefact du workflow Windows n'a pas été produit et contrôlé.

## Limites connues
Le score actuel est un filtre lexical de présélection, pas une mesure de qualité scientifique ni une analyse par IA. Il ne faut pas interpréter un score faible comme une preuve d'absence de pertinence. Les recherches OpenAlex sont actuellement effectuées terme par terme ; une optimisation de quotas et une reprise incrémentale sont nécessaires avant une veille quotidienne à grande échelle.

## Ajouts v0.3.0 — chaîne des textes intégraux
- Recherche de versions PDF en accès ouvert via Unpaywall (aucun contournement de paywall).
- Téléchargement HTTPS avec limite de taille et vérification de signature PDF.
- Extraction locale PyMuPDF, détection indicative des documents probablement numérisés (OCR requis).
- Enregistrement de l'état de récupération, du nombre de pages/caractères et du chemin du texte extrait.
- Bouton d'interface pour traiter les publications dont la priorité est au moins égale au seuil configuré.

L'OCR n'est pas encore embarqué : les PDF numérisés sont signalés et conservés pour une étape OCR ultérieure. Le texte extrait est enregistré en `.txt` à côté du PDF. Les restrictions d'accès des éditeurs sont respectées : seuls les PDF proposés en accès ouvert par Unpaywall sont recherchés.


## Ajouts v0.5.0 — socle d'analyse scientifique locale
- Adaptateur `llama-cpp-python` optionnel pour charger un modèle GGUF local, sans dépendre d'un serveur externe.
- Analyse structurée séparant pertinence thématique, résultats des auteurs, limites, interprétations IA, hypothèses et qualité méthodologique.
- Traçabilité de la portée analysée (`abstract` ou `full_text`), de l'identifiant du modèle et de la version du prompt.
- Vérification locale des extraits cités : chaque extrait proposé par le modèle doit être retrouvé mot pour mot dans le texte fourni.
- Persistance des analyses successives dans SQLite, sans écraser les métadonnées bibliographiques.

**Limite de cette étape :** le moteur d'analyse est implémenté et testé comme module, mais il n'est pas encore raccordé à un bouton de l'interface. Le téléchargement automatique du modèle, son contrôle d'intégrité, le réglage GPU/CPU sur RTX 2060, BGE-M3 et l'intégration complète dans le parcours utilisateur restent à faire. Aucun modèle IA n'est livré dans cette archive.


## Ajouts v0.5.0 — gestion du modèle local
- Téléchargement du modèle Qwen2.5 7B Instruct Q4_K_M (4,68 Go) depuis une révision figée du dépôt Hugging Face.
- Reprise du téléchargement interrompu lorsque le serveur prend en charge les requêtes HTTP Range.
- Vérification de l'en-tête GGUF et de la somme SHA-256 officielle avant validation du fichier.
- Vérification de l'espace disque disponible (8 Go minimum par défaut).
- Au premier lancement, l'application démarre le téléchargement en arrière-plan et affiche une progression.
- Profil d'inférence prudent initial pour une carte de 6 Go : 8 couches GPU et contexte de 4096 tokens. Ce réglage est une estimation logicielle, pas encore une mesure validée sur le PC cible.

Le modèle n'est pas inclus dans le ZIP. Il est téléchargé séparément au premier démarrage. Le modèle pèse 4,68 Go selon sa fiche Hugging Face ; sa somme SHA-256 est contrôlée à la fin du téléchargement.


## Analyse IA locale — version 0.7.0

Après installation du modèle GGUF, sélectionnez une publication puis cliquez sur **Analyser la sélection**. Le moteur lit en priorité le texte intégral extrait du PDF lorsqu'il existe ; sinon, il analyse uniquement l'abstract et indique cette portée dans le résultat. Le bouton **Voir l’analyse** affiche les résultats, les limites, les interprétations et les hypothèses dans des rubriques distinctes.

Le moteur `llama-cpp-python` est une dépendance de l'édition empaquetée. La configuration GPU dépend du binaire effectivement construit et des bibliothèques CUDA présentes ; en leur absence, le calcul peut être effectué sur CPU, avec une vitesse moindre. L'accélération CUDA sur RTX 2060 ne doit pas être considérée comme validée tant qu'un test sur Windows 11 n'a pas été réalisé.


## Recherche sémantique multilingue (0.7.0)

L'interface propose maintenant une recherche par sens en français, anglais et espagnol, fondée sur les embeddings locaux BGE-M3 (`BAAI/bge-m3`). Le bouton « Indexer la bibliothèque » vectorise les titres et résumés présents dans la base ; la recherche indexe également les nouvelles publications avant d'interroger l'index. Les vecteurs sont conservés dans SQLite, sans service distant ni base vectorielle externe.

Le modèle BGE-M3 est téléchargé automatiquement depuis Hugging Face lors de la première utilisation de la recherche sémantique. Ce téléchargement est distinct du modèle génératif GGUF et peut représenter plusieurs gigaoctets selon les fichiers et la version publiés. Une connexion Internet est donc nécessaire à cette première utilisation. Les recherches suivantes utilisent le cache local. Les résultats sont classés par similarité sémantique : ce score n'est ni un score de pertinence scientifique ni une évaluation de la qualité méthodologique.


## Collecte quotidienne automatique (v0.8.0)

La collecte automatique est activée par défaut à 08:00, heure locale de Windows. Son activation et son heure sont modifiables dans la fenêtre principale. Le planificateur fonctionne tant que NeuroVeilleur est ouvert. Au premier démarrage, il lance une collecte pour établir la base de suivi. Ensuite, si l'application était fermée à l'heure prévue, elle rattrape la collecte du jour au prochain démarrage après l'heure configurée. Une tentative est enregistrée dans SQLite afin d'éviter les lancements répétés en boucle le même jour. Les résultats et les erreurs sont conservés dans l'historique des exécutions. Les notifications Windows utilisent winotify lorsqu'il est disponible ; sinon, l'application affiche une notification dans sa fenêtre.

Limite : cette version ne lance pas l'application en arrière-plan lorsque Windows démarre. Pour une collecte même lorsque NeuroVeilleur n'a pas été ouvert manuellement, il faudra ajouter une tâche planifiée Windows à l'installation.


## Rapports thématiques et export (v0.9.0)

Le bouton **Rapport thématique** génère un document Markdown à partir des publications déjà présentes dans la bibliothèque. Il sépare les résultats rapportés par les auteurs des interprétations du modèle, des hypothèses et des limites/incertitudes. Ce document n'est pas une méta-analyse et sa recherche de publications correspondantes repose sur les titres, résumés et thèmes déjà enregistrés.

Le bouton **Exporter CSV/JSON** exporte les métadonnées bibliographiques, l'état du texte intégral et la dernière analyse disponible, avec les informations de provenance (modèle, version du prompt et portée analysée).


## Version 1.0.0 — OCR local et contrôle qualité

- OCR local des PDF numérisés avec Tesseract, via PyMuPDF, pytesseract et Pillow.
- Langues demandées par défaut : anglais, français et espagnol (`eng+fra+spa`). Les packs de langue Tesseract correspondants doivent être présents sur l'ordinateur.
- Depuis la préparation 1.7.0, le workflow Windows copie Tesseract et les packs `eng`, `fra`, `spa` à côté de l’application ; l’OCR recherche d’abord cette copie embarquée, puis Tesseract dans le PATH. Cette intégration doit encore être confirmée par une exécution réelle du workflow et un test sur Windows 11.
- Contrôle humain hebdomadaire d'un échantillon maximal de cinq analyses récentes : « utile / acceptable » ou « à revoir / erreur détectée », avec commentaire facultatif.
- Historique daté des retours de contrôle dans SQLite. Les retours ne modifient pas automatiquement les analyses originales.
- Le contrôle hebdomadaire constitue une vérification humaine assistée ; ce n'est ni une validation scientifique indépendante ni une mesure automatisée de fiabilité.


## Version 1.1.0 — démarrage avec Windows

Une option facultative « Démarrer avec Windows » est disponible dans la fenêtre principale. Sous Windows, elle ajoute ou retire l'entrée NeuroVeilleur dans la clé de démarrage de l'utilisateur courant. Elle est désactivée par défaut et ne nécessite pas de droits administrateur. L'application démarre dans la session utilisateur ; ce n'est pas un service Windows.

Le code et les tests ont été vérifiés dans l'environnement de développement. La compilation Windows, l'exécution réelle des modèles locaux et l'installateur restent à valider sur un runner Windows puis sur Windows 11.


## Gestion du vocabulaire de veille (1.2.0)

Depuis le bouton **Mots-clés de veille**, l'utilisateur peut ajouter, modifier, supprimer ou désactiver des termes et les classer par thème. Chaque terme porte une indication de langue (`fr`, `es`, `en` ou `mul`). Le collecteur lit la liste active directement dans la base SQLite à chaque collecte. Les publications déjà présentes dans la bibliothèque ne sont jamais supprimées lors du retrait d'un mot-clé.

Les variantes FR/ES/EN sont des entrées de recherche distinctes : la version actuelle ne traduit pas automatiquement les termes et n'étend pas encore les requêtes avec des synonymes calculés.


## Version 1.5.0 — première tranche de localisation FR/ES/EN

- Sélecteur de langue de l'interface (français, espagnol, anglais) et mémorisation dans la configuration locale.
- Fenêtre de paramètres permettant de choisir séparément la langue de l'interface et la langue de restitution des analyses/rapports.
- Les consignes envoyées au modèle local demandent désormais les champs analytiques dans la langue de restitution choisie ; les citations de preuve restent verbatim dans la langue source.
- Rapports thématiques et rapports quotidiens : cadres, titres et libellés disponibles en français, espagnol et anglais.
- L'installateur Inno Setup propose les trois langues et transmet le choix initial à la configuration de l'application.
- Les données bibliographiques (titres, noms, DOI) et les citations ne sont pas traduits afin de préserver leur intégrité.

**Limite de cette étape :** il s'agit d'une première tranche de localisation. Plusieurs fenêtres secondaires, notifications, messages d'erreur et certains libellés dynamiques restent encore en français. Les traductions doivent être complétées et relues avant de qualifier l'application de totalement trilingue. La compilation et l'installateur Windows n'ont pas été exécutés dans cet environnement.


## Version 1.5.0 — audit complémentaire de localisation

- Extension du catalogue FR/ES/EN aux libellés de gestion des mots-clés, contrôles qualité, fenêtres secondaires, exports et rapports thématiques.
- Traduction des titres des fenêtres d'analyse, de recherche sémantique et de contrôle qualité.
- Application de la traduction aux widgets statiques des fenêtres secondaires lors de leur création.
- Ajout de tests de non-régression sur les libellés de gestion et les dialogues d'export/rapport.
- Limite : le contenu scientifique des analyses affichées (résultats, limites, interprétations et citations) est conservé tel qu'enregistré. Les messages dynamiques d'erreur et plusieurs libellés de statut restent à auditer ; une validation humaine des trois interfaces est encore requise.


## Configuration locale plus robuste (1.6.0)

Les paramètres sont vérifiés au chargement. Une valeur invalide est ramenée à un défaut sûr. Les anciennes configurations sans langue de restitution héritent maintenant de la langue de l'interface. L'écriture du fichier est atomique. Si le fichier JSON est illisible, il est préservé sous `config.json.invalid` (si ce nom n'existe pas déjà), puis une configuration saine est recréée.


## Version 1.7.0 — préparation de la livraison Windows

- Passage du paquetage PyInstaller de `onefile` à `onedir`, plus adapté aux bibliothèques natives volumineuses et à leur diagnostic.
- Construction de `llama-cpp-python` en mode CPU sur le runner Windows pour éviter de dépendre d'une compilation CUDA non validée. L'accélération GPU RTX 2060 reste un chantier distinct.
- Ajout de Tesseract et des données linguistiques `eng`, `fra`, `spa` au paquet Windows prévu.
- L’OCR recherche en priorité Tesseract dans le dossier embarqué de l’application, puis dans le PATH.
- Installateur Inno Setup configuré pour une installation par utilisateur, sans privilèges administrateur.

**Validation :** tests locaux et compilation Python uniquement. Le workflow Windows, le binaire PyInstaller, l’installateur Inno Setup et le fonctionnement sur Windows 11 n’ont pas encore été exécutés/validés dans cet environnement.
