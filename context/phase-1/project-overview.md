# TaskForge AI

## Overview

TaskForge AI is an AI-powered sprint planning assistant that converts unstructured meeting transcripts into structured sprint plans, enriches them with team context, and can export the result to Trello.

It is designed for developer teams that want to turn meeting notes into structured plans while using LLM-based planning, retrieval-augmented assignment, and a local vector store for employee context.

---

## Goals

1. Convert raw transcripts into structured sprint plans
2. Retrieve relevant employee context from ChromaDB and use it for assignment
3. Produce JSON outputs that are usable in downstream workflows and export tools
4. Support employee onboarding and team data management through the API and UI

---

## Core User Flow

1. User creates or uploads employee/team data
2. Employee profiles are embedded and stored in ChromaDB
3. User submits a meeting transcript
4. Planner Agent generates a sprint plan from the transcript
5. Retrieval pipeline finds matching employees for each task
6. Assigner Agent assigns tasks to employees using retrieved context
7. The UI renders the generated plan
8. The user can download JSON or export the plan to Trello

---

## Features

### AI Planning

- Transcript-to-sprint-plan generation through `PlannerAgent`
- Sprint structure with objectives, tasks, priorities, story points, and metadata

### AI Assignment

- Semantic retrieval of employee candidates from ChromaDB
- Task assignment through `AssignerAgent`
- Fallback assignment strategy for high-availability employees when needed

### Employee & Team Data

- Add a single employee through the API or UI
- Add multiple employees in bulk
- List, fetch, update, and delete employee records
- Persist employee embeddings and metadata locally

### Export

- JSON download from the Streamlit UI
- Trello export via `POST /api/export-trello`

---

## Scope

### In Scope

- Transcript → sprint plan
- Employee ingestion and retrieval through ChromaDB
- RAG-based task assignment
- JSON download and Trello export
- FastAPI + Streamlit workflow

### Out of Scope

- Real-time meeting ingestion
- Jira integration
- Multi-user collaboration
- Authentication and authorization
- Full production-grade observability and queue-based processing

---

## Success Criteria

1. A valid transcript produces a structured sprint plan
2. Employee data is embedded and retrievable for assignment
3. Tasks are assigned using retrieved employee context when possible
4. The generated plan is visible in the UI and exportable as JSON or Trello cards
5. Employee CRUD endpoints operate successfully against the local vector store