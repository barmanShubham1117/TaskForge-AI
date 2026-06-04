# TaskForge AI — Phase 2

# Task 2: Workspace UI Foundation (Frontend-Only)

Version: 1.0

Priority: Critical

Dependencies:

* Task 1: WorkspaceState contracts
* React
* Vite
* TypeScript
* TailwindCSS
* shadcn/ui

---

# Objective

Build the complete TaskForge AI workspace experience using mock data only.

This task focuses entirely on:

* Layout
* Navigation
* Workspace experience
* Component hierarchy
* Mock-data rendering
* Dark-mode design system

No backend integration should occur during Task - 2.

---

# Critical Rule

DO NOT CONNECT TO BACKEND.

DO NOT IMPLEMENT:

* API calls
* SSE
* FastAPI integration
* Real data fetching
* Trello export

Everything must be rendered from mock data.

---

# Product Experience Goal

The interface should feel like:

* ChatGPT
* Linear
* Cursor
* AI Mission Control

The interface should NOT feel like:

* Admin Dashboard
* Jira Clone
* Trello Clone
* Generic CRUD Application

---

# Design Direction

Primary Inspiration:

ChatGPT conversation flow

Characteristics:

* Spacious layout
* Large center focus
* Minimal distractions
* Dark mode only
* High information density
* AI-first experience

The user should immediately understand:

"An AI is helping me plan software delivery."

---

# Layout Architecture

Application Layout:

```txt
┌──────────────────────────────────────────────────────────────────┐
│                          TOP BAR                                │
├──────────────┬───────────────────────────────┬───────────────────┤
│              │                               │                   │
│              │                               │                   │
│              │                               │                   │
│ LEFT PANEL   │      MAIN WORKSPACE           │   RIGHT PANEL     │
│              │                               │                   │
│              │                               │                   │
│              │                               │                   │
├──────────────┴───────────────────────────────┴───────────────────┤
│                STICKY FOLLOW-UP INPUT BAR                        │
└──────────────────────────────────────────────────────────────────┘
```

---

# Deliverable 1

# Global Layout Shell

Create:

```txt
src/layouts/
```

Files:

```txt
AppShell.tsx

TopBar.tsx

LeftSidebar.tsx

RightSidebar.tsx

WorkspaceContainer.tsx
```

---

# Deliverable 2

# Top Bar

Height:

```txt
64px
```

Structure:

```txt
[ Logo ]        [ Project Status ]        [ Export ]
```

---

## Left Section

Display:

```txt
TaskForge AI
```

With:

```txt
Bot icon
```

using Lucide.

---

## Center Section

Project Status Pill

Example:

```txt
Planning Ready
```

Future versions will become dynamic.

Currently use mock state.

---

## Right Section

Export Button

Use:

```txt
Download icon
```

from Lucide.

Button should be disabled.

Tooltip:

```txt
Available in Phase 2 Task 6
```

---

# Deliverable 3

# Left Sidebar

Width:

```txt
280px
```

Behavior:

* Fixed
* Scrollable
* ChatGPT-inspired

---

## Header

Button:

```txt
+ New Plan
```

Full width.

Primary CTA.

---

## Recent Plans

Create mock list.

Example:

```txt
E-Commerce Platform

AI Resume Builder

Customer Portal

TaskForge Phase 2

Healthcare Dashboard
```

---

## Plan Item

Displays:

* Name
* Timestamp

Hover state required.

Selected state required.

---

# Deliverable 4

# Main Workspace

This is the most important area.

Create:

```txt
src/panels/workspace/
```

---

## Structure

```txt
Transcript Input

Generate Button

AI Reasoning

Conversation Messages

Sprint Boards

Sticky Follow-Up Input
```

---

# Section 1

# Transcript Input

Large textarea.

Height:

```txt
250px minimum
```

Placeholder:

```txt
Paste meeting transcript, project requirements, or sprint planning notes...
```

---

## Generate Button

Position:

Below textarea.

State:

Mock only.

No API action.

When clicked:

Render mock planning workflow.

---

# Section 2

# AI Reasoning Visibility

This section simulates AI activity.

Create:

```txt
ReasoningTimeline.tsx
```

Display mock events.

Example:

```txt
✓ Transcript analyzed

✓ Requirements extracted

✓ Sprint structure generated

✓ Employee profiles retrieved

✓ Assignments completed

✓ Evaluation completed
```

---

## UI Style

Should resemble:

ChatGPT thinking process

Use:

* Icons
* Timestamps
* Subtle animations

Do not use chain-of-thought.

---

# Section 3

# Conversation Thread

Create:

```txt
ConversationThread.tsx
```

Purpose:

Display follow-up planning interactions.

---

## Message Types

User Message

AI Message

Operation Message

---

### User Message

Right aligned.

---

### AI Message

Left aligned.

Contains:

