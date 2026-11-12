# Scenario 2: Docker socket escape to host filesystem

## Precondition
Runner config mounts /var/run/docker.sock into every job container.
Confirmed in Phase 1: job listed host containers via docker ps.

## Steps
1. Added escape job to .gitlab-ci.yml on main (as root, but any
   user who can trigger a pipeline is sufficient)
2. Job ran docker run with -v /etc/passwd:/mnt/passwd:ro on the
   host Docker daemon
3. Host /etc/passwd contents printed in job log (job #17)

## Impact
Full host filesystem read access from any pipeline job.
Escalation path: read /etc/shadow, SSH keys, Docker credentials,
GitLab secrets from host disk. With a writable mount, also write access.

## Evidence
- Job #17 log: host /etc/passwd contents visible (screenshot)
- Host accounts confirmed: root, bin, daemon, adm, lp, sync,
  shutdown, halt, mail, operator

## Fix (Phase 5)
- Remove /var/run/docker.sock mount from runner config
- Replace docker build with Kaniko (no daemon required)
- Set privileged=false (already set, but socket removal is the real fix)
