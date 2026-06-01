# TaskForge AI — Phase 2

# Task 3: Clarification Engine (Frontend-Only)

Version: 1.0

Priority: Critical

Dependencies:

* Task 1 Contracts
* Task 2 Workspace UI
* React
* TypeScript
* TailwindCSS
* shadcn/ui

---

# Objective

Build the Clarification Engine experience that sits between:

```txt
Transcript Input
        ↓
Clarification Engine
        ↓
Sprint Planning
```

The Clarification Engine is responsible for identifying missing planning information and collecting answers before sprint generation begins.

This task implements:

* Clarification UI
* Clarification workflow
* Mock reasoning
* Mock question generation
* Conversation experience

No backend integration.

No LLM integration.

No actual transcript analysis.

Use deterministic mock behavior only.

---

# Product Goal

The user should feel:

```txt
The AI is analyzing my requirements
before creating a plan.
```

Instead of:

```txt
Paste transcript
↓
Instant sprint plan
```

The product should feel intelligent.

---

# Critical Rules

DO NOT IMPLEMENT:

* Backend APIs
* FastAPI integration
* LLM calls
* Groq
* Ollama
* SSE

Use mock responses.

Use mock reasoning.

---

# Clarification Workflow

Workflow:

```txt
Transcript Submitted
        ↓
AI Analysis Animation
        ↓
Clarification Questions Generated
        ↓
User Answers Questions
        ↓
AI Summary Generated
        ↓
Ready For Sprint Planning
```

---

# Clarification Rules

The system should never ask more than:

```txt
3 Questions
```

Maximum.

Questions must feel:

* Important
* High-value
* Planning-related

Avoid trivial questions.

---

# Supported Clarification Categories

Create enum:

```ts
export type ClarificationCategory =
  | "timeline"
  | "tech_stack"
  | "priority"
  | "scope";
```

---

# Mock Clarification Questions

Create:

```txt
src/mocks/clarification.mock.ts
```

Examples:

```txt
What is the expected project timeline?

Which technology stack should be preferred?

Which features are highest priority?

How many developers are available?

Are there fixed release deadlines?
```

---

# Deliverable 1

# Clarification State

Create:

```txt
src/types/clarification.ts
```

Model:

```ts
interface ClarificationQuestion {
  id: string;

  category: ClarificationCategory;

  question: string;

  answer?: string;

  required: boolean;
}
```

---

## Clarification Session

```ts
interface ClarificationSession {
  transcript: string;

  questions: ClarificationQuestion[];

  completed: boolean;

  summary?: string;
}
```

---

# Deliverable 2

# Clarification Workspace Components

Create:

```txt
src/components/clarification/
```

Files:

```txt
ClarificationPanel.tsx

ClarificationQuestion.tsx

ClarificationAnswer.tsx

ClarificationSummary.tsx

ClarificationProgress.tsx
```

---

# Deliverable 3

# Analysis Phase

After Generate button click:

Do NOT generate sprint boards.

Instead:

Show:

```txt
Analyzing transcript...
```

Mock animation:

```txt
Reading requirements...

Detecting project details...

Checking planning gaps...

Generating clarification questions...
```

Duration:

```txt
2-3 seconds
```

Use Framer Motion.

---

# Deliverable 4

# Clarification Question UI

Display questions one at a time.

ChatGPT-style conversation.

---

## AI Question Bubble

Contains:

```txt
AI icon

Question

Category badge
```

Example:

```txt
What is the expected delivery timeline?
```

---

## User Response

Displayed as:

```txt
Editable text area
```

or

```txt
Single-line input
```

depending on answer size.

---

# Deliverable 5

# Progress Indicator

Create:

```txt
ClarificationProgress.tsx
```

Display:

```txt
Question 1 of 3

33% Complete
```

Use progress bar.

---

# Deliverable 6

# Clarification Conversation Flow

Chat-like interaction.

Example:

```txt
AI:
What is the expected timeline?

User:
8 weeks

AI:
Which technology stack should be used?

User:
React + FastAPI

AI:
Which features are highest priority?

User:
Authentication and task assignment
```

---

# Deliverable 7

# Clarification Summary

After final answer:

Generate mock summary.

Example:

```txt
Project Summary

Timeline:
8 weeks

Tech Stack:
React + FastAPI

Priority:
Authentication and Task Assignment

```

---

# Deliverable 8

# Planning Readiness Card

Display:

```txt
✓ Clarification Complete

Ready For Planning
```

Show CTA:

```txt
Generate Sprint Plan
```

Button remains mock-only.

No actual generation.

---

# Deliverable 9

# Workspace Integration

Modify Main Workspace flow.

Replace:

```txt
Transcript
↓
Sprint Boards
```

With:

```txt
Transcript
↓
Clarification Session
↓
Summary
↓
Ready State
```

Sprint boards should remain hidden.

---

# Deliverable 10

# Right Sidebar Integration

Add new widget:

```txt
Planning Readiness
```

Displays:

```txt
Transcript Submitted

Clarification Progress

Questions Answered

Ready Status
```

Example:

```txt
Transcript: ✓

Questions: 3/3

Ready: ✓
```

---

# Deliverable 11

# Mock Reasoning Events

Create:

```txt
clarification.reasoning.mock.ts
```

Events:

```txt
Transcript analyzed

Requirements extracted

Timeline information missing

Tech stack not detected

Priority information unclear

Questions generated
```

Display in Reasoning Timeline.

---

# UI Design Requirements

Clarification section should visually feel like:

* ChatGPT conversation
* AI interview process
* Product discovery session

NOT:

* Multi-step form
* Wizard
* Survey tool

Conversation-first experience is mandatory.

---

# Acceptance Criteria

Task 3 is complete when:

✓ User pastes transcript

✓ Generate button starts clarification workflow

✓ Analysis animation appears

✓ Questions appear sequentially

✓ User can answer all questions

✓ Progress updates correctly

✓ Summary is generated

✓ Planning readiness card appears

✓ Right sidebar reflects status

✓ No backend integration exists

✓ No real AI integration exists

✓ Sprint boards remain hidden until clarification is complete

---

# Non-Goals

Do NOT implement:

* PlannerAgent
* Retrieval
* Task Assignment
* Evaluation
* Validation
* Repair Logic
* Workspace Operations
* SSE
* API Calls

The only purpose of this milestone is to establish the pre-planning AI conversation experience and make TaskForge feel like an intelligent planning copilot before sprint generation begins.
