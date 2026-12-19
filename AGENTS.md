# ERR AI Business — engineering and runtime skills

## Scope and provenance
Original project-specific adaptations, not installations of upstream third-party packages. Based on the owner's existing studio audit (2026-12-18) and the engineering workflow at https://github.com/mattpocock/skills. Napkin-inspired error memory: https://github.com/blader/napkin. No upstream text is copied, no new runtime packages, no secrets. Do not copy the existing studio's files or configuration wholesale.

## Engineering skill routing
- Requirements / grill-with-docs: define scope, acceptance tests, data boundaries and explicit human approval before implementation.
- Architecture / improve-codebase-architecture: prefer small interfaces; preserve tenant isolation and transaction boundaries.
- TDD: reproduce failure, write regression test, fix, rerun.
- Diagnosing bugs: record reproducible input, observed behavior, cause and regression; never log tokens or customer data.
- Code review: review functionality and authorization separately.
- Verification before completion: distinguish local, mocked, deployed and live integration evidence.
- Handoff: record changed files, commands, results, blockers and next action.
- Napkin-style learning: keep sanitized recurring failure lessons in docs, never credentials or customer information.
- Frontend design: mobile-first, accessible controls and truthful task status.
- Writing for agents: bounded inputs, explicit output checks, no unapproved external actions.

## Runtime
The existing catalog, report, inventory, marketing and quality modules remain unchanged in authority. The new operations workflow sequentially invokes report, inventory and quality using the authenticated owner's existing server-side scope; no external model calls, no account edits, no automatic payments or publishing. A failed stage fails the task. This is deterministic automation, not independent LLM agents.
Test: python -m unittest -v test_business_skills
Full application regression: python test.py (if present in the checkout).

## Deployment gate
This branch is for review. Do not redeploy the production service until persistent storage and backup/restore are verified; a free ephemeral disk can lose records. FreeLLMAPI, messaging APIs, and external agents remain blocked until valid runtime credentials, model terms, privacy controls and live verification are available. Never expose secrets in git or chats. No unsupervised installation from unknown archives.
