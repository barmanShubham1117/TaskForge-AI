import streamlit as st
import sys
import csv
import io
from pathlib import Path

# Add ui folder to path so we can import api_client
sys.path.insert(0, str(Path(__file__).parent))

import api_client

st.set_page_config(page_title="TaskForge AI", layout="wide")

st.markdown("""
    <style>
        body {
            background-color: #0f172a;
            color: #e2e8f0;
        }
        .stTextInput input, .stNumberInput input, .stSelectbox select, .stTextArea textarea {
            background-color: #1e293b !important;
            color: #e2e8f0 !important;
            border: 1px solid #334155 !important;
        }
        .stTextArea textarea {
            background-color: #1e293b;
            color: #e2e8f0;
            border: 1px solid #334155;
        }
        .stButton button {
            background-color: #38bdf8 !important;
            color: #0f172a !important;
            font-weight: bold !important;
        }
        .stTabs [data-baseweb="tab-list"] {
            background-color: #1e293b;
        }
        .stTabs [data-baseweb="tab"] {
            color: #e2e8f0;
        }
        .stTabs [data-baseweb="tab"][aria-selected="true"] {
            background-color: #38bdf8;
            color: #0f172a;
        }
        .sprint-card {
            background-color: #1e293b;
            border: 1px solid #334155;
            border-radius: 8px;
            padding: 16px;
            margin: 12px 0;
        }
        .task-row {
            background-color: #111827;
            border-left: 3px solid #38bdf8;
            padding: 12px;
            margin: 8px 0;
            border-radius: 4px;
        }
        .priority-high {
            color: #ef4444;
            font-weight: bold;
        }
        .priority-medium {
            color: #f59e0b;
            font-weight: bold;
        }
        .priority-low {
            color: #22c55e;
            font-weight: bold;
        }
        .employee-card {
            background-color: #1e293b;
            border: 1px solid #334155;
            border-radius: 8px;
            padding: 16px;
            margin-bottom: 14px;
        }
        .employee-card h4 {
            margin: 0 0 8px 0;
            color: #38bdf8;
        }
        .employee-card .meta {
            color: #cbd5e1;
            font-size: 0.92em;
            line-height: 1.5;
        }
    </style>
""", unsafe_allow_html=True)

# Title
st.markdown("# 🚀 TaskForge AI - Sprint Planning")
st.markdown("Convert meeting transcripts into structured sprint plans")

if "generated_plan" not in st.session_state:
    st.session_state["generated_plan"] = None
    st.session_state["generated_plan_elapsed"] = 0

main_col, side_col = st.columns([3, 1])

def _render_employee_card_html(employee: dict) -> str:
    return f"""
        <div class=\"employee-card\">
            <h4>{employee.get('metadata', {}).get('name', 'Unknown')}</h4>
            <div class=\"meta\">
                <strong>ID:</strong> {employee.get('id', 'N/A')}<br>
                <strong>Role:</strong> {employee.get('metadata', {}).get('role', 'N/A')}<br>
                <strong>Email:</strong> {employee.get('metadata', {}).get('email', 'N/A')}<br>
                <strong>Availability:</strong> {employee.get('metadata', {}).get('availability', 'N/A')}<br>
                <strong>Experience:</strong> {employee.get('metadata', {}).get('experience', 'N/A')} years
            </div>
            <div style=\"margin-top: 10px; color: #94a3b8; font-size: 0.9em;\">
                {employee.get('metadata', {}).get('additional_info', 'N/A')}
            </div>
        </div>
        """


