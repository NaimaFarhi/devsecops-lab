# DevSecOps Lab — Audit avancé d'une infrastructure CI/CD

Laboratoire de pentest DevSecOps : déploiement d'une infrastructure CI/CD volontairement vulnérable, audit de sécurité automatisé, scénarios d'attaque contrôlés, durcissement, et automatisation de la réponse aux incidents.

**Statut :** Module 1 terminé · Module 2 en cours

---

## Problématique

Comment identifier et exploiter les vulnérabilités d'une infrastructure DevOps afin d'évaluer les risques liés aux pipelines CI/CD, à la gestion des secrets et à la chaîne d'approvisionnement logicielle — et comment automatiser la détection, la gestion des incidents et le suivi des actions correctives ?

---

## Architecture

```
Fedora Host (Docker)
│
├── GitLab CE 19.5.3 ──────── Code source + pipelines CI/CD
├── GitLab Runner v19.5.3 ──── Exécution des jobs
├── Container Registry ──────── Stockage des images Docker
├── n8n ──────────────────────  Orchestration (Module 2)
└── MailHog ──────────────────  Serveur SMTP local de test
```

Pipeline de sécurité (Module 1) :
```
Push code → Gitleaks → Semgrep → Trivy → Gate → Build (Kaniko) → Push
```

Automatisation (Module 2) :
```
Pipeline → Python (normalisation) → n8n
                                     ├── WF-01 Security Monitoring & Reporting → MailHog
                                     └── WF-02 AI-Powered Incident Management → Ollama → GitLab Issues
```

---

## Stack technique

| Catégorie | Outil |
|---|---|
| CI/CD | GitLab CE 19.5.3, GitLab Runner v19.5.3 |
| Conteneurisation | Docker CE, Docker Compose |
| Build d'image | Kaniko (sans socket Docker) |
| Détection de secrets | Gitleaks |
| Analyse statique (SAST) | Semgrep |
| Analyse de dépendances/images | Trivy |
| Automatisation | n8n |
| IA locale | Ollama |
| Notifications (test) | MailHog |
| Application cible | Flask (Python) |

---

## Structure du dépôt

```
devsecops-lab/
├── lab/                    # docker-compose.yml, config du runner
├── app/                    # Snapshot de l'application (v1 vulnérable, v2 durcie)
├── pipelines/
│   ├── v1-insecure/        # Pipeline CI/CD d'origine (faible)
│   └── v2-hardened/        # Pipeline CI/CD durci (scanners + gate)
├── attacks/
│   ├── scenario-1/         # Vol de secret via le pipeline
│   ├── scenario-2/         # Évasion via le socket Docker
│   ├── scenario-3/         # Abus du CI_JOB_TOKEN
│   └── scenario-4/         # RCE PyYAML (CVE-2020-14343)
├── reports/
│   ├── before/              # Résultats des scans avant durcissement
│   └── after/                # Résultats des scans après durcissement
└── docs/
    ├── metrics.md           # Liste des failles plantées + métriques avant/après
    ├── report-reference.md  # Référence complète pour le rapport LaTeX
    └── screenshots/          # Captures d'écran (preuves)
```

---

## Application vulnérable (v1)

12 vulnérabilités plantées intentionnellement :

| Catégorie | Détail |
|---|---|
| Code (4) | Injection SQL, injection de commande, désérialisation YAML non sécurisée, mode debug |
| Secrets en clair (3) | Clé AWS, secret AWS, mot de passe BDD |
| Historique Git (1) | Jeton supprimé mais présent dans l'historique |
| Dockerfile (2) | Secret dans une couche d'image, exécution en root |
| Pipeline CI/CD (2) | Variable non protégée, dump des variables dans les logs |

---

## Résultats des scans (avant / après durcissement)

| Métrique | Avant (v1) | Après (v2) |
|---|---|---|
| Secrets détectés (Gitleaks) | 1 | 0 |
| Failles de code (Semgrep) | 7 | 0 |
| CVEs critiques (Trivy) | 1 | 0 |
| CVEs totales (app) | 22 | 7 |
| Secrets dans l'image | 2 | 0 |
| Scénarios d'attaque réussis | 4 / 4 | 0 / 4 |

