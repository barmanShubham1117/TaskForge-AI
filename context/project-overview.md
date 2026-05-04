# TaskForge AI

## Overview

TaskForge AI is an AI-powered sprint planning assistant that converts unstructured meeting transcripts into structured sprint plans with task assignments.

It is designed for developers and teams who want to automate sprint planning using LLMs, RAG, and agent-based workflows.

---

## Goals

1. Convert raw transcripts into structured sprint plans
2. Assign tasks using team skill context (RAG)
3. Produce strict JSON outputs usable in real workflows

---

## Core User Flow

1. User inputs meeting transcript
2. System extracts tasks using Planner Agent
3. Tasks are grouped into sprint structure
4. RAG retrieves team context
5. Assigner Agent maps tasks to team members
6. Output is generated in JSON
7. User exports JSON/CSV

---

## Features

### AI Planning

- Task extraction from transcripts
- Sprint structuring
- Priority assignment

### AI Assignment

- Skill-based assignment using RAG
- Context-aware decision making

### Export

- JSON output
- CSV export

---

## Scope

### In Scope

- Transcript → sprint plan
- RAG-based assignment
- JSON/CSV export
- FastAPI + Streamlit system

### Out of Scope

- Real-time meeting ingestion
- Jira integration
- Multi-user collaboration
- Authentication system

---

## Success Criteria

1. Input transcript generates valid sprint JSON
2. Tasks are logically grouped into sprints
3. Assignments align with team skills
4. Output is exportable without manual cleanup