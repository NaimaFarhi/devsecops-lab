# DevSecOps Lab — Module 1 Report Reference
# All data needed for the LaTeX report

---

## Project info
- **Title:** DevSecOps Penetration Testing — Audit avancé d'une infrastructure CI/CD
- **Tools:** Gitleaks, Semgrep, Trivy, Docker, GitLab CE 19.5.3
- **Lab:** Fedora 44, Docker 29.9.3, GitLab CE 19.5.3, Runner v19.5.3
- **App:** Flask (Python), vulnerable by design
- **Repo:** https://github.com/NaimaFarhi/devsecops-lab

---

## Phase 1: Infrastructure

### Architecture
- GitLab CE 19.5.3 (port 8929, registry port 5050)
- GitLab Runner v19.5.3 (Docker executor)
- Container registry (plain HTTP, insecure-registries configured)
- All running via Docker Compose on Fedora 44

### Key configs
- `lab/docker-compose.yml` — full compose file
- `lab/runner-config/config.toml` — runner config (v2: socket removed)
- `/etc/docker/daemon.json` — insecure-registries

### Validation results (all passed)
1. Pipeline #1 green: job ran `echo "runner works"` and `docker ps`
2. `docker ps` inside job listed host containers (Scenario 2 precondition)
3. `git clone http://gitlab.lab.local:8929/root/vuln-app.git` from host
4. `docker push gitlab.lab.local:5050/root/vuln-app/test:1` succeeded

### Users created
- `root` (admin)
- `maintainer1` (Maintainer on vuln-app)
- `dev-lowpriv` (Developer on vuln-app)

---

## Phase 2: Vulnerable Application

### Planted flaws (written BEFORE scanning)

| # | Flaw | Location | Expected detector |
|---|---|---|---|
| 1 | Hardcoded SECRET_KEY | app.py:7 | Semgrep / Gitleaks |
| 2 | SQL injection | app.py:20 /user | Semgrep |
| 3 | Command injection | app.py:27 /ping | Semgrep |
| 4 | Unsafe yaml.load | app.py:32 /load | Semgrep |
| 5 | debug=True + 0.0.0.0 | app.py:35 | Semgrep |
| 6 | AWS_ACCESS_KEY_ID | config.py:1 | Gitleaks / Trivy |
| 7 | AWS_SECRET_ACCESS_KEY | config.py:2 | Gitleaks / Semgrep / Trivy |
| 8 | DB_PASSWORD | config.py:3 | None (missed by all) |
| 9 | Deleted token in git history | old.env commits 4eec2c1/cf421de | Gitleaks |
| 10 | API_KEY in image layer | Dockerfile:6 ENV | Trivy DS-0031 |
| 11 | Runs as root | Dockerfile | Semgrep / Trivy DS-0002 |
| 12 | Unprotected/unmasked variable | CI settings | Manual |
| 13 | env | sort dumps secrets | .gitlab-ci.yml | Manual |
| 14 | Docker socket mounted | runner config.toml | Manual |

### Vulnerable dependency versions
- Flask 2.0.1 → CVE-2023-30861 (HIGH)
- Werkzeug 2.0.1 → CVE-2023-25577, CVE-2024-34069 (HIGH)
- Jinja2 3.0.1 → CVE-2024-22195, CVE-2024-34064 (MEDIUM)
- PyYAML 5.3.1 → CVE-2020-14343 (CRITICAL)
- requests 2.25.0 → CVE-2023-32681 (MEDIUM)

### Baseline tag: v1-baseline

---

## Phase 3: Baseline Scans

### Gitleaks (default config, 6 commits, full history)
- **Findings:** 1
- **Found:** AWS_SECRET_ACCESS_KEY in config.py:2 (rule: generic-api-key, entropy 5.27)
- **Missed:** AWS key ID, DB_PASSWORD, old.env token, SECRET_KEY, API_KEY
- **Detection rate:** 1/6 secrets
- **Report:** reports/before/gitleaks-before.json

