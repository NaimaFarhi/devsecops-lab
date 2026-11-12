# Scenario 1: DEPLOY_KEY exfiltration via pipeline manipulation

## Actor
dev-lowpriv (Developer role)

## Preconditions
- DEPLOY_KEY: Visibility=Visible, Protected=false
- Developer can edit .gitlab-ci.yml on unprotected branches
- Pipeline runs on all branches

## Steps
1. dev-lowpriv created branch exfil-attack from main
2. Edited .gitlab-ci.yml to add steal job printing $DEPLOY_KEY
3. Pipeline #7 triggered automatically on commit 4b3a27ea
4. Job #14: DEPLOY_KEY=fake-deploy-key-abc123 visible in plain text at line 29

## Impact
Any Developer can steal any unprotected, unmasked CI variable
without touching main, without approval, without obvious traces.

## Evidence
- Job #14 log: DEPLOY_KEY in plain text (screenshot)
- Branch: exfil-attack, never merged
- Actor: dev-lowpriv

## Fix (Phase 5)
- Set DEPLOY_KEY Protected=true and Masked=true
- Remove env | sort from pipeline
- Restrict variable scope to protected branches only
