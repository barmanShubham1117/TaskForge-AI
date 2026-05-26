# UI Context — Phase 2

# Theme

TaskForge AI Phase 2 uses a dark-only visual system.

The design language should feel like:
- an AI mission control center,
- a technical planning workspace,
- and a modern engineering operations dashboard.

The UI should prioritize:
- clarity,
- focus,
- workflow visibility,
- and perceived intelligence.

The system should visually communicate:
- planning progression,
- evaluation confidence,
- warnings,
- reasoning workflows,
- and operational control.

The interface must NOT feel like:
- a chatbot,
- a generic dashboard,
- or a form-based CRUD application.

The visual experience should emphasize:
- layered surfaces,
- subtle depth,
- progressive workflows,
- and interactive feedback.

---

# Design Principles

## 1. Workspace-First UI

The application should behave like:
- an interactive planning workspace,
- not a chat interface.

The user should always see:
- the sprint plan,
- reasoning state,
- and evaluation state simultaneously.

---

## 2. Visible Intelligence

The UI should continuously communicate:
- what the AI is doing,
- what it evaluated,
- what risks exist,
- and why decisions were made.

Reasoning visibility is a core UX feature.

---

## 3. Progressive Interaction

Avoid overwhelming the user.

Reveal:
- reasoning,
- warnings,
- evaluations,
- and advanced controls progressively.

---

## 4. Low Cognitive Noise

Avoid:
- excessive colors,
- oversized shadows,
- animation overload,
- cluttered data grids,
- and dense unreadable panels.

The UI should remain:
- calm,
- readable,
- and workflow-oriented.

---

# Colors

All colors must use CSS custom properties.

Do NOT hardcode hex values inside components.

| Role | CSS Variable | Value |
|---|---|---|
| Page Background | `--bg-base` | `#09090B` |
| Surface Background | `--bg-surface` | `#111114` |
| Elevated Surface | `--bg-elevated` | `#18181B` |
| Card Background | `--bg-card` | `#1E1E24` |
| Primary Text | `--text-primary` | `#F4F4F5` |
| Secondary Text | `--text-secondary` | `#A1A1AA` |
| Muted Text | `--text-muted` | `#71717A` |
| Primary Accent | `--accent-primary` | `#7C3AED` |
| Accent Hover | `--accent-hover` | `#8B5CF6` |
| Secondary Accent | `--accent-secondary` | `#06B6D4` |
| Border Default | `--border-default` | `#27272A` |
| Border Strong | `--border-strong` | `#3F3F46` |
| Success State | `--state-success` | `#10B981` |
| Warning State | `--state-warning` | `#F59E0B` |
| Error State | `--state-error` | `#EF4444` |
| Info State | `--state-info` | `#3B82F6` |

---

# Typography

| Role | Font | Variable |
|---|---|---|
| Primary UI Font | Geist Sans | `--font-sans` |
| Monospace / Code | Geist Mono | `--font-mono` |

---

# Typography Rules

- Use medium font weights for primary actions
- Use muted typography for secondary metadata
- Avoid large typography blocks
- Prioritize compact readability
- Keep evaluation dashboards visually lightweight
- Use monospace only for:
  - code,
  - confidence values,
  - IDs,
  - and structured metadata

---

# Border Radius

| Context | Class |
|---|---|
| Small UI Elements | `rounded-md` |
| Cards / Panels | `rounded-xl` |
| Modals / Drawers | `rounded-2xl` |
| Floating Overlays | `rounded-2xl` |

---

# Shadows & Elevation

Use soft layered shadows.

Avoid:
- heavy glow effects,
- neon shadows,
- and strong drop shadows.

Preferred:
- subtle separation,
- layered surfaces,
- and elevation through contrast.

---

# Component Library

Use:
- shadcn/ui
- TailwindCSS
- Radix primitives

Components should live inside:

```txt
/frontend/components/ui
```

Always prefer:
- extending existing components,
- composition,
- and reusable variants

instead of building custom primitives repeatedly.

Use CLI-generated components where possible.

---

# Layout Patterns

# Main Workspace Layout

The default layout is a:
- full-height,
- multi-panel,
- workspace-oriented interface.

Recommended structure:

```txt
┌────────────────────────────────────────────┐
│ Top Navigation / Project Context           │
├─────────────┬────────────────┬────────────┤
│ Left Panel  │ Main Workspace │ Right Panel│
│             │                │            │
│ Transcript  │ Sprint Canvas  │ Reasoning  │
│ Chat/Edit   │ Tasks/Sprints  │ Evaluation │
│ Controls    │                │ Warnings   │
└─────────────┴────────────────┴────────────┘
```

---

# Left Sidebar

Purpose:
- transcript input,
- conversational editing,
- voice controls,
- workflow actions.

Rules:
- fixed width
- scrollable independently
- muted visual hierarchy

Recommended width:
```txt
320px–360px
```

---

# Main Workspace Canvas

Purpose:
- sprint visualization,
- task organization,
- assignment display,
- and operational editing.

Rules:
- largest layout priority
- responsive grid support
- smooth drag interaction
- persistent visibility

---

# Right Sidebar

Purpose:
- reasoning visibility,
- evaluation dashboards,
- warnings,
- repair actions,
- and confidence scoring.

Rules:
- collapsible
- independently scrollable
- compact information density

