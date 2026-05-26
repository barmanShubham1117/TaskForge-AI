# UI Context

## Theme

Dark-only UI with a modern material-inspired design.

Focus:
- Clean sections
- Minimal clutter
- Developer-friendly interface

---

## Colors

| Role            | CSS Variable       | Value    |
|-----------------|------------------|----------|
| Page background | --bg-base        | #0f172a |
| Surface         | --bg-surface     | #1e293b |
| Primary text    | --text-primary   | #e2e8f0 |
| Muted text      | --text-muted     | #94a3b8 |
| Primary accent  | --accent-primary | #38bdf8 |
| Border          | --border-default | #334155 |
| Error           | --state-error    | #ef4444 |
| Success         | --state-success  | #22c55e |

---

## Typography

| Role      | Font        | Variable      |
|----------|------------|--------------|
| UI text  | Inter       | --font-sans  |
| Code     | JetBrains Mono | --font-mono |

---

## Layout Patterns

- Input panel (left/top)
- Output panel (right/bottom)
- JSON viewer section
- Export button (primary CTA)

---

## Components

- Text area (transcript input)
- Button (Generate Sprint Plan)
- JSON display block
- Export buttons

---

## UX Rules

- Always show loading state during AI calls
- Show raw JSON output (no hiding)
- Allow copy/export easily