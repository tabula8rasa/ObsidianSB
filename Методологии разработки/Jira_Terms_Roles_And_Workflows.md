---
title: Jira Terms, Roles, and Workflows
aliases:
  - Jira Terms and Workflow
tags:
  - jira
  - project-management
---

# Jira Terms, Roles, and Workflows

**Jira** tracks work according to the process a team chooses. Teams can use [[Agile_Software_Development|Scrum or Kanban]] or define their own workflow.

In Jira Cloud, you may see *Project* or *Space* for the group that contains the work and *Issue* or *Work item* for an individual item. In `DATA-842`, `DATA` is the project key and `842` is the item number. Use the full key in Git branch names, commits, pull requests, and team discussions.

## Choose a work item type

Suppose a report export leaves out the last row. If the export previously worked, file `DATA-842` as a **Bug**. If the team is adding export support for the first time, a **Story** can describe who needs it and why.

```text
Project / Space
└── Epic
    └── Story / Task / Bug
        └── Subtask
```

| Type | What it represents |
| --- | --- |
| Epic | A large feature that groups related work items. |
| Story | A requirement expressed from the user's perspective, including the value it delivers. |
| Task | Technical or organizational work required to deliver a result. |
| Bug | A defect in existing behavior. |
| Subtask | Part of a parent item that cannot exist independently. |
| Initiative | A business goal that spans multiple epics. |
| Spike | An investigation that reduces uncertainty and produces a finding, estimate, or prototype. |

Levels above Epic, such as Initiative, and the Spike type may require additional configuration.

## Describe the expected result

1. Give the **Summary** a concrete outcome. For `DATA-842`, use “Include the last row in exported reports.” A title like “Improve the system” leaves the result unclear.
2. Use the **Description** to explain the problem, why it matters, and what must change. Attach relevant designs or documents.
3. For a Story, express the user benefit in the form “As a *role*, I want *an action* so that *I gain a benefit*.”
4. Write **acceptance criteria** that a reviewer can verify for this item. Include important error cases and constraints. Leave implementation choices to the team.

For `DATA-842`, one acceptance criterion could be “When a report contains ten data rows, the export contains all ten rows in the same order.” The reviewer can check the result without knowing how the export works.

## Assign responsibility and plan the work

The **Reporter** raises the item, the **Assignee** is responsible for doing the work, and **Watchers** follow updates. These roles describe a person's relationship to a particular item.

| Planning question | Fields to check |
| --- | --- |
| How urgent is it, and when is it due? | **Priority** gives its relative importance. **Due Date** sets the deadline. |
| Which part of the product does it concern? | **Component** identifies the product area. **Labels** add searchable categories. |
| Which releases are involved? | **Affects Version** identifies a release with the defect. **Fix Version** identifies the release for the fix. |
| How large is the work? | **Story Points** express relative complexity, effort, and uncertainty. They have no fixed conversion to hours. |
| How much time did we expect and use? | **Original Estimate** records the initial estimate, **Remaining Estimate** tracks the time left, and **Time Spent** records actual work. |
| Which iteration includes the item? | **Sprint** identifies the iteration selected for the work. |

Use **Parent** to place an item in the hierarchy. Use a **Link** to describe a relationship between items, such as `blocks`, `is blocked by`, `duplicates`, or `relates to`.

## Move the item through the workflow

The **backlog** is an ordered queue of future work. A **board** displays items that match its filter. The same item can appear on several boards because each board shows a view of the underlying work.

| Board | How the team takes on work | How the team tracks it |
| --- | --- | --- |
| Scrum | Select items for a fixed-length sprint. | Use the Sprint Backlog, a burndown chart, and velocity. |
| Kanban | Pull items continuously as capacity becomes available. | Limit work in progress (WIP), the number of items underway at once. |

A **workflow** defines the allowed paths between statuses. A **transition** is one permitted move, such as sending `DATA-842` from `Testing` back to `In Progress`.

```text
Backlog → Ready → In Progress → Code Review → Testing → Done
                  ↑                           │
                  └──────── rework ───────────┘
```

1. Create the item with a clear outcome and acceptance criteria.
2. Clarify the details, estimate the work, and prioritize it in the backlog.
3. When work begins, assign the item and link any dependencies.
4. Implement the change, review the code, and test the result.
5. If the export still omits a row, return the item to development. Close it once it meets the team's completion criteria.

**Status** shows where the item is in the workflow. **Resolution** records why it was closed, for example `Done`, `Duplicate`, or `Won't Do`.

## Find work and automate follow-up

Use **Jira Query Language (JQL)** to search for items. A **filter** saves a query for reuse. A **dashboard** displays reports and widgets.

### Find unfinished items assigned to you

```jql
assignee = currentUser() AND statusCategory != Done
```

### Find unfinished bugs in DATA

```jql
project = DATA AND issuetype = Bug AND statusCategory != Done
```

This query includes `DATA-842` while it is a Bug outside the `Done` status category.

### List items in active sprints by descending priority

```jql
sprint IN openSprints() ORDER BY priority DESC
```

### Route critical bugs automatically

An automation rule follows the sequence `Trigger → Condition → Action`.

1. The **trigger** fires when someone creates a work item.
2. The **condition** checks that the item is a Bug with critical priority.
3. The **action** assigns the bug to the responsible person and sends a notification.
