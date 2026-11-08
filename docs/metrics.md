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