def _render_sprint_plan_section(plan: dict):
    elapsed = st.session_state.get("generated_plan_elapsed", 0)
    st.markdown("---")
    st.markdown("## ✅ Sprint Plan Generated")
    st.info(f"⏱️ Generated in {elapsed:.2f}s")

    sprints = plan.get("sprints", [])
    if not sprints:
        st.warning("No sprints generated.")
    else:
        for sprint_idx, sprint in enumerate(sprints, 1):
            sprint_title = sprint.get('sprint_name', f'Sprint {sprint_idx}')
            with st.expander(f"Sprint {sprint_idx}: {sprint_title}", expanded=(sprint_idx == 1)):
                with st.container():
                    st.markdown(
                        f"""
                        <div class=\"sprint-card\">
                            <h3 style=\"color: #38bdf8; margin: 0 0 8px 0;\">
                                📌 {sprint_title}
                            </h3>
                            <div style=\"color: #94a3b8; font-size: 0.9em;\">
                                <strong>Goal:</strong> {sprint.get('goal', 'N/A')}<br>
                                <strong>Dates:</strong> {sprint.get('start_date', 'TBD')} → {sprint.get('end_date', 'TBD')}<br>
                                <strong>Status:</strong> {sprint.get('status', 'N/A')} | 
                                <strong>Release:</strong> {sprint.get('release_target', 'N/A')}
                            </div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

                objectives = sprint.get("objectives", [])
                if objectives:
                    st.markdown("**Objectives:**")
                    for obj in objectives:
                        st.markdown(f"- {obj}")

                tasks = sprint.get("tasks", [])
                if tasks:
                    st.markdown("**Tasks:**")
                    for task in tasks:
                        priority = task.get("priority", "Medium").lower()
                        priority_class = f"priority-{priority}"
                        assignee = task.get("assignee") or "Unassigned"
                        task_html = f"""
                        <div class=\"task-row\">
                            <div style=\"display: flex; justify-content: space-between; align-items: start;\">
                                <div style=\"flex: 1;\">
                                    <strong style=\"color: #e2e8f0;\">{task.get('title', 'Untitled Task')}</strong><br>
                                    <span style=\"color: #94a3b8; font-size: 0.85em;\">{task.get('description', '')}</span>
                                </div>
                                <div style=\"text-align: right; margin-left: 16px;\">
                                    <span style=\"color: #94a3b8; font-size: 0.8em;\">ID: {task.get('id', 'N/A')}</span>
                                </div>
                            </div>
                            <div style=\"margin-top: 8px; display: flex; gap: 12px; font-size: 0.85em;\">
                                <span><strong>Assignee:</strong> {assignee}</span>
                                <span><strong>Priority:</strong> <span class=\"{priority_class}\">{task.get('priority', 'N/A')}</span></span>
                                <span><strong>Points:</strong> {task.get('story_points', 'N/A')}</span>
                                <span><strong>Status:</strong> {task.get('status', 'N/A')}</span>
                            </div>
                            <div style=\"margin-top: 6px; font-size: 0.8em; color: #94a3b8;\">
                                <span>Tags: {', '.join(task.get('tags', [])) if task.get('tags') else 'None'}</span>
                            </div>
                        </div>
                        """
                        st.markdown(task_html, unsafe_allow_html=True)
                else:
                    st.info("No tasks for this sprint.")

    notes = plan.get("notes")
    if notes:
        st.markdown("---")
        st.markdown("**📋 Notes:**")
        st.markdown(notes)

    st.markdown("---")
    import json
    json_str = json.dumps(plan, indent=2)
    st.download_button(
        label="📥 Download as JSON",
        data=json_str,
        file_name="sprint_plan.json",
        mime="application/json"
    )

    st.markdown("---")
    st.markdown("## 📤 Trello Export")
    with st.form("trello_export_form"):
        trello_api_key = st.text_input(
            "Trello API Key",
            type="password",
            help="Enter a Trello API key, or set TRELLO_API_KEY in the backend environment.",
        )
        trello_api_token = st.text_input(
            "Trello API Token",
            type="password",
            help="Enter a Trello API token, or set TRELLO_API_TOKEN in the backend environment.",
        )
        trello_board_id = st.text_input("Trello Board ID (optional)")
        trello_list_id = st.text_input("Trello List ID", placeholder="e.g. 5ab2c3d4e5f6...")
        card_prefix = st.text_input("Card Name Prefix (optional)", placeholder="TaskForge -")
        default_due_date = st.text_input("Default Due Date (optional, YYYY-MM-DD)")

        export_clicked = st.form_submit_button("Export sprint to Trello")

        if export_clicked:
            if not trello_list_id.strip():
                st.error("Trello List ID is required to export.")
            else:
                with st.spinner("Exporting sprint tasks to Trello..."):
                    success, response = api_client.export_to_trello(
                        st.session_state["generated_plan"],
                        trello_list_id.strip(),
                        trello_board_id=trello_board_id.strip() or None,
                        trello_api_key=trello_api_key.strip() or None,
                        trello_api_token=trello_api_token.strip() or None,
                        card_prefix=card_prefix.strip() or None,
                        default_due_date=default_due_date.strip() or None,
                    )
                if success:
                    st.success(f"Export completed: {response.get('exported', 0)} cards created, {response.get('failed', 0)} failed.")
                    cards = response.get('cards', []) or []
                    if cards:
                        with st.expander("View exported Trello cards"):
                            for card in cards:
                                card_line = f"- **{card.get('task_id')}**: [{card.get('url')}]({card.get('url')})"
                                st.markdown(card_line)
                else:
                    st.error(response)


employee_fetch_success, employee_list = api_client.list_employees()
if not employee_fetch_success:
    employee_list = []

# Employee Management Section
st.markdown("---")
with main_col:
    st.markdown("## 👥 Team Management")

    tab1, tab2 = st.tabs(["Single Upload", "Bulk Upload"])

    with tab1:
        st.markdown("Add a single employee to the team.")
        with st.form("single_employee_form"):
            emp_id = st.text_input("Employee ID", placeholder="e.g., emp_001")
            name = st.text_input("Full Name", placeholder="e.g., John Doe")
            email = st.text_input("Email", placeholder="e.g., john@example.com")
            role = st.text_input("Role", placeholder="e.g., Software Engineer")
            skills = st.text_input("Skills (comma-separated)", placeholder="e.g., Python, FastAPI, React")
            experience = st.number_input("Experience (years)", min_value=0, max_value=50, value=0)
            availability = st.selectbox("Availability", ["High", "Medium", "Low"])
            additional_info = st.text_area("Additional Info", placeholder="Optional notes...")
            
            submitted = st.form_submit_button("Add Employee")
            if submitted:
                if not emp_id or not name or not email or not role or not skills:
                    st.error("Please fill in all required fields.")
                else:
                    employee = {
                        "id": emp_id.strip(),
                        "name": name.strip(),
                        "email": email.strip(),
                        "role": role.strip(),
                        "skills": [s.strip() for s in skills.split(",") if s.strip()],
                        "experience": int(experience),
                        "availability": availability,
                        "additional_info": additional_info.strip(),
                    }
                    success, message = api_client.add_employee(employee)
                    if success:
                        st.success(message)
                    else:
                        st.error(message)

    with tab2:
        st.markdown("Upload multiple employees via CSV file.")
        
        # Download format button
        csv_format = "id,name,email,role,skills,experience,availability,additional_info\nemp_001,John Doe,john@example.com,Software Engineer,\"Python, FastAPI\",3,High,Experienced developer"
        st.download_button(
            label="📥 Download CSV Format",
            data=csv_format,
            file_name="employee_format.csv",
            mime="text/csv",
            key="download_csv"
        )
        
        uploaded_file = st.file_uploader("Upload CSV file", type=["csv"])
        if uploaded_file is not None:
            if st.button("Upload Employees"):
                try:
                    stringio = io.StringIO(uploaded_file.getvalue().decode("utf-8"))
                    reader = csv.DictReader(stringio)
                    employees = []
                    for row in reader:
                        # Parse skills
                        skills_list = [s.strip() for s in row.get("skills", "").split(",") if s.strip()]
                        employee = {
                            "id": row.get("id", "").strip(),
                            "name": row.get("name", "").strip(),
                            "email": row.get("email", "").strip(),
                            "role": row.get("role", "").strip(),
                            "skills": skills_list,
                            "experience": int(row.get("experience", 0)),
                            "availability": row.get("availability", "Medium").strip(),
                            "additional_info": row.get("additional_info", "").strip(),
                        }
                        employees.append(employee)
                    
                    if not employees:
                        st.error("No valid employees found in CSV.")
                    else:
                        success, result = api_client.add_employees_bulk(employees)
                        if success:
                            st.success(f"Uploaded {result.get('successful', 0)} employees successfully. {result.get('failed', 0)} failed.")
                            if result.get('errors'):
                                with st.expander("View errors"):
                                    st.write(result.get('errors'))
                        else:
                            st.error(result)
                except Exception as e:
                    st.error(f"Error processing CSV: {str(e)}")

    st.markdown("---")
    st.markdown("## 📝 Meeting Transcript")
    transcript = st.text_area(
        "Paste your meeting transcript here:",
        height=250,
        placeholder="Paste your raw meeting transcript... (it doesn't need to be clean or formatted)"
    )

    # Generate button
    col1, col2, col3 = st.columns([1, 1, 5])
    with col1:
        generate_clicked = st.button("🚀 Generate Sprint Plan", use_container_width=True)

    if generate_clicked:
        if not transcript.strip():
            st.error("Please enter a transcript first.")
        else:
            with st.spinner("Analyzing transcript and generating sprint plan..."):
                success, result = api_client.plan_sprint(transcript)

            if not success:
                st.error(f"Error: {result}")
                st.session_state["generated_plan"] = None
                st.session_state["generated_plan_elapsed"] = 0
            else:
                st.session_state["generated_plan"] = result.get("plan", {})
                st.session_state["generated_plan_elapsed"] = result.get("total_elapsed_seconds", 0)
                _render_sprint_plan_section(st.session_state["generated_plan"])
    elif st.session_state.get("generated_plan"):
        _render_sprint_plan_section(st.session_state["generated_plan"])

with side_col:
    team_html = """
        <div style='height:175vh; overflow-x:hidden; overflow-y:auto; padding-right:12px;'>
            <h2>👥 Team Members</h2>
    """

    if employee_fetch_success:
        if employee_list:
            team_html += "".join(_render_employee_card_html(employee) for employee in employee_list)
        else:
            team_html += "<div style='color:#e2e8f0; margin-top:12px;'>No employees found. Add team members to populate this panel.</div>"
    else:
        team_html += "<div style='color:#f87171; margin-top:12px;'>Unable to load employee list. Please try again after adding employees.</div>"

    team_html += "</div>"
    st.markdown(team_html, unsafe_allow_html=True)