### Semgrep (--config auto, 329 rules, 6 files)
- **Raw findings:** 15 (12 ERROR, 3 WARNING)
- **Distinct planted flaws:** 7
- **Found:** SQLi (5 rules), CMDi (3 rules), yaml.load (2 rules), debug=True, SECRET_KEY, missing USER, AWS secret
- **Unplanted but valid:** avoid_app_run_with_bad_host (0.0.0.0 binding)
- **Missed:** AWS key ID, DB_PASSWORD, old.env token, API_KEY
- **Image digest:** sha256:2e45517a85e13a9cca14a2a00df6bb48affd66b8ebfae1b0991cd57578362fb0
- **Report:** reports/before/semgrep-before.json

### Trivy fs (vuln,secret,misconfig — vuln DB 2026-11-09)
- **CVEs:** 22 total (1 CRITICAL, 3 HIGH, 16 MEDIUM, 2 LOW)
  - CRITICAL: PyYAML 5.3.1 / CVE-2020-14343
  - HIGH: Flask CVE-2023-30861, Werkzeug CVE-2023-25577, CVE-2024-34069
- **Secrets:** aws-access-key-id config.py:1, aws-secret-access-key config.py:2
- **Misconfigs:** DS-0002 HIGH (root user), DS-0026 LOW (no HEALTHCHECK), DS-0031 CRITICAL (API_KEY in ENV)
- **Report:** reports/before/trivy-fs-before.json

### Trivy image (image 87364770 — vuln DB 2026-11-09)
- **Total CVEs:** 526 (7 CRITICAL, 138 HIGH, 215 MEDIUM, 163 LOW, 3 UNKNOWN)
- **Split:** 483 OS packages (Debian 13.1) + 43 Python packages
- **Secrets:** same two AWS keys inside image layer
- **Report:** reports/before/trivy-image-before.json

### Combined secret detection
| Secret | Gitleaks | Semgrep | Trivy |
|---|---|---|---|
| AWS key ID | ❌ | ❌ | ✅ |
| AWS secret | ✅ | ✅ | ✅ |
| DB_PASSWORD | ❌ | ❌ | ❌ |
| old.env token | ❌ | N/A | N/A |
| SECRET_KEY | ❌ | ✅ | ❌ |
| API_KEY (Dockerfile) | ❌ | ❌ | ✅ (DS-0031) |
**Result: 4/6 secrets detected. DB_PASSWORD and old.env token missed by all.**

---

## Phase 4: Attack Scenarios

### Scenario 1: DEPLOY_KEY theft (Job #14, Pipeline #7)
- **Actor:** dev-lowpriv (Developer role)
- **Method:** Created branch `exfil-attack`, added `steal` job printing `$DEPLOY_KEY`
- **Result:** `DEPLOY_KEY=fake-deploy-key-abc123` visible at line 29
- **Finding:** Branch protection works; variable protection did not
- **Evidence:** docs/screenshots/phase4-scenario1-job14-exfil.png

### Scenario 2: Docker socket escape (Job #17)
- **Method:** Job ran `docker run -v /etc/passwd:/mnt/passwd:ro alpine cat /mnt/passwd`
- **Result:** Full host /etc/passwd printed in job log
- **Host accounts visible:** root, bin, daemon, adm, lp, sync, shutdown, halt, mail, operator
- **Evidence:** docs/screenshots/phase4-scenario2.png

### Scenario 3: CI_JOB_TOKEN abuse (Job #41, Pipeline #50)
- **Method:** Job cloned repo using `http://gitlab-ci-token:$CI_JOB_TOKEN@...`
- **Result:** CLONE SUCCEEDED + config.py read showing all 3 secrets
- **Secrets leaked:** AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY, DB_PASSWORD
- **Evidence:** docs/screenshots/phase4-scenario3.png (needs saving)

### Scenario 4: PyYAML RCE
- **CVE:** CVE-2020-14343 (CRITICAL)
- **Endpoint:** POST /load with yaml.load(Loader=yaml.Loader)
- **Payload:** `!!python/object/apply:subprocess.check_output [["id"]]`
- **Result:** `b'uid=0(root) gid=0(root) groups=0(root)\n'`
- **Second payload:** `cat /etc/passwd` → full file returned
- **Bonus:** Docker BuildKit flagged API_KEY during build (SecretsUsedInArgOrEnv)
- **Evidence:** docs/screenshots/phase4-scenario4-rce.png (needs saving)

