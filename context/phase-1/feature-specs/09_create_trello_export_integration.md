# Feature Spec: Trello Export Integration

## Overview

Add a one-way Trello export integration that uses TaskForge sprint plan output to create Trello cards. This integration is intentionally minimal for the MVP: it should take generated sprint(s) from TaskForge and export each task as a Trello card in a selected board/list.

This is the easiest integration path because Trello's model is card-first and maps directly to TaskForge task items. It avoids complex issue/epic/state synchronization and focuses on a simple API-backed export flow.

---

## Why Trello is the easiest integration

- Trello data model is simple: boards → lists → cards
- TaskForge already generates sprint tasks that become natural card payloads
- Trello supports API key/token auth without OAuth complexity for MVP
- One-way export is sufficient for use cases where TaskForge generates work items for Trello
- No need to mirror Jira issue types, workflows, or sprint metadata for first version

---

## Goals

- Export generated sprint plan tasks to Trello as cards
- Support selecting a target Trello board and list
- Keep the integration simple and predictable
- Provide an API endpoint and a UI trigger for export
- Avoid bidirectional sync in the MVP

---

## Requirements

### Core requirements

- Add Trello configuration to `.env`
- Implement a Trello client service under `integrations/trello_service.py`
- Add a backend endpoint `POST /api/export-trello`
- Use the generated sprint JSON as the source of truth
- Create one Trello card per task in the selected list
- Return a summary of created cards and any failures

### Non-goals for MVP

- Two-way sync with Trello
- Webhook-based updates
- Full board/list discovery UI beyond basic selection
- Automatic card updates for later TaskForge changes

---

## Data mapping

| TaskForge Sprint Plan | Trello Equivalent |
|---|---|
| Sprint | Board or board/list grouping context |
| Task | Card |
| Task title | Card name |
| Task description + estimate + assignee | Card description |
| Parsed sprint stage / status | Target Trello list |
| Task labels / tags | Trello labels (optional, if mapped) |
| Assignee | Card members (optional, if mapping known) |
| Due date | Card due date |

### Recommended mapping for MVP

- Use a single target list in Trello for the export session
- Map TaskForge task title to `name`
- Build `desc` from task text, assigned employee, sprint name, and any notes
- Set `due` when a due date is available in the plan
- Optionally attach a static label like `TaskForge` to every exported card

---

## Trello auth and config

### Config values

Add these values to `.env`:

- `TRELLO_API_KEY`
- `TRELLO_API_TOKEN`
- `TRELLO_API_BASE_URL` (default: `https://api.trello.com/1`)

### Authentication flow

For MVP, use Trello API key + token.

- The user creates a Trello API key/token from Trello's developer settings
- Store the values in environment variables or local config
- Use them on every request to Trello endpoints as query params: `key` and `token`

---

## Service design

### `integrations/trello_service.py`

Implement:

- `TrelloService.__init__(self, api_key: str, api_token: str, base_url: str)`
- `get_boards(self) -> list[dict]` (optional)
- `get_lists(self, board_id: str) -> list[dict]` (optional)
- `create_card(self, list_id: str, name: str, desc: str, due: str | None = None, labels: list[str] | None = None, members: list[str] | None = None) -> dict`
- `export_sprint_to_trello(self, sprint_plan: dict, list_id: str) -> dict`

Keep the service focused on Trello API calls and error translation.

### Minimal service behavior

- Send `POST /cards` to Trello
- Use `key` and `token` query params
- Validate list ID existence by checking Trello response status
- Return created card IDs and URLs

---

## Backend endpoint

### `POST /api/export-trello`

Request model:

- `sprint_plan: dict` — full generated sprint JSON
- `trello_list_id: str` — target Trello list ID
- `trello_board_id: Optional[str]` — optional board ID for validation or UI convenience
- `card_prefix: Optional[str]` — optional prefix for exported card names
- `default_due_date: Optional[str]` — optional fallback due date

Process:

1. Validate `sprint_plan` is non-empty and contains tasks
2. Instantiate `TrelloService` with config values
3. For each sprint task, build Trello card payload
4. Call `create_card()` for each task
5. Collect successes and failures
6. Return a summary envelope with created card URLs and status counts

Response `data`:

```json
{
  "exported": 12,
  "failed": 0,
  "cards": [
    { "task_id": "t1", "card_id": "abc123", "url": "https://trello.com/c/..." }
  ]
}
```

Error behavior:

- `400` for missing Trello credentials or invalid payload
- `500` for Trello API failures or unexpected exceptions

---

## UI flow

### Streamlit / frontend

- Add an export button: `Export sprint to Trello`
- Collect `Trello API key`, `Trello API token`, `Board ID`, and `List ID` from the user
- Call `/api/export-trello` with the generated sprint JSON and selected list ID
- Display export results and links to created Trello cards

### UI tips

- Provide a helper link to Trello board/list discovery docs
- If board/list lookup UI is too heavy, allow users to enter IDs manually
- Show a preview of the first 1-2 card payloads before export

---

## Example export payload

For each task in the sprint plan, create a card payload like:

```json
{
  "name": "Implement login page",
  "desc": "Assigned to: @sarah\nSprint: Sprint 1\nPriority: High\n\nDetails:\n- Build form\n- Validate email\n- Connect to backend",
  "idList": "<trello_list_id>",
  "due": "2026-05-20T18:00:00.000Z",
  "idLabels": [],
  "idMembers": []
}
```

If the sprint plan has no due date, omit `due`.

---

## Implementation checklist

- [ ] Add Trello config values to `app/config.py`
- [ ] Create `integrations/trello_service.py`
- [ ] Add `POST /api/export-trello` in `app/main.py`
- [ ] Add request/response models for Trello export
- [ ] Add Streamlit UI controls for Trello board/list and export action
- [ ] Add logging around export requests and Trello responses
- [ ] Document Trello setup in README or user help text

---

## Notes

- Keep the first release one-way export only; this is the easiest path and avoids sync complexity.
- Use Trello as the target because its card/list model maps directly to TaskForge sprint tasks.
- If needed later, add list selection per sprint stage or task status as a second phase.
- For MVP, do not create Trello checklists or attachments; add them in future iterations.
