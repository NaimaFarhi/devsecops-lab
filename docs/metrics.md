# Metrics and planted-flaw list (written BEFORE scanning)

## Planted flaws
| # | Flaw | Location | Expected detector |
|---|------|----------|-------------------|
| 1 | Hardcoded Flask SECRET_KEY | app.py | Semgrep (maybe Gitleaks) |
| 2 | SQL injection | app.py /user | Semgrep |
| 3 | Command injection | app.py /ping | Semgrep |
| 4 | Unsafe yaml.load | app.py /load | Semgrep |
| 5 | Flask debug=True | app.py | Semgrep |
| 6 | Fake AWS keys, DB password | config.py | Gitleaks |
| 7 | Deleted token in git history | old.env (commits 4eec2c1, cf421de) | Gitleaks |
| 8 | Old dependencies | requirements.txt | Trivy |
| 9 | Secret in image layer (API_KEY), runs as root | Dockerfile | Trivy (misconfig/secret scan) |
| 10 | Unprotected, unmasked CI variable | CI settings | Manual review |
| 11 | env dump in job log | .gitlab-ci.yml | Manual review |
| 12 | Docker socket mounted in runner | runner config | Manual review |

## Metrics to count (before and after)
- Findings per tool by severity (critical/high/medium/low)
- Planted flaws detected / planted flaws (detection rate), plus false positives
- Secrets found vs. planted
- Attack scenarios that still succeed
- Runner and token privileges (scopes, socket access, protected variables)

## Baseline: Gitleaks (default config, 6 commits scanned)
- Findings reported: 1 (rule: generic-api-key, config.py line 2, AWS secret)
- Planted secrets: 6 (AWS key ID, AWS secret, DB_PASSWORD, ghp token in old.env history, SECRET_KEY, Dockerfile API_KEY)
- Detected: 1 / 6
- Missed: AWS key ID, DB_PASSWORD, old.env token, SECRET_KEY, API_KEY
- Counting rule (keep identical after remediation): each planted secret counted separately.

## Baseline: Semgrep (--config auto, image digest sha256:2e45517a85e13a9cca14a2a00df6bb48affd66b8ebfae1b0991cd57578362fb0)
- Raw findings: 15 (12 ERROR, 3 WARNING); 329 rules run on 6 files
- Distinct planted flaws detected: 7 (SQLi, cmd injection, yaml.load, debug, SECRET_KEY, no USER, AWS secret)
- Missed: AWS key ID, DB_PASSWORD, old.env token, Dockerfile API_KEY, CI config flaws
- Unplanted but valid: avoid_app_run_with_bad_host (0.0.0.0 binding)
- Counting rule: distinct flaw, not raw finding count. Duplicate rules on the same flaw count once.

## Baseline: Trivy (image digest sha256:8f6bb947dbc528902e11f2f5be52f7b519f6a39d5d148f41166f2040499768fb, vuln DB downloaded 2026-11-09)
- fs scan (vuln,secret,misconfig): 22 CVEs (1 CRITICAL, 3 HIGH, 16 MEDIUM, 2 LOW) in requirements.txt
- fs secrets: aws-access-key-id (line 1), aws-secret-access-key (line 2)
- fs misconfigs: DS-0002 HIGH (root user), DS-0026 LOW (no HEALTHCHECK, unplanted), DS-0031 CRITICAL (secret in ENV, believed to be API_KEY)
- image scan 87364770 (vuln,secret only, misconfig scanner NOT run): 526 vulns (7 CRITICAL, 138 HIGH, 215 MEDIUM, 163 LOW, 3 UNKNOWN), Debian 13.1 base
- Reporting rule: app-dependency CVEs and OS-package CVEs are counted separately
- Combined secret detection (Gitleaks + Semgrep + Trivy): 4/6; missed by all: DB_PASSWORD, old.env token

## Baseline: Trivy
- Image: 87364770 (Trivy image sha256:8f6bb947dbc528902e11f2f5be52f7b519f6a39d5d148f41166f2040499768fb), vuln DB 2026-11-09
- fs scan (vuln,secret,misconfig): 22 app-dependency CVEs (1 CRITICAL PyYAML CVE-2020-14343, 3 HIGH, 16 MEDIUM, 2 LOW)
- fs secrets: aws-access-key-id config.py:1, aws-secret-access-key config.py:2
- fs misconfigs: DS-0002 (root user), DS-0026 (no HEALTHCHECK, unplanted), DS-0031 (API_KEY in ENV, Dockerfile:6)
- image scan (vuln,secret only): 526 vulns = 483 OS packages (Debian 13.1) + 43 Python packages; misconfig scanner not run
- Reporting rule: app dependency CVEs and OS-package CVEs counted separately
- Combined secret detection (Gitleaks + Semgrep + Trivy): 4/6; missed by all: DB_PASSWORD, old.env token
