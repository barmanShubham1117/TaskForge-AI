# Feature Specification

# TaskForge AI — Employee Management Modal

# Employee CRUD + Voice-Assisted Data Entry

Version: 1.0

Priority: High

Dependencies:

* Existing React Frontend
* Existing FastAPI Backend
* Existing Employee Repository
* Existing Styling System
* Existing Dark Theme
* Existing Workspace Layout

---

# Objective

Implement a fully featured Employee Management Modal that allows users to:

* Create Employee
* View Employee
* Update Employee
* Delete Employee
* Create Employee using Voice
* Update Employee using Voice

The implementation must include:

* Frontend UI
* Backend APIs
* Validation
* Voice-to-Employee Extraction Workflow
* LLM-assisted structured extraction

The modal should seamlessly match the existing TaskForge AI design system.

---

# User Story

As a delivery manager,

I want to manage employee profiles directly inside TaskForge AI,

so that sprint planning, assignment, and workload balancing always use accurate employee data.

---

# Functional Requirements

Supported Operations:

```txt
CREATE_EMPLOYEE

READ_EMPLOYEE

UPDATE_EMPLOYEE

DELETE_EMPLOYEE
```

---

# Placement

## Homepage Integration

Add button:

```txt
Manage Employees
```

Location:

```txt
Top Bar
```

Recommended Position:

```txt
[ Logo ]
[ Project Status ]
[ Manage Employees ]
[ Export ]
```

Alternative:

Place beside:

```txt
New Plan
```

inside Left Sidebar.

---

# Modal Trigger

Clicking:

```txt
Manage Employees
```

opens:

```txt
Employee Management Modal
```

---

# Modal Architecture

Create:

```txt
src/components/employees/
```

Files:

```txt
EmployeeManagementModal.tsx

EmployeeListPanel.tsx

EmployeeForm.tsx

EmployeeVoiceInput.tsx

EmployeeDeleteDialog.tsx

EmployeeDetailsCard.tsx
```

---

# Modal Layout

Desktop Layout

```txt
┌─────────────────────────────────────────────┐
│ Employee Management                         │
├───────────────┬─────────────────────────────┤
│               │                             │
│ Employee List │ Employee Form               │
│               │                             │
│               │                             │
└───────────────┴─────────────────────────────┘
```

---

# Left Section

Width:

```txt
30%
```

Contains:

* Search Employee
* Employee List
* Create New Employee Button

---

# Right Section

Width:

```txt
70%
```

Contains:

* Employee Form
* Voice Assistant
* Save Actions

---

# Employee Schema

Use the managed employee structure below. The CRUD form owns the main profile
fields only. `additional_info` is voice-enriched metadata and must not be
regenerated during ordinary form-only updates.

Example:

```json
{
  "id": "emp-001",
  "name": "John Doe",
  "designation": "Senior Backend Engineer",
  "experience_years": 7,
  "availability": "High",
  "skills": [
    "Node.js",
    "FastAPI",
    "MongoDB"
  ],
  "additional_info": "John has strong expertise in building enterprise-grade backend systems."
}
```

---

# Employee ID Rules

## Create

Employee ID must be:

```txt
Auto Generated
```

Format:

```txt
emp-001
emp-002
emp-003
...
```

User must NEVER enter employee id manually.

Field must not exist in Create form.

---

## Update

Employee ID:

```txt
Visible
Read Only
Disabled
```

User cannot modify it.

---

# Form Fields

Create:

```txt
EmployeeForm.tsx
```

Fields:

```txt
Employee ID (readonly on update)

Employee Name

Designation

Experience (Years)

Availability

Skills
```

Editable form fields:

```txt
name
designation
experience_years
availability
skills
```

Non-editable/generated fields:

```txt
id
additional_info
```

`additional_info` is only created or updated by the voice-assisted extraction
workflow. Form-only updates must preserve the existing `additional_info` value.

---

# Skills Input

Support:

```txt
Tags
```

Examples:

```txt
React

FastAPI

Node.js

MongoDB
```

User can:

* Add
* Remove
* Edit

---

# Validation Rules

Name:

```txt
Required
```

Designation:

```txt
Required
```

Experience:

```txt
0-50
```

Availability:

```txt
High | Medium | Low
```

Skills:

```txt
Minimum 1
```

---

# Employee List

Create:

```txt
EmployeeListPanel.tsx
```

Display:

```txt
Name

Designation

Experience
```

---

## Actions

Each employee row:

```txt
View

Edit

Delete
```

icons.

Use Lucide.

---

# Create Employee Flow

```txt
Open Modal

Click New Employee

Fill Form

Save

Refresh Employee List
```

---

# Update Employee Flow

```txt
Select Employee

Edit Fields

Save

Refresh Employee List
```

---

# Delete Employee Flow

```txt
Select Employee

Delete

Confirmation Dialog

Delete
```

---

# Delete Confirmation

Use shadcn AlertDialog.

Text:

```txt
Delete Employee?

This action cannot be undone.
```

---

# Voice Assisted Employee Creation