* Summary
* Recommendation
* Planning explanation

---

### Operation Message

Centered.

Example:

```txt
Task moved to Sprint 2
```

Use muted styling.

---

# Section 4

# Sprint Planning Boards

Most important visual component.

Create:

```txt
SprintBoard.tsx

TaskCard.tsx
```

---

## Layout

Horizontal scrolling.

Example:

```txt
Sprint 1

Sprint 2

Sprint 3
```

Each sprint is a vertical column.

---

## Sprint Card

Displays:

```txt
Sprint Name

Goal

Start Date

End Date
```

---

## Task Cards

Display:

```txt
Title

Assignee

Priority

Story Points

Confidence
```

---

## Task Card Style

Should resemble:

Linear Issue Card

Not Trello Card.

Compact.

Modern.

Dark theme.

---

## Priority Colors

Use badges.

```txt
High

Medium

Low
```

---

## Confidence

Show:

```txt
82%
```

with progress indicator.

Mock value only.

---

# Section 5

# Sticky Follow-Up Input

ChatGPT-inspired.

Position:

Bottom center.

Sticky.

Always visible.

---

## Structure

```txt
[ Input Field ] [ Send ]
```

Placeholder:

```txt
Ask TaskForge to modify the plan...
```

Examples:

```txt
Move API tasks to Sprint 2

Reassign frontend tasks

Split authentication feature
```

No functionality.

UI only.

---

# Deliverable 5

# Right Intelligence Panel

Width:

```txt
320px
```

Fixed.

Non-scroll with page.

Internal widgets scroll independently.

---

# Widget 1

# Planning Confidence

Create:

```txt
ConfidenceWidget.tsx
```

Displays:

```txt
Overall Planning Confidence

85%
```

Use radial progress.

Mock value.

---

# Widget 2

# Evaluation Metrics

Create:

```txt
EvaluationWidget.tsx
```

Display:

```txt
Context Relevance

Assignment Confidence

Retrieval Precision

Sprint Balance

Workload Distribution
```

Progress bars.

Mock values.

---

# Widget 3

# Intelligent Warnings

Create:

```txt
WarningsWidget.tsx
```

Display mock warnings.

Examples:

```txt
Sprint overload detected

Low confidence assignment

Resource imbalance
```

Severity badges:

```txt
INFO

WARNING

CRITICAL
```

---

# Widget 4

# Workspace Statistics

Display:

```txt
Total Tasks

Employees Assigned

Sprint Count

Dependencies
```

---

# Deliverable 6

# Mock Data Layer

Create:

```txt
src/mocks/
```

Files:

```txt
workspace.mock.ts

reasoning.mock.ts

conversation.mock.ts

plans.mock.ts
```

---

# Requirements

Mock workspace should contain:

```txt
3 sprints

15+ tasks

3 employees

multiple warnings

evaluation metrics

reasoning events
```

Data must conform to Task 1 contracts.

---

# Deliverable 7

# Component Structure

Create:

```txt
src/components/
```

Structure:

```txt
components/

  common/

  workspace/

  conversation/

  reasoning/

  metrics/

  warnings/

  planning/
```

---

# Deliverable 8

# Design System

Create:

```txt
src/styles/
```

---

## Theme Rules

Dark Mode Only

Background:

```txt
Near-black
```

Panels:

```txt
Slightly lighter than background
```

Borders:

```txt
Subtle
```

Avoid:

```txt
Bright colors

Gradient-heavy design

Glassmorphism
```

---

## Typography

Use existing shadcn defaults.

Hierarchy:

```txt
Heading

Subheading

Body

Caption
```

---

# Deliverable 9

# Responsive Behavior

Desktop First.

Supported:

```txt
1440+

1280+

1024+
```

---

## Below 1024px

Collapse:

Right Sidebar

into drawer.

---

## Below 768px

Collapse:

Left Sidebar

into drawer.

---

# Deliverable 10

# Animation Guidelines

Use:

```txt
Framer Motion
```

Allowed:

* Fade
* Slide
* Expand
* Progress animation

Avoid:

* Excessive motion
* Bouncing
* Floating elements

The UI should feel professional.

---

# Acceptance Criteria

Task 2 is complete when:

✓ Entire workspace renders from mock data

✓ ChatGPT-inspired layout is functional

✓ Sprint boards render correctly

✓ Reasoning timeline renders

✓ Metrics render

✓ Warnings render

✓ Follow-up input is visible

✓ Responsive layout works

✓ Dark theme is complete

✓ No backend integration exists

✓ No SSE implementation exists

✓ No placeholder UI remains

---

# Non-Goals

Do NOT implement:

* API integration
* FastAPI calls
* SSE connections
* Real-time updates
* Trello export
* Workspace operations
* Generate-plan workflow
* Editing functionality
* Authentication

This task is exclusively focused on building a production-quality frontend workspace using mock data.
