# Journal du projet

Chaque étape suit le même déroulé : **objectif → principe → hypothèses écrites avant d'exécuter → vérification → correction**. Une hypothèse ratée de peu reste réfutée : les critères sont fixés à l'avance. Les notebooks contiennent le détail et le code ; ce journal résume ce qui a été appris.

Bilan : **51 hypothèses, 37 confirmées, 14 réfutées.**

---

## Étape 1 — Exploration des données et des variables candidates

**Objectif :** savoir ce que contiennent les variables avant de modéliser.

| Hypothèse | Verdict | Ce qu'on en a appris |
|---|---|---|
| Une ligne par session, `session_id` unique | ✅ | La fusion des votes de l'équipe peut se faire sur cet identifiant |
| Les véhicules de test ressemblent à ceux d'entraînement (médianes à ±10 %) | ✅ | Écart maximal 2,4 % : pas de décalage global |
| Les écarts de tension sont en volts | ✅ | L'injection de +0,060 V est à la bonne échelle |
| La vitesse d'échauffement contient moins de 1 % de valeurs invalides | ✅ | 39 valeurs manquantes → imputation par la **médiane**, robuste aux extrêmes |
| L'écart de tension a une queue à droite (asymétrie > 1) | ❌ | **L'indicateur était mal choisi, pas l'idée** : la queue gauche domine l'asymétrie. Mesurée seule, la queue droite existe |
| Écart moyen et écart maximal sont redondants (Spearman > 0,8) | ✅ | ρ = 0,91 : le signal cellule compterait double |
| Le véhicule 9 a l'écart médian le plus élevé | ❌ | Il n'est que 11ᵉ : son problème n'est pas permanent, ce sont des **pics** |
| Ses pics sont concentrés sur un semestre | ❌ | Mieux que l'hypothèse : une **dégradation progressive** (0 → 12 → 68 → 93 sessions au-delà de 60 mV par semestre), visible surtout batterie presque vide |
| Les montées en température extrêmes sont des artefacts | ✅ | Sessions de moins d'une minute → **sessions < 5 min exclues** de l'entraînement |

## Étape 2 — Choix des variables et du taux d'alerte

**Principe :** l'Isolation Forest tire au hasard la variable de chaque coupure ; une variable inutile dilue les coupures utiles. On sépare deux questions : *quelles variables* (AUROC, indépendante du seuil) et *quel seuil* (rappel à 1, 2 et 3 %). Trois graines aléatoires par configuration.

| Hypothèse | Verdict | Ce qu'on en a appris |
|---|---|---|
| Les 10 variables diluent le signal | ✅ | Rappel **7 %** contre **88 %** avec 3 variables |
| L'écart moyen n'apporte rien | ✅ | AUROC équivalente, rappel meilleur sans lui |
| Le SOC comme contexte aide la cellule | ❌ | −58 points : l'Isolation Forest ne raisonne pas « sachant que ». Le contexte est le rôle du modèle de régression de l'équipe |
| 2 % est un bon compromis | ✅ | +30 points de 1 à 2 %, +1,7 de 2 à 3 % |
| **Correction du banc d'essai** : avec une panne réaliste, le choix tient | ✅ | La fausse panne cellule est calibrée sur le véhicule 9 (l'écart moyen monte d'un tiers de l'écart maximal). Elle révèle que l'ancienne injection pénalisait une configuration (55 % → 99 %) |

**Décision :** 3 variables (température maximale, vitesse d'échauffement, écart maximal), 2 % d'alertes.

## Étape 3 — Sensibilité du modèle

**Principe :** une courbe « dose-réponse » (le rappel selon la taille de l'anomalie) et une comparaison systématique aux seuils sur les mêmes sessions.

| Hypothèse | Verdict | Ce qu'on en a appris |
|---|---|---|
| Surchauffe détectable entre +4 et +8 °C | ✅ | Dès **+6 °C** (64 %, puis 75 % après l'étape 4) |
| Cellule détectable dès +20 mV | ❌ | Dès +30 mV seulement |
| Le modèle apporte au moins 20 points aux seuils | ❌ | **+44 points en surchauffe, aucun en cellule seule** |
| Fausses alarmes au plus 3 % | ✅ | 1,5 % |
| Le véhicule 18 n'est pas sur-signalé | ❌ | 2,6 fois plus que les autres → examiné à l'étape 4 |
| **Vérification de l'explication** : coupure effective au-delà de 60 mV | ✅ | Le modèle ne réagit qu'à **73 mV** sur une variable seule : un seuil bien placé y est imbattable. Un détecteur multivarié n'est utile que si l'anomalie touche plusieurs variables |

## Étape 4 — Contrôle métier et modèle final

| Hypothèse | Verdict | Ce qu'on en a appris |
|---|---|---|
| Le modèle suit la dégradation du véhicule 9 | ✅ | Taux d'alertes ×21,7 entre 2019-2020 et 2021 ; 1ᵉʳ sur 20 |
| Le véhicule 18 se dégrade aussi | ❌ | Écart **haut mais stable** (+4 mV contre +9 mV pour toute la flotte) : « différent de naissance », donc fausses alarmes |
| L'explication des alertes est cohérente | ✅ | 91 % des alertes du véhicule 9 en 2021 expliquées par la cellule |
| Plus de 10 % des alertes viennent de valeurs basses | ✅ | **38 %** : batteries très bien équilibrées, charges par grand froid, donc sans danger |
| **Correction : un Isolation Forest unilatéral** est acceptable (critère fixé à l'avance) | ✅ | Aucune alerte « basse », rappels en hausse (jusqu'à +12 points), fausses alarmes inchangées |

## Étape 5 — Du notebook au code de production

| Hypothèse | Verdict | Ce qu'on en a appris |
|---|---|---|
| Le code de `src/` reproduit le notebook | ✅ | 100 % des votes identiques |
| Le fichier de votes respecte le contrat de l'équipe | ✅ | Une ligne par session, vote 0/1, raison de chaque alerte |
| L'anomalie combinée apporte au moins 20 points | ❌ | **+19,7 points** : réfutée de justesse (contre +8 avant l'écrêtage) |
| Le modèle rechargé depuis le registre MLflow est identique | ✅ | Scores identiques |

## Étape 6 — Le registre des modèles de l'équipe (notebook 05)

| Hypothèse | Verdict | Ce qu'on en a appris |
|---|---|---|
| Les scripts d'un coéquipier reproduisent ses résultats | ✅ | À 0,002 près : on inscrit bien les modèles qu'il a validés |
| Ses 3 modèles s'inscrivent avec leur seuil de vote | ✅ | Le seuil est en tag de la version : un modèle seul ne suffit pas pour voter |
| Ils se rechargent à l'identique | ✅ | Prédictions identiques sur 30 855 sessions |
| Le modèle 3 tient après la correction des sessions | ✅ | Écart maximal de 1,7 point, véhicule 9 toujours 1ᵉʳ |
