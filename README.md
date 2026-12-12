# Secure CI/CD Pipeline — DevSecOps reference implementation

![DevSecOps Pipeline](https://github.com/BurhanCodeBase/BurhanNumar-Proxify/actions/workflows/devsecops.yml/badge.svg)

**Repository:** https://github.com/BurhanCodeBase/BurhanNumar-Proxify

A GitHub Actions pipeline that puts **secrets, SAST, SCA, IaC, container and DAST
scanning** in front of every merge, with clear blocking rules and a single place to
track findings (GitHub code scanning, optionally DefectDojo).

The target application is a deliberately small Flask API. The pipeline is the product.

It is a public, simplified version of the kind of pipeline I build and run at work
for ~20 web and 8 mobile applications on Jenkins and GitHub Actions.

## Pipeline

```mermaid
flowchart LR
    PR[Push / PR / weekly schedule] --> S[Secrets<br/>Gitleaks]
    PR --> T[Unit tests<br/>pytest + coverage]
    PR --> SG[SAST<br/>Semgrep]
    PR --> SCA[SCA<br/>Trivy fs]
    PR --> IAC[IaC<br/>Trivy config + Checkov]
    T --> SQ[SAST + quality gate<br/>SonarQube]
    T --> B[Build image] --> CI[Image scan<br/>Trivy image] --> D[DAST<br/>OWASP ZAP baseline]
    S & SG & SCA & IAC & CI --> CS[(GitHub code scanning<br/>SARIF)]
    S & SG & SCA & IAC & CI --> DD[(DefectDojo<br/>optional)]
```

## What each stage checks and when it blocks

| Stage | Tool | Scans | Blocks the merge when |
|---|---|---|---|
| Secrets | Gitleaks | Full git history | Any secret is found |
| Unit tests | pytest, pytest-cov | `app/` | A test fails or coverage < 80 % |
| SAST | Semgrep (`p/python`, `p/flask`, `p/dockerfile`) | Source code, Dockerfile | Any rule matches |
| SAST + quality gate | SonarQube / SonarCloud *(optional)* | Source code, coverage | The quality gate fails |
| SCA | Trivy (fs) | `requirements.txt` | A **fixable** HIGH/CRITICAL CVE exists |
| IaC | Trivy (config) | Terraform, Dockerfile | A HIGH/CRITICAL misconfiguration exists |
| IaC | Checkov | Terraform, Dockerfile | Report-only (see below) |
| Container | Trivy (image) | Built image (OS + Python packages) | A **fixable** HIGH/CRITICAL CVE exists |
| DAST | OWASP ZAP baseline | Running container | Report-only (see below) |

All scanners write **SARIF**, which is uploaded to the repository's *Security → Code
scanning* tab, so developers see findings in one place, inline on the pull request.

## Design decisions

- **Block on what a developer can fix today.** SCA and image scans use
  `ignore-unfixed`: an unfixed CVE in the base image cannot be resolved in a PR, so
  it is tracked, not used to block the team. Fixable HIGH/CRITICAL issues block.
- **One blocking tool per category, others report-only.** Trivy is the IaC gate;
  Checkov adds a second opinion in the Security tab without doubling the noise.
  When a Checkov rule does not apply, it is skipped *in the code* with a reason
  (see `infra/terraform/main.tf`), so the decision is reviewed like any other change.
- **DAST starts report-only.** A new ZAP baseline produces findings that need triage
  first. Once the rule set is tuned (`.zap/rules.tsv`), `fail_action` is switched on.
- **Weekly scheduled run.** New CVEs are published against code that did not change.
- **Least privilege.** The workflow token is `contents: read` by default; only the
  jobs that upload SARIF get `security-events: write`. The container runs as a
  non-root user with a health check.
- **Dependencies stay current.** Dependabot opens weekly PRs for pip, Docker,
  GitHub Actions and Terraform providers, and every PR goes through the same gates.

## Vulnerability management with DefectDojo (optional)

The `defectdojo` job re-imports every SARIF report into DefectDojo after each run
(`scripts/defectdojo_import.sh`). It uses `reimport-scan` with `close_old_findings`,
so one test per scanner always reflects the latest run and fixed issues close
automatically. This is where findings are deduplicated, prioritised and assigned.

Enable it with repository settings:

| Type | Name | Value |
|---|---|---|
| Variable | `DEFECTDOJO_ENABLED` | `true` |
| Variable | `DEFECTDOJO_URL` | `https://defectdojo.example.com` |
| Secret | `DEFECTDOJO_API_KEY` | API v2 key |

## SonarQube / SonarCloud (optional)

| Type | Name | Value |
|---|---|---|
| Variable | `SONAR_ENABLED` | `true` |
| Variable | `SONAR_HOST_URL` | Self-hosted URL (defaults to `https://sonarcloud.io`) |
| Secret | `SONAR_TOKEN` | Analysis token |

Set your organization and project key in `sonar-project.properties`. On SonarCloud,
turn off *Automatic Analysis* for the project, since the analysis runs in CI.

## Repository layout

```
app/                    Flask API (scan target)
tests/                  pytest unit tests
infra/terraform/        Hardened S3 + KMS example, scanned only (never applied)
scripts/                DefectDojo import script
.github/workflows/      devsecops.yml — the pipeline
.github/dependabot.yml  Automated dependency updates
Dockerfile              Non-root, health-checked runtime image
```

## Run it locally

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
pytest --cov=app

docker build -t secure-cicd-demo .
docker run --rm -p 8000:8000 secure-cicd-demo
curl http://localhost:8000/health

# The same scans the pipeline runs
docker run --rm -v "$PWD:/repo" ghcr.io/gitleaks/gitleaks:v8.21.2 detect --source /repo
docker run --rm -v "$PWD:/src" -w /src semgrep/semgrep semgrep scan --config p/python
trivy fs --severity HIGH,CRITICAL --ignore-unfixed .
trivy config --severity HIGH,CRITICAL .
trivy image --severity HIGH,CRITICAL --ignore-unfixed secure-cicd-demo
```

## Author

**Burhan Numar** — DevSecOps Engineer, Istanbul ·
[LinkedIn](https://www.linkedin.com/in/burhan-numar-4379aa163) ·
[burhannumar.com](https://burhannumar.com)

Licensed under the MIT License.