Recommended width:
```txt
320px–380px
```

---

# Top Navigation

Purpose:
- project context,
- export controls,
- workspace actions,
- and session metadata.

Rules:
- sticky positioning
- subtle border separator
- compact vertical height

Avoid oversized navigation bars.

---

# Cards & Panels

All cards should:
- use layered surfaces,
- maintain consistent spacing,
- and remain visually lightweight.

Avoid:
- deeply nested cards,
- excessive outlines,
- and dense table-heavy layouts.

Preferred:
- modular information blocks,
- expandable sections,
- progressive disclosure.

---

# Sprint Cards

Sprint cards should visually display:
- sprint objective,
- assigned tasks,
- story point load,
- confidence score,
- warning indicators,
- and dependency status.

Sprint cards should support:
- drag operations,
- inline actions,
- and conversational edits.

---

# Task Cards

Task cards should contain:
- title
- assignee
- story points
- priority
- confidence level
- dependency indicators

Task cards should support:
- hover actions,
- reassignment,
- and operation previews.

---

# Reasoning Panels

Reasoning panels should show:
- planning progress,
- assignment rationale,
- retrieval explanations,
- and repair summaries.

The UI must NOT expose:
- raw prompts,
- chain-of-thought,
- hidden reasoning traces.

Use:
- summarized reasoning artifacts,
- workflow timelines,
- and structured explanation cards.

---

# Evaluation Dashboard

Evaluation should feel:
- lightweight,
- visual,
- and operational.

Preferred:
- confidence bars,
- segmented indicators,
- compact metric cards,
- validation checklists.

Avoid:
- academic metric dashboards,
- giant tables,
- and excessive numerical overload.

---

# Warning System UI

Warnings should:
- remain visible,
- but not visually overwhelming.

Warning severity levels:
- info
- warning
- critical

Use:
- subtle color indicators,
- icons,
- and expandable details.

Avoid:
- modal spam,
- blocking warnings,
- and alert overload.

---

# Streaming & Loading States

Streaming updates are critical to perceived intelligence.

Use streaming for:
- reasoning visibility,
- planning progression,
- export progress,
- evaluation refreshes,
- and repair workflows.

Preferred loading behavior:
- progressive updates,
- skeleton loaders,
- subtle shimmer states,
- workflow step transitions.

Avoid:
- blocking spinners,
- long static loading screens,
- and flashing layout shifts.

---

# Motion & Animation

Animation should communicate:
- progression,
- state change,
- and intelligence.

Preferred:
- fade transitions,
- panel expansion,
- smooth state updates,
- progressive streaming reveals.

Avoid:
- excessive motion,
- bounce animations,
- and distracting effects.

Animation speed should remain:
- fast,
- subtle,
- and responsive.

---

# Conversational Editing UI

Conversational editing should feel:
- contextual,
- lightweight,
- and workspace-integrated.

Avoid:
- fullscreen chat interfaces,
- giant chat windows,
- and chatbot-centric layouts.

Editing should appear as:
- operational commands,
- inline workspace actions,
- and contextual planning modifications.

---

# Voice Interaction UI

Voice editing should:
- remain optional,
- lightweight,
- and non-intrusive.

Use:
- compact microphone controls,
- waveform feedback,
- and subtle listening indicators.

Avoid:
- full voice assistant experiences,
- assistant avatars,
- or persistent microphone states.

---

# Export UI

Export workflows should feel:
- reliable,
- observable,
- and production-oriented.

Show:
- export progress,
- Trello board creation,
- list creation,
- card creation,
- and completion states.

Use progressive export visualization.

---

# Empty States

Empty states should guide users clearly.

Examples:
- upload transcript
- add employees
- begin sprint generation
- no warnings detected
- no evaluation issues found

Avoid generic placeholder messaging.

---

# Icons

Use:
- Lucide React

Rules:
- stroke-based icons only
- consistent stroke widths
- avoid filled icon systems

Recommended sizes:
- inline icons → `h-4 w-4`
- action buttons → `h-5 w-5`
- major workflow icons → `h-6 w-6`

---

# Responsive Design Rules

The application should remain usable on:
- laptops,
- desktops,
- and large tablets.

Mobile-first optimization is NOT required for Phase 2.

On smaller screens:
- sidebars may collapse,
- reasoning panels may become drawers,
- workspace remains primary.

---

# Accessibility Rules

- Maintain proper contrast ratios
- Use keyboard-focus states
- Ensure readable font sizes
- Avoid relying only on color for meaning
- Provide labels for interactive controls
- Keep animations accessibility-friendly

---

# UX Priorities

The UI should optimize for:

1. Planning clarity
2. Visible intelligence
3. Workflow transparency
4. Interactive control
5. Confidence visibility
6. Low cognitive overload
7. Smooth editing experience
8. Professional technical aesthetic

---

# Non-Negotiable UI Invariants

1. The UI must feel like a planning workspace, not a chatbot
2. Sprint visibility remains the primary focus
3. Reasoning visibility must remain structured and summarized
4. Evaluation and warnings must remain visible during editing
5. The main workspace canvas always has layout priority
6. Frontend must not contain orchestration logic
7. Streaming updates should improve perceived intelligence
8. Dark mode remains the only supported theme
9. The interface must remain performant on free-tier deployments
10. The system must remain visually maintainable for a solo developer