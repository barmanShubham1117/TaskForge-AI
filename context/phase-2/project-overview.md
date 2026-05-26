# TaskForge AI — Phase 2

## Overview

TaskForge AI Phase 2 transforms the system from a transcript-to-sprint generator into an interactive AI-powered delivery planning workspace.

The platform now focuses on:
- explainable AI planning,
- conversational sprint editing,
- evaluation-driven planning confidence,
- intelligent warnings,
- visible AI reasoning,
- and operational workflow automation.

Phase 2 is designed to create the experience of an AI technical project architect while remaining lightweight, deterministic, and feasible for a solo developer to maintain.

The system prioritizes:
- transparency over autonomous behavior,
- controlled intelligence over agentic complexity,
- deterministic orchestration over recursive AI workflows,
- and near-zero infrastructure cost.

---

# Product Vision

TaskForge AI aims to become an:

> AI Delivery Planning Copilot

instead of merely an AI sprint generator.

The system should help users:
- transform raw discussions into actionable sprint plans,
- understand why decisions were made,
- validate sprint quality,
- detect planning risks,
- interactively modify plans,
- and export structured project boards.

---

# Core Objectives

## 1. Visible AI Intelligence

The system should visibly demonstrate:
- planning progression,
- assignment reasoning,
- evaluation logic,
- and validation workflows.

Users should feel the AI system is actively working and evaluating decisions.

---

## 2. Planning Confidence

The platform should provide confidence indicators and warnings through:
- evaluation scores,
- workload analysis,
- assignment confidence,
- sprint balancing,
- dependency validation,
- and retrieval relevance checks.

---

## 3. Interactive Planning

Users should be able to:
- edit sprint plans conversationally,
- modify assignments,
- rebalance work,
- regenerate specific sections,
- and validate changes in real time.

---

## 4. Low-Cost Infrastructure

The entire platform should operate using:
- local vector storage,
- lightweight orchestration,
- free deployment tiers,
- and deterministic recovery logic.

The system intentionally avoids:
- expensive multi-agent frameworks,
- cloud vector databases,
- enterprise observability platforms,
- and recursive autonomous reasoning systems.

---

# Phase 2 Core User Flow

1. User uploads or pastes a meeting transcript
2. The system extracts requirements and detects ambiguities
3. Clarification questions are asked if required
4. Employee profiles are retrieved through RAG
5. Sprint plans are generated
6. Tasks are assigned to employees
7. Evaluation and validation layers score the generated plan
8. Warnings and confidence indicators are displayed
9. The user interactively edits the sprint plan
10. Selective regeneration or repair operations occur if needed
11. The final plan is exported to Trello

---

# Core Features

# AI Planning Workspace

## Features

- Transcript-to-sprint-plan generation
- Multi-sprint planning
- Structured sprint metadata
- Sprint balancing
- Dependency-aware planning
- Assignment reasoning
- Progressive AI reasoning visualization

---

# Conversational Sprint Editing

Users can modify plans using:
- typed commands,
- conversational instructions,
- or voice-assisted editing.

Supported operations include:
- task reassignment,
- sprint movement,
- task splitting,
- priority updates,
- sprint regeneration,
- and selective plan repair.

---

# Clarification Engine

The system detects missing planning context before generation.

Examples:
- missing timelines,
- undefined tech stack,
- unclear deliverables,
- missing priorities,
- and ambiguous project scope.

The system asks a maximum of three clarification questions.

---

# Evaluation Layer

The system evaluates generated plans using:
- context relevance,
- assignment confidence,
- retrieval precision,
- sprint balance,
- workload distribution,
- dependency completeness,
- and planning risk analysis.

Evaluation is lightweight and deterministic.

---

# Intelligent Warning System

The platform continuously validates planning quality.

Example warnings:
- sprint overload,
- low-confidence assignment,
- dependency gaps,
- missing QA ownership,
- workload imbalance,
- and underutilized resources.

---

# Reasoning Visibility System

The platform visually exposes:
- planning stages,
- assignment rationale,
- retrieval decisions,
- validation outcomes,
- and repair workflows.

The system intentionally avoids exposing raw chain-of-thought reasoning.

---

# Self-Healing Planning

The system supports controlled repair workflows through:
- reranking,
- sprint rebalance,
- selective regeneration,
- dependency repair,
- and assignment correction.

All repair operations are deterministic and threshold-triggered.

---

# Trello Automation

TaskForge AI automatically:
- creates project boards,
- generates sprint lists,
- creates task cards,
- and formats metadata.

Cards contain:
- assignee information,
- story points,
- priorities,
- dependencies,
- and assignment reasoning summaries.

---

# Voice-Assisted Editing

The platform supports browser-based speech editing using the Web Speech API.

Voice operations include:
- sprint modifications,
- reassignment commands,
- priority changes,
- and regeneration requests.

---

# Scope

# In Scope

- React-based AI planning workspace
- Transcript analysis
- Clarification questioning
- Sprint generation
- RAG-based assignment
- Evaluation dashboards
- Warning engine
- Conversational editing
- Voice-assisted editing
- Selective regeneration
- Trello export automation
- Dockerized deployment
- Lightweight orchestration
- Local vector storage

---

# Out of Scope

- Multi-user collaboration
- Authentication and authorization
- Real-time meeting ingestion
- Jira integration
- Slack integration
- Autonomous multi-agent systems
- Graph RAG
- Long-term memory systems
- Full observability platforms
- Kubernetes orchestration
- Enterprise-scale scaling infrastructure

---

# Product Philosophy

TaskForge AI follows these principles:

## 1. Controlled Intelligence

The system prioritizes:
- explainability,
- predictability,
- and recoverability.

---

## 2. Deterministic Operations

Business-critical logic should remain deterministic.

Examples:
- validation,
- scoring,
- workload balancing,
- and repair rules.

AI is primarily used for:
- interpretation,
- planning,
- conversational interaction,
- and reasoning summaries.

---

## 3. Transparency Over Autonomy

The user should always understand:
- why decisions were made,
- what risks exist,
- and what the AI system is evaluating.

---

## 4. UX-Driven Intelligence

Perceived intelligence is created through:
- reasoning visibility,
- evaluation overlays,
- progressive workflows,
- live warnings,
- and interactive modifications.

---

# Success Criteria

The system is considered successful if:

1. A transcript produces a structured multi-sprint plan
2. Employee retrieval improves assignment quality
3. The evaluation layer generates explainable confidence scores
4. The warning engine detects planning issues
5. Users can conversationally modify sprint plans
6. Selective regeneration updates only relevant sections
7. Trello export creates production-ready project boards
8. The UI visibly demonstrates AI reasoning and evaluation workflows
9. The system operates using near-zero infrastructure cost
10. The platform is deployable through Docker and free-tier cloud hosting