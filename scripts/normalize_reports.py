
#!/usr/bin/env python3

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path


def load_json(path, default):
    try:
        with open(path, "r", encoding="utf-8") as file:
            return json.load(file)
    except FileNotFoundError:
        print(f"Warning: {path} not found; using empty report.", file=sys.stderr)
        return default
    except json.JSONDecodeError as error:
        print(f"Warning: invalid JSON in {path}: {error}", file=sys.stderr)
        return default


def normalize_gitleaks(report):
    findings = []

    if not isinstance(report, list):
        return findings

    for item in report:
        findings.append({
            "tool": "Gitleaks",
            "severity": "HIGH",
            "title": item.get("Description") or item.get("RuleID") or "Secret detected",
            "file": item.get("File", "Unknown"),
            "line": item.get("StartLine"),
            "rule_id": item.get("RuleID", "unknown")
        })

    return findings


def normalize_semgrep(report):
    findings = []

    for item in report.get("results", []):
        extra = item.get("extra", {})
        original_severity = str(extra.get("severity", "INFO")).upper()

        severity_map = {
            "ERROR": "HIGH",
            "WARNING": "MEDIUM",
            "INFO": "LOW"
        }

        metadata = extra.get("metadata", {})
        start = item.get("start", {})

        findings.append({
            "tool": "Semgrep",
            "severity": severity_map.get(original_severity, "LOW"),
            "title": extra.get("message", "Semgrep finding"),
            "file": item.get("path", "Unknown"),
            "line": start.get("line"),
            "rule_id": item.get("check_id", "unknown"),
            "cwe": metadata.get("cwe", []),
            "owasp": metadata.get("owasp", [])
        })

    return findings


def normalize_trivy(report):
    findings = []

    for result in report.get("Results", []) or []:
        target = result.get("Target", "Unknown")

        for item in result.get("Vulnerabilities", []) or []:
            findings.append({
                "tool": "Trivy",
                "severity": str(item.get("Severity", "UNKNOWN")).upper(),
                "title": item.get("Title") or item.get("VulnerabilityID", "Vulnerability"),
                "file": target,
                "line": None,
                "rule_id": item.get("VulnerabilityID", "unknown"),
                "package": item.get("PkgName"),
                "installed_version": item.get("InstalledVersion"),
                "fixed_version": item.get("FixedVersion")
            })

        for item in result.get("Misconfigurations", []) or []:
            findings.append({
                "tool": "Trivy",
                "severity": str(item.get("Severity", "UNKNOWN")).upper(),
                "title": item.get("Title") or item.get("ID", "Misconfiguration"),
                "file": target,
                "line": None,
                "rule_id": item.get("ID", "unknown")
            })

        # Include secret finding metadata only; never include the matched secret.
        for item in result.get("Secrets", []) or []:
            findings.append({
                "tool": "Trivy",
                "severity": "HIGH",
                "title": item.get("Title") or "Secret detected",
                "file": target,
                "line": item.get("StartLine"),
                "rule_id": item.get("RuleID", "unknown")
            })

    return findings


def main():
    gitleaks_path = sys.argv[1] if len(sys.argv) > 1 else "gitleaks-report.json"
    semgrep_path = sys.argv[2] if len(sys.argv) > 2 else "semgrep-report.json"
    trivy_path = sys.argv[3] if len(sys.argv) > 3 else "trivy-report.json"

    gitleaks = load_json(gitleaks_path, [])
    semgrep = load_json(semgrep_path, {})
    trivy = load_json(trivy_path, {})

    findings = []
    findings.extend(normalize_gitleaks(gitleaks))
    findings.extend(normalize_semgrep(semgrep))
    findings.extend(normalize_trivy(trivy))

    counts = {
        "CRITICAL": 0,
        "HIGH": 0,
        "MEDIUM": 0,
        "LOW": 0,
        "UNKNOWN": 0
    }

    for finding in findings:
        severity = finding["severity"]
        if severity in counts:
            counts[severity] += 1
        else:
            counts["UNKNOWN"] += 1

    payload = {
        "project": os.getenv("CI_PROJECT_NAME", "DevSecOps Shield"),
        "pipeline_id": os.getenv("CI_PIPELINE_ID", "local-test"),
        "branch": os.getenv("CI_COMMIT_REF_NAME", "local"),
        "commit": os.getenv("CI_COMMIT_SHORT_SHA", "local-test"),
        "scan_date": datetime.now(timezone.utc).isoformat(),
        "total_findings": len(findings),
        "counts": counts,
        "findings": findings
    }

    print(json.dumps(payload, indent=2))


if __name__ == "__main__":
    main()
