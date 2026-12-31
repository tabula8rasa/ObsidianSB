---
title: "Spec-Driven Development with OpenSpec"
aliases:
  - "OpenSpec — Spec-Driven Development"
  - "OpenSpec SDD"
tags:
  - development
  - sdd
  - openspec
  - codex
---

# Spec-Driven Development with OpenSpec

**OpenSpec** supports spec-driven development (SDD). The team defines requirements, architecture, and tasks before AI agents implement the feature, then verifies the result against the specification.

A **change** tracks one complete feature from proposal to verification and archiving. For example, if two developers work on independent components of the same feature, both can work from the same change. Git records the history of their code.

## What belongs in a change?

Each change under `openspec/changes/` contains four kinds of documents. Review them together before implementation.

| Question | File | What to check |
| --- | --- | --- |
| Why make this change? | `proposal.md` | The problem and the scope of the proposed change |
| What must the system do? | `specs/*/spec.md` | Functional requirements expressed with `SHALL` and scenarios that make each requirement testable |
| How will the feature work? | `design.md` | Architecture and technical decisions |
| What work remains? | `tasks.md` | Implementation tasks and their completion status |

The specifications in a change describe proposed behavior. **`openspec/specs/` holds the current approved requirements** for the system. When you archive a verified change, make sure the main specifications reflect its requirements.

## Set up OpenSpec for Codex

With npm available, install OpenSpec globally and initialize the integration from the project root.

```bash
npm install -g @fission-ai/openspec@latest
openspec init --tools codex
```

Use these project files to find the context and instructions agents need.

| Path | Purpose |
| --- | --- |
| `docs/` | Original project documentation |
| `openspec/config.yaml` | Project context and rules for OpenSpec |
| `.agents/skills/` | OpenSpec skills for AI agents |
| `AGENTS.md` | General instructions for Codex |

Use `openspec config profile` to choose the available skills and `openspec update` to refresh integrations and skills.

## Take a change from proposal to archive

### 1. Specify and review the feature

1. Use `$openspec-explore` to investigate the problem, requirements, architecture, and possible solutions.
2. Use `$openspec-propose` to create the change and its four documents.
3. Review the specifications and tasks. Use `$openspec-update-change` to revise the documents as needed.

Replace `<name>` with the change name in each command. Check the status and validate the specifications in strict mode.

```bash
openspec status --change <name>
openspec validate <name> --strict
```

**Wait for agreement on the specifications before starting implementation.**

### 2. Implement the tasks

Get the implementation instructions for the change.

```bash
openspec instructions apply --change <name>
```

Use `$openspec-apply-change` to work through the tasks and write the code. If a requirement changes during implementation, update the OpenSpec documents as well as the code.

### 3. Verify and archive the change

1. Review the code, run the tests, and compare the results with the specified scenarios. The optional `$openspec-verify-change` skill can help check the implementation.
2. Mark each task complete only after verifying its result.
3. Once implementation and verification are complete, synchronize the requirements with `openspec/specs/` and archive the change. The skills for these operations are `$openspec-sync-specs` and `$openspec-archive-change`.

## How Codex agents share one change

OpenSpec defines what to build. Codex organizes who does the work and in what order. Define agent roles in `.codex/agents/*.toml` and record the handoff rules and step sequence in `AGENTS.md` or a dedicated orchestration skill.

For the feature with two independent components, the agents can follow this sequence.

```text
Master → Developers (in parallel) → Tester → Reviewer → Master
```

| Role | Responsibility |
| --- | --- |
| Master | Assign tasks, coordinate the agents, and collect the results. |
| Developers | Implement independent components in parallel. |
| Tester | Run automated tests, including integration tests for the combined feature. |
| Reviewer | Independently assess code quality and check the implementation against the specifications. |

Both developers can finish their code before the integration tests run. The change is ready to archive only once the team has verified the complete feature.

## Documentation

[OpenSpec documentation](https://openspec.dev)