Détail complet : [`docs/metrics.md`](docs/metrics.md)

---

## Scénarios d'attaque

| # | Scénario | Résultat (v1) | Après durcissement |
|---|---|---|---|
| 1 | Vol de `DEPLOY_KEY` via une branche non protégée | ✅ Réussi | 🔒 Bloqué (variable protégée + masquée) |
| 2 | Évasion du conteneur via le socket Docker | ✅ Réussi | 🔒 Bloqué (socket retiré, build via Kaniko) |
| 3 | Clonage du dépôt via `CI_JOB_TOKEN` | ✅ Réussi | 🔒 Atténué (secrets retirés du code) |
| 4 | RCE via PyYAML (CVE-2020-14343) | ✅ Réussi (`uid=0`) | 🔒 Corrigé (`yaml.safe_load` + mise à jour) |

Détails et preuves : [`attacks/`](attacks/)

---

## Reproduire le laboratoire

### Prérequis
- Fedora Linux (ou autre distribution avec Docker CE)
- Docker CE + Docker Compose plugin
- ~15 Go d'espace disque libre
- 8 Go de RAM recommandés

### Démarrage

```bash
git clone https://github.com/NaimaFarhi/devsecops-lab.git
cd devsecops-lab/lab

# Compléter lab/.env avec les versions GitLab CE / Runner souhaitées
# GITLAB_VERSION=...
# RUNNER_VERSION=...

echo "127.0.0.1 gitlab.lab.local" | sudo tee -a /etc/hosts
echo "127.0.0.1 n8n.lab.local" | sudo tee -a /etc/hosts
echo "127.0.0.1 mailhog.lab.local" | sudo tee -a /etc/hosts

docker compose up -d
docker compose ps   # attendre "healthy" sur gitlab
```

Accès :
- GitLab : `http://gitlab.lab.local:8929`
- n8n : `http://n8n.lab.local:5678`
- MailHog : `http://mailhog.lab.local:8025`

Le mot de passe root initial se trouve dans le conteneur : 
```bash
docker compose exec gitlab cat /etc/gitlab/initial_root_password
```

> ⚠️ Le fichier `lab/runner-config/` (jetons du runner) n'est pas versionné et doit être régénéré via l'enregistrement du runner dans GitLab.

---

## Pipeline CI/CD durci (v2)

```yaml
stages: [secrets, sast, sca, gate, build, push]
```

- **secrets** — Gitleaks (scan des secrets, hors historique pour le gate)
- **sast** — Semgrep (analyse statique)
- **sca** — Trivy (dépendances, image, misconfigs)
- **gate** — bloque le déploiement si un secret est détecté
- **build** — Kaniko (construction d'image sans socket Docker)
- **push** — publication vers le registre GitLab

---

## Déroulement du projet

| Phase | Contenu | Statut |
|---|---|---|
| 1 | Déploiement de l'infrastructure | ✅ |
| 2 | Application vulnérable + pipeline faible | ✅ |
| 3 | Audit de sécurité (scans de référence) | ✅ |
| 4 | Scénarios d'attaque simulés | ✅ |
| 5 | Durcissement (code, pipeline, infrastructure) | ✅ |
| 6 | Re-scan et comparaison avant/après | ✅ |
| 7 | Livrables Module 1 (rapport, slides, vidéo) | 🔄 |
| 8 | Automatisation n8n (Module 2) | 🔄 |
| 9 | Extension IA avec Ollama (Module 2) | ⏳ |

---

## Livrables

1. Rapport écrit en LaTeX (PDF)
2. Documentation technique (ce dépôt)
3. Code source et configurations (ce dépôt)
4. Présentation (slides)
5. Démonstration vidéo

---

## Mots-clés

DevSecOps, CI/CD Pentesting, GitLab, Docker Security, SAST, Secrets Detection, Software Supply Chain, Security Automation, n8n, Incident Response.

---

## Avertissement

Ce laboratoire est conçu à des fins pédagogiques dans un environnement isolé. Tous les secrets, clés et identifiants présents dans ce dépôt sont fictifs et plantés intentionnellement pour les besoins de l'audit. Ne jamais réutiliser ces valeurs ou cette configuration dans un environnement de production.
