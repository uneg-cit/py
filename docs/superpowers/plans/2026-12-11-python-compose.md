# Python Compose Template Implementation Plan

> **For agentic workers:** Use executing-plans or subagent-driven-development.

**Goal:** Provide a local Debian Python template for APIs and scripts with persistent logs.

**Architecture:** Build an independent non-root base by Python version. Extend it per service in `compose.yaml`; mount code and logging config read-only and only the service's logs read-write.

**Tech stack:** Official Python Debian slim images, Docker Compose, Bash and Python stdlib logging.

**Spec:** Agreed in chat: mirror PHP-FPM locally, use `compose.yaml` and `data/logs`, and do not deploy remotely.

## Review focus

- Setup reruns preserve logs, reject symlinks and reject group 0.
- Rendered Compose preserves isolation and does not expose the API externally by default.
- The examples write to independent logs; the API uses one file-writing process to avoid rotation races.
- Python 3.11, 3.12 and 3.14 resolve as base tags; build drivers must see the selected base.
- Using an arbitrary host group for bind mounts must not require changing the image UID.

## Tasks

- [x] Write and run failing setup and resolved-Compose contract tests.
- [x] Implement `python.Dockerfile`, `compose.yaml`, `setup.sh`, `data/logging.json` and demo workloads.
- [x] Add usage and production migration notes to `README.md`.
- [x] Run tests, verify Docker builds and smoke-test the local examples; request independent review.

All four tests passed. Built and ran the three base versions; ran the API and script on 3.12 and verified the output, separate logs, and runtime hardening. The independent review led to quickstart fixes and documented retained-log permissions, verified with a host-created log fixture. Deferred: broader automated coverage for version fallback and root-run CI.
