# Scenario 3: CI_JOB_TOKEN abuse

## Precondition
Every pipeline job receives CI_JOB_TOKEN automatically.
Token scope restriction not enforced for internal cloning.

## Steps
1. Added token-abuse job to .gitlab-ci.yml on main
2. Job cloned vuln-app using CI_JOB_TOKEN as password
3. Job read config.py from the cloned repo

## Evidence (job #41, pipeline #50)
- CLONE SUCCEEDED: repo cloned with no additional credentials
- config.py contents printed in job log:
  AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY, DB_PASSWORD all visible

## Impact
Any pipeline job can clone the repository and read all source files
including secrets, using only the token it receives automatically.
No extra permissions, no user interaction required.

## Fix (Phase 5)
- Remove secrets from config.py entirely
- Use CI/CD variables with Protected=true and Masked=true
- Enable CI_JOB_TOKEN scope restriction in Settings > CI/CD > Job token permissions