---

## Phase 5: Hardening

### Code fixes
| File | Change |
|---|---|
| app.py | Parameterized query, input validation on /ping, yaml.safe_load, debug=False, SECRET_KEY from env |
| config.py | Deleted entirely |
| requirements.txt | All deps updated to fixed versions |
| Dockerfile | Removed ENV API_KEY, added USER appuser, added HEALTHCHECK, copy only needed files |
| .gitleaks.toml | Custom rule for DB_PASSWORD |

### Fixed dependency versions
- Flask 3.1.0
- Werkzeug 3.1.0
- Jinja2 3.1.6
- PyYAML 6.0.2
- requests 2.32.4

### Pipeline changes (v2)
- Removed: env | sort, attack jobs (escape, token-abuse, steal)
- Added stages: secrets (Gitleaks), sast (Semgrep), sca (Trivy), gate
- Gate: blocks deployment if Gitleaks finds secrets in current code
- Build: switched from docker:cli + socket to Kaniko (no socket needed)

### Infrastructure changes
- Runner: Docker socket removed from volumes (`/var/run/docker.sock` gone)
- DEPLOY_KEY: Visibility=Masked, Protected=true

### Pipeline #53 result (v2-hardened)
- gitleaks ✅, semgrep ✅, trivy ✅, gate ✅, build ✅, push ✅
- Gate behaviour proved: blocked pipeline #52 when 2 secrets found in history

---

## Phase 6: After Scans (vuln DB 2026-12-05)

### Gitleaks after
- Secrets in current code: 0 (down from 1)
- Git history: unchanged (permanent, documented as known limitation)

### Semgrep after
- Raw findings: 1 (down from 15)
- Remaining: avoid_app_run_with_bad_host (unplanted, 0.0.0.0 binding, not fixed)
- All 7 planted flaws: 0

### Trivy fs after
- CVEs: 7 (down from 22) — 0 CRITICAL, 0 HIGH, 5 MEDIUM, 2 LOW
- Secrets: 0 (down from 2)
- Misconfigs: 0 (down from 3)

### Trivy image after
- Python packages: 24 CVEs (down from 43, 44% reduction)
- OS packages: 559 (up from 483 — DB drift, not regression)
- Note: DB updated 27 days between scans. Report OS separately.

---

## Before/After Summary Table

| Metric | Before (v1) | After (v2) | Change |
|---|---|---|---|
| Gitleaks secrets | 1 | 0 | -100% |
| Semgrep findings (raw) | 15 | 1 | -93% |
| Semgrep planted flaws | 7 | 0 | -100% |
| Trivy CRITICAL CVEs | 1 | 0 | -100% |
| Trivy HIGH CVEs | 3 | 0 | -100% |
| Trivy total app CVEs | 22 | 7 | -68% |
| Trivy secrets | 2 | 0 | -100% |
| Trivy misconfigs | 3 | 0 | -100% |
| Python image CVEs | 43 | 24 | -44% |
| Attack scenarios successful | 4/4 | 0/4 | -100% |
| Pipeline security stages | 0 | 4 | +4 |
| Docker socket exposed | Yes | No | Fixed |
| Secret variable protected | No | Yes | Fixed |

---

## Deliverable Checklist (Module 1)

### 1. LaTeX report (PDF) — Overleaf
Structure:
1. Introduction / Problématique
2. État de l'art (DevSecOps, CI/CD security, tools)
3. Architecture du laboratoire (Phase 1)
4. Application vulnérable (Phase 2)
5. Audit de sécurité (Phase 3) — tables + findings
6. Scénarios d'attaque (Phase 4) — 4 scenarios with evidence
7. Durcissement (Phase 5) — changes made
8. Résultats avant/après (Phase 6) — comparison table
9. Conclusion
10. Annexes (screenshots, raw scan outputs)

