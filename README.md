# pipelines

[![ci](https://github.com/alva-p/pipelines/actions/workflows/ci.yml/badge.svg)](https://github.com/alva-p/pipelines/actions/workflows/ci.yml)

Reusable GitHub Actions workflows for my projects. Fix a pipeline once here and every repo that calls it gets the fix.
Each project keeps one short `ci.yml` that says only what is specific to it.

## Workflows

| Workflow | What it does |
|---|---|
| [`docker-ci.yml`](.github/workflows/docker-ci.yml) | hadolint, build **once**, Trivy scan of that exact image (fails on fixable CRITICAL by default), then pushes the same bytes to GHCR as `:sha-<short>` and `:main` from the default branch |
| [`python-ci.yml`](.github/workflows/python-ci.yml) | ruff (the project's own rule set) and pytest when the project has tests |
| [`node-ci.yml`](.github/workflows/node-ci.yml) | `npm ci` + build + test when there is a `package.json` (lockfile required), `node --check` on every file otherwise |
| [`bash-ci.yml`](.github/workflows/bash-ci.yml) | shellcheck on tracked scripts; every compose file parsed with its `.env.example`, which proves the example lists every required variable |
| [`security.yml`](.github/workflows/security.yml) | gitleaks over the whole git history, dependency review on pull requests, CodeQL for the languages you name |
| [`dependabot-auto-merge.yml`](.github/workflows/dependabot-auto-merge.yml) | Queues Dependabot **patch** bumps to merge themselves once the required checks pass |

## Using them

A project's whole CI, for example [deals-watch](https://github.com/alva-p/deals-watch):

```yaml
name: ci
on:
  push:
    branches: [main]
  pull_request:
  schedule:
    - cron: "0 7 * * 1"  # weekly rebuild picks up base image and OS patches

permissions: {}

jobs:
  test:
    uses: alva-p/pipelines/.github/workflows/python-ci.yml@v1
    permissions:
      contents: read

  security:
    uses: alva-p/pipelines/.github/workflows/security.yml@v1
    permissions:
      contents: read
      security-events: write
    with:
      codeql-languages: actions,python

  image:
    needs: [test]
    uses: alva-p/pipelines/.github/workflows/docker-ci.yml@v1
    permissions:
      contents: read
      packages: write
```

Who calls what today:

| Repo | Calls |
|---|---|
| [homelab](https://github.com/alva-p/homelab) | bash-ci, security |
| [deals-watch](https://github.com/alva-p/deals-watch) | python-ci, security, docker-ci, dependabot-auto-merge |
| [yt-jam](https://github.com/alva-p/yt-jam) | node-ci, security, docker-ci, dependabot-auto-merge |
| [findings-crm](https://github.com/alva-p/findings-crm) | node-ci, security, docker-ci, dependabot-auto-merge |

## From image to running container

```
push to main ──► test ──► build once ──► Trivy ──► GHCR :sha-xxxxxxx + :main
                                                        │
                    homelab, every 5 min (image-deploy@ timer) ◄┘
                    pull :main → recreate → wait for healthcheck
                                     └─ unhealthy → put the previous image back, alert Discord
```

The homelab pulls; GitHub never reaches into it. No self-hosted runner, no SSH key or VPN key in CI.

## Rules these workflows follow

- **`permissions: {}` at the top, and each job asks only for what it uses.** Only `docker-ci` can write packages, only `security` can write code-scanning results.
- **Actions pinned to a full commit SHA** with the version as a comment; Dependabot bumps both together. Tools run as pinned container images (`trivy`, `gitleaks`, `hadolint`, `actionlint`) or pinned pip versions.
- **No secrets.** Pushing to GHCR uses the job's own `GITHUB_TOKEN`; checkouts don't keep credentials (`persist-credentials: false`).
- **Inputs never go straight into a shell line.** They are passed through `env:`, so a crafted input can't inject commands.
- **What is pushed is what was scanned.** The image is built once and tagged; nothing is rebuilt after Trivy.
- **Tested before callers use it.** [`ci.yml`](.github/workflows/ci.yml) runs actionlint and calls every reusable workflow against [`fixture/`](fixture), a tiny Python app, Node package and shell script.

## Versioning

Callers pin `@v1`. A change that could break a caller gets a new major tag; fixes move `v1`.
