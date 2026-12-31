# pipelines

[![ci](https://github.com/alva-p/pipelines/actions/workflows/ci.yml/badge.svg)](https://github.com/alva-p/pipelines/actions/workflows/ci.yml)
[![OpenSSF Scorecard](https://api.scorecard.dev/projects/github.com/alva-p/pipelines/badge)](https://scorecard.dev/viewer/?uri=github.com/alva-p/pipelines)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

Reusable GitHub Actions workflows: Python, Node, Docker, Terraform, Kubernetes and Solidity, with security scanning built in.
Fix a pipeline once here and every repo that calls it gets the fix. Each project keeps one short `ci.yml` that says only what is specific to it.

They are generic on purpose: anyone can call them from their own repo, or copy them as a starting point. MIT licensed, no credit required.

## Workflows

| Stack | Workflow | What it does |
|---|---|---|
| Python | [`python-ci.yml`](.github/workflows/python-ci.yml) | ruff (the project's own rules) and pytest when there are tests |
| Node | [`node-ci.yml`](.github/workflows/node-ci.yml) | `npm ci` + build + test (lockfile required); `node --check` when there is no `package.json` |
| Docker | [`docker-ci.yml`](.github/workflows/docker-ci.yml) | hadolint, build **once**, Trivy scan of that exact image, push the same bytes to GHCR as `:sha-<short>` and `:main` |
| Terraform | [`terraform.yml`](.github/workflows/terraform.yml) | fmt, validate, `terraform test`, tflint, Checkov → plan and monthly cost change (Infracost) posted on the PR → gated apply of the reviewed plan → scheduled drift detection. AWS through OIDC, no keys |
| Kubernetes | [`k8s.yml`](.github/workflows/k8s.yml) | `helm lint --strict`, charts rendered, kubeconform schema check (CRDs included), Checkov on manifests and charts |
| Solidity | [`foundry.yml`](.github/workflows/foundry.yml) | `forge fmt`, build with contract sizes, fuzz tests, coverage, gas regression check against `.gas-snapshot`, Slither with findings in code scanning |
| Shell | [`bash-ci.yml`](.github/workflows/bash-ci.yml) | shellcheck; every compose file parsed with its `.env.example` (proves the example lists every required variable) |
| Security | [`security.yml`](.github/workflows/security.yml) | gitleaks over the whole history, dependency review on PRs, CodeQL for the languages you name |
| Upkeep | [`dependabot-auto-merge.yml`](.github/workflows/dependabot-auto-merge.yml) | Dependabot **patch** bumps merge themselves once required checks pass |

Every input is documented at the top of its workflow file.

## Use one

1. Copy the closest file from [`examples/`](examples) to `.github/workflows/` in your repo.
2. Keep the `permissions:` block of each job: the reusable workflow can only use what the caller grants.
3. Pin `@v1`, or a commit SHA (`@<sha> # v1`) if you want to review every change. GitHub's new
   [workflow lockfiles](https://github.blog/changelog/2026-10-28-github-actions-workflow-lockfiles-are-generally-available/) don't cover reusable
   workflows, so [pinact](https://github.com/suzuki-shunsuke/pinact) is the tool that keeps that SHA up to date.

```yaml
jobs:
  infra:
    uses: alva-p/pipelines/.github/workflows/terraform.yml@v1
    permissions:
      contents: read
      security-events: write
      id-token: write
      pull-requests: write
    with:
      working-directory: infra
      aws-role-arn: arn:aws:iam::123456789012:role/github-terraform
      apply: true
```

| Example | For |
|---|---|
| [`python-service.yml`](examples/python-service.yml) | Python app shipped as a container |
| [`node-service.yml`](examples/node-service.yml) | Node app + Dependabot auto-merge |
| [`terraform-aws.yml`](examples/terraform-aws.yml) | AWS infra with PR plans, cost estimate, approval gate and drift check |
| [`k8s.yml`](examples/k8s.yml) | Kubernetes manifests and Helm charts |
| [`foundry.yml`](examples/foundry.yml) | Solidity smart contracts with gas and security gates |

## Terraform flow

![Terraform flow](docs/terraform.svg)

`apply` never applies a plan nobody saw: it re-plans and stops if the result differs from the reviewed one.
The binary plan (which embeds state and secrets) is never uploaded; only the masked text plan is.

## From push to running container

![CI/CD flow](docs/pipelines.svg)

The homelab pulls; GitHub never reaches into it. No self-hosted runner, no SSH key or VPN key in CI.

| Repo | Calls |
|---|---|
| [homelab](https://github.com/alva-p/homelab) | bash-ci, security, dependabot-auto-merge |
| [infra](https://github.com/alva-p/infra) | terraform (checks and tests; state stays on the home server) |
| deals-watch (private) | python-ci, security, docker-ci, dependabot-auto-merge |
| [yt-jam](https://github.com/alva-p/yt-jam) | node-ci, security, docker-ci, dependabot-auto-merge |
| findings-crm (private) | node-ci, security, docker-ci, dependabot-auto-merge |

## Rules these workflows follow

- **`permissions: {}` at the top, and each job asks only for what it uses.** Only `docker-ci` can write packages; only the scanners can write code-scanning results.
- **Actions pinned to a full commit SHA** with the version as a comment; Dependabot bumps both together. Tools run as pinned container images (`trivy`, `checkov`, `gitleaks`, `hadolint`, `kubeconform`, `helm`, `actionlint`) or pinned package versions.
- **No long-lived secrets.** GHCR uses the job's own `GITHUB_TOKEN`; AWS uses short-lived OIDC credentials. Checkouts don't keep credentials (`persist-credentials: false`).
- **Inputs never go straight into a shell line.** They pass through `env:`, so a crafted input can't inject commands.
- **What ships is what was checked.** The image is built once and pushed after Trivy; Terraform applies only the plan that was reviewed.
- **Findings land where you look.** Checkov, Slither and CodeQL upload SARIF, so issues show up inline on the PR.
- **Tested before callers use it.** [`ci.yml`](.github/workflows/ci.yml) runs actionlint and calls every workflow against [`fixture/`](fixture): a Python app, a Node package, a shell script, a Terraform root with its tests, a Foundry project and hardened Kubernetes manifests plus a Helm chart.

Both diagrams are generated: edit [`docs/render.py`](docs/render.py) and run `python3 docs/render.py`.

## Versioning

Callers pin `@v1`. Every change ships as a [release](https://github.com/alva-p/pipelines/releases) (`v1.x.y`, with notes) and `v1` moves to it; a change that could break a caller gets a new major tag. Pin `@v1.x.y` or its SHA to take changes only when you choose.

## License

[MIT](LICENSE)