## Objective

Allow users to describe employee details naturally.

Example:

```txt
Add a senior backend engineer named Rahul Sharma.
He has 6 years of experience.
Skills are Node.js, FastAPI, PostgreSQL and Redis.
Availability is high.
He has strong experience building enterprise-grade backend applications.
```

System should populate the form automatically.

---

# Frontend Voice Capture

Create:

```txt
EmployeeVoiceInput.tsx
```

Use:

```txt
Web Speech API
```

Browser API:

```javascript
window.SpeechRecognition

window.webkitSpeechRecognition
```

---

# Voice Controls

Buttons:

```txt
Start Recording

Stop Recording

Clear Transcript
```

---

# Transcript Preview

Display:

```txt
Recognized Text
```

before extraction.

---

# LLM Extraction Workflow

Process:

```txt
Voice Input
        ↓
Speech To Text
        ↓
Transcript
        ↓
LLM Extraction
        ↓
Structured Employee JSON
        ↓
Auto Fill Form
```

---

# Extraction Endpoint

Create backend endpoint:

```txt
POST /employees/extract
```

Request:

```json
{
  "transcript": "string",
  "existing_employee": {
    "id": "emp-001",
    "name": "Tanvi Rao",
    "designation": "Backend Engineer",
    "experience_years": 5,
    "availability": "High",
    "skills": ["FastAPI"],
    "additional_info": "Tanvi owns enterprise-grade backend services."
  }
}
```

`existing_employee` is optional. It is sent when voice extraction is used while
editing an existing profile so the LLM can apply add/remove/update instructions
against the current employee state.

---

# Response

```json
{
  "name": "Rahul Sharma",
  "designation": "Senior Backend Engineer",
  "experience_years": 6,
  "availability": "High",
  "skills": [
    "Node.js",
    "FastAPI",
    "PostgreSQL",
    "Redis"
  ],
  "additional_info": "Rahul has strong expertise in building and maintaining enterprise-grade backend applications."
}
```

---

# LLM Prompt

Create extraction prompt.

Requirements:

* Extract only employee fields
* If existing employee data is provided, apply transcript changes to that baseline
* Populate main fields first
* Create `additional_info` as a concise professional background sentence
* Return valid JSON
* Never invent unavailable values
* Missing fields should return null

Example:

```json
{
  "name": null,
  "designation": null,
  "experience_years": null,
  "availability": null,
  "skills": [],
  "additional_info": ""
}
```

---

# Backend Tasks

Create:

```txt
app/api/employees.py

services/employees/

repositories/employees/
```

---

# API Endpoints

## Create Employee

```http
POST /employees
```

---

## List Employees

```http
GET /employees
```

---

## Get Employee

```http
GET /employees/{employee_id}
```

---

## Update Employee

```http
PUT /employees/{employee_id}
```

---

## Delete Employee

```http
DELETE /employees/{employee_id}
```

---

## Extract Employee

```http
POST /employees/extract
```

---

# Employee ID Generation Service

Create:

```txt
services/employees/id_generator.py
```

Function:

```python
generate_employee_id()
```

Rules:

```txt
emp-001

emp-002

emp-003
```

Must use latest existing employee id.

---

# Backend Models

Create:

```txt
models/employee/
```

Files:

```txt
employee.py

employee_create.py

employee_update.py

employee_extract.py
```

---

# Frontend Service Layer

Create:

```txt
src/services/employees/
```

Files:

```txt
employeeApi.ts

employeeVoiceApi.ts
```

---

# State Management

Use:

```txt
React Context
```

or

```txt
Custom Hooks
```

Do not introduce Redux/Zustand.

---

# UI Styling Requirements

Must strictly follow existing:

* Colors
* Typography
* Border Radius
* Card Design
* Modal Design
* Spacing Scale

Use:

```txt
Existing shadcn theme tokens
```

No custom color palette.

---

# Accessibility

Support:

* Keyboard Navigation
* Escape to Close
* Focus Trap
* Screen Reader Labels

---

# Error Handling

Display user-friendly messages.

Examples:

```txt
Failed to save employee.

Failed to extract employee details.

Microphone permission denied.
```

Use existing toast system.

---

# Acceptance Criteria

✓ Manage Employees button exists on homepage

✓ Modal opens correctly

✓ Employee list loads

✓ Create employee works

✓ Update employee works

✓ Delete employee works

✓ Employee IDs auto-generate

✓ Employee IDs cannot be edited during update

✓ Voice recording works

✓ Speech-to-text works

✓ LLM extraction works

✓ Form auto-populates from extracted data

✓ Validation works

✓ Existing styling is preserved

✓ Mobile and desktop layouts work

✓ Backend CRUD APIs function correctly

✓ Extraction endpoint returns structured employee data

---

# Non-Goals

Do NOT implement:

* Employee import/export
* Bulk employee upload
* Employee analytics
* Employee performance scoring
* Employee availability forecasting
* Real-time collaboration

Focus only on CRUD management and voice-assisted employee creation/update.
