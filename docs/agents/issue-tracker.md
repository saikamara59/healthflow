# Issue tracker: Linear

Issues and specs for this repo live in Linear, team **HealthFlow** (key `HF`, issues are `HF-<n>`). Use the Linear MCP tools (`mcp__linear__*` or the Linear connector; load them with ToolSearch if deferred), not `gh issue`.

`OVE-` issues belong to the Overturn/Tavern team. Never file HealthFlow work there; older HealthFlow tickets may still link to `OVE-` ids from before the move.

## Projects

Put every new issue in one of these projects (and milestone, where the project has them):

- **HealthFlow Production Layer**: environments, releases, security, compliance, launch. Milestones: `1. Security fixes`, `2. Database and releases`, `3. Your tasks: legal, vendors, accounts`, `4. Launch steps`, `5. Offboarding`.
- **Approvals and Ask HealthFlow**: the Approvals gate and the Ask HealthFlow assistant (epic HF-33).
- **HealthFlow Broker Workspace**: the Broker-facing workspace, its bugs, and test flakes.

If none fits, ask before creating a new project.

## Conventions

- **Create an issue**: `save_issue` with `team: "HealthFlow"`, `project`, optional `milestone`, `labels`, `priority`. Search with `list_issues` (`query`) first so you don't make a duplicate.
- **Read an issue**: `get_issue` (add `includeRelations: true` for blocking links), plus `list_comments` for the discussion.
- **List issues**: `list_issues` with `team: "HealthFlow"` and `label`, `state`, `project` or `parentId` filters. Page with `cursor` while `hasNextPage` is true.
- **Comment**: `save_comment` on the issue.
- **Apply / remove labels**: `save_issue` with `addLabels` / `removeLabels`. Don't pass `labels`, which replaces the whole set.
- **Blocking**: native relations, `save_issue` with `blockedBy` / `blocks` (append-only; `removeBlockedBy` to undo). Never write "Blocked by" as text.
- **Close**: set state **Done**; **Canceled** for `wontfix`. Add a comment saying why when closing without a merged PR.
- **Ticket body**: a short context paragraph naming the files involved, then a **Done when** list of checkable outcomes. Cite the spec section and ADR where one applies.

## GitHub issues

Anything found but not fixed right away also gets a GitHub issue on `saikamara59/healthflow` (`gh issue create`). Link the two both ways: the GitHub issue's URL as a link on the Linear issue, and the `HF-<n>` id in the GitHub issue body.

## Pull requests as a triage surface

**PRs as a request surface: no.** _(Set to `yes` if this repo treats external PRs as feature requests; `/triage` reads this flag.)_

## When a skill says "publish to the issue tracker"

For one ticket, create a Linear issue in the right project. For multi-ticket work, search for an existing project or epic that covers the plan first. Then create one issue per ticket in dependency order, under that project (or a parent epic issue), with native blocking relations.

## When a skill says "fetch the relevant ticket"

`get_issue` with the `HF-<n>` id, then `list_comments`.

## Wayfinding operations

Used by `/wayfinder`. The **map** is a parent issue and its **child** issues are the tickets.

- **Map**: one issue labelled `wayfinder:map` (create the label on first use), holding the Notes / Decisions-so-far / Fog body.
- **Child ticket**: a sub-issue of the map (`save_issue` with `parentId: <map>`), labelled `wayfinder:<type>` (`research` / `prototype` / `grilling` / `task`).
- **Blocking**: native `blockedBy` relations. A ticket is unblocked when every blocker is Done or Canceled.
- **Frontier query**: `list_issues` with `parentId: <map>` and an open state; drop any with an open blocker (`get_issue` with `includeRelations`) or an assignee. The first in map order wins.
- **Claim**: `save_issue` with `assignee: "me"`, as the session's first write.
- **Resolve**: comment the answer, set state Done, then append a gist plus link to the map's Decisions-so-far (`save_issue` with `patch`).