### 2. Technical documentation
- Architecture diagram (from slide 2)
- Screenshots (see list above)
- Scan reports: reports/before/ and reports/after/
- Attack notes: attacks/scenario-1/ through scenario-4/

### 3. Source code (GitHub)
- https://github.com/NaimaFarhi/devsecops-lab
- Includes: lab configs, app v1+v2, pipelines, attack notes, scan reports, metrics

### 4. Slides
- Already created (4 slides: cover + phases 1-3)
- Need to add: Phase 4 (attacks), Phase 5 (hardening), Phase 6 (before/after)

### 5. Video (2 minutes)
Script suggestion:
- 0:00-0:20 — Show the lab running (docker compose ps, GitLab UI)
- 0:20-0:40 — Scan results before (terminal: Gitleaks 1, Semgrep 15, Trivy 22)
- 0:40-1:10 — Scenario 1 (dev-lowpriv steals DEPLOY_KEY, job #14 log)
- 1:10-1:30 — Scenario 2 (escape job reads /etc/passwd, job #17 log)
- 1:30-1:50 — Pipeline #53 all green (all 6 stages pass)
- 1:50-2:00 — Before/after table in terminal or slides

---

## Missing screenshots still needed
1. phase1-pipeline-green.png — Pipeline #1 job list
2. phase1-runner-online.png — Admin Area → Runners
3. phase2-registry-app.png — Deploy → Container registry → app
4. phase3-gitleaks-before.png — terminal showing 1 finding
5. phase3-semgrep-before.png — terminal showing 15 findings
6. phase4-scenario3.png — Job #41 clone + secrets
7. phase4-scenario4-rce.png — terminal PyYAML exploit output
8. phase5-pipeline-green.png — Pipeline #53 all 6 green
9. phase5-gate-passed.png — Job #58 gate passed log
10. phase5-deploy-key-fixed.png — DEPLOY_KEY Protected+Masked

---

## OWASP Top 10 CI/CD Security Risks — Mapping

Reference: OWASP CI/CD Security Top 10 (Cider Security)

| ID | Risk | Covered by | Evidence |
|---|---|---|---|
| CICD-SEC-1 | Insufficient Flow Control Mechanisms | Scenario 1 + 1b | Unprotected branch pushes, MR approval bypass |
| CICD-SEC-2 | Inadequate Identity and Access Management | Scenario 3 | CI_JOB_TOKEN with no scope restriction |
| CICD-SEC-3 | Dependency Chain Abuse | Scenario 4 + Trivy scans | PyYAML CVE-2020-14343, 22 vulnerable deps |
| CICD-SEC-4 | Poisoned Pipeline Execution (PPE) | Scenario 1 | dev-lowpriv modifies .gitlab-ci.yml on unprotected branch |
| CICD-SEC-5 | Insufficient Pipeline-Based Access Controls (PBAC) | Scenario 2 | Docker socket mounted, job has host-level Docker control |
| CICD-SEC-6 | Insufficient Credential Hygiene | Scenario 1 | DEPLOY_KEY unprotected/unmasked, secrets in config.py |
| CICD-SEC-7 | Insecure System Configuration | Scenario 2 | Docker socket mount, runner misconfiguration |
| CICD-SEC-8 | Ungoverned Usage of 3rd Party Services | Not directly tested | Scanner images (Gitleaks/Semgrep/Trivy) pulled unpinned by digest |
| CICD-SEC-9 | Improper Artifact Integrity Validation | Partially — no image signing implemented | Gap noted for future work |
| CICD-SEC-10 | Insufficient Logging and Visibility | Partially — GitLab job logs only | No centralized SIEM; n8n (Module 2) addresses this gap |

**Key finding:** 7 of 10 OWASP CI/CD risk categories are directly demonstrated by the lab's 4 attack scenarios plus the scan results. CICD-SEC-8, 9 and 10 are identified as gaps, with CICD-SEC-10 explicitly addressed by Module 2's n8n automation (centralized alerting and incident tracking).
