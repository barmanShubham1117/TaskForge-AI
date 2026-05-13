import requests
import sys

BASE_URL = "http://localhost:8000"
TIMEOUT = 120


def plan_sprint(transcript: str) -> tuple[bool, dict | str]:
    """
    Call the plan-sprint API endpoint.
    Returns (success, data_or_error_message)
    """
    try:
        response = requests.post(
            f"{BASE_URL}/api/plan-sprint",
            json={"transcript": transcript},
            timeout=TIMEOUT,
        )
        payload = response.json()
        
        if payload.get("success"):
            return True, payload.get("data")
        else:
            return False, payload.get("error", "Unknown error")
    except requests.exceptions.ConnectionError:
        return False, "Cannot connect to backend. Make sure API server is running at " + BASE_URL
    except requests.exceptions.Timeout:
        return False, "Request timed out. Try again with a shorter transcript."
    except Exception as e:
        return False, str(e)


def add_employee(employee: dict) -> tuple[bool, str]:
    """
    Add a single employee.
    Returns (success, message)
    """
    try:
        response = requests.post(
            f"{BASE_URL}/api/employee",
            json={"employee": employee},
            timeout=TIMEOUT,
        )
        payload = response.json()
        
        if payload.get("success"):
            return True, payload.get("data", {}).get("message", "Employee added successfully")
        else:
            return False, payload.get("error", "Failed to add employee")
    except requests.exceptions.ConnectionError:
        return False, "Cannot connect to backend. Make sure API server is running at " + BASE_URL
    except requests.exceptions.Timeout:
        return False, "Request timed out."
    except Exception as e:
        return False, str(e)


def add_employees_bulk(employees: list[dict]) -> tuple[bool, dict]:
    """
    Add multiple employees.
    Returns (success, result_dict)
    """
    try:
        response = requests.post(
            f"{BASE_URL}/api/employees",
            json={"employees": employees},
            timeout=TIMEOUT,
        )
        payload = response.json()
        
        if payload.get("success"):
            return True, payload.get("data")
        else:
            return False, payload.get("error", "Failed to add employees")
    except requests.exceptions.ConnectionError:
        return False, "Cannot connect to backend. Make sure API server is running at " + BASE_URL
    except requests.exceptions.Timeout:
        return False, "Request timed out."
    except Exception as e:
        return False, str(e)


def list_employees() -> tuple[bool, list | str]:
    """
    List all employees from the backend.
    Returns (success, employee_list_or_error_message)
    """
    try:
        response = requests.get(
            f"{BASE_URL}/api/employees",
            timeout=TIMEOUT,
        )
        payload = response.json()

        if payload.get("success"):
            data = payload.get("data", {})
            return True, data.get("employees", [])
        else:
            return False, payload.get("error", "Failed to fetch employees")
    except requests.exceptions.ConnectionError:
        return False, "Cannot connect to backend. Make sure API server is running at " + BASE_URL
    except requests.exceptions.Timeout:
        return False, "Request timed out."
    except Exception as e:
        return False, str(e)


def export_to_trello(
    sprint_plan: dict,
    trello_list_id: str,
    trello_board_id: str | None = None,
    trello_api_key: str | None = None,
    trello_api_token: str | None = None,
    card_prefix: str | None = None,
    default_due_date: str | None = None,
) -> tuple[bool, dict | str]:
    """
    Export a generated sprint plan to Trello.
    Returns (success, response_or_error_message)
    """
    try:
        payload = {
            "sprint_plan": sprint_plan,
            "trello_list_id": trello_list_id,
            "trello_board_id": trello_board_id,
            "trello_api_key": trello_api_key,
            "trello_api_token": trello_api_token,
            "card_prefix": card_prefix,
            "default_due_date": default_due_date,
        }
        response = requests.post(
            f"{BASE_URL}/api/export-trello",
            json=payload,
            timeout=TIMEOUT,
        )
        payload = response.json()

        if payload.get("success"):
            return True, payload.get("data")
        else:
            return False, payload.get("error", "Failed to export sprint to Trello")
    except requests.exceptions.ConnectionError:
        return False, "Cannot connect to backend. Make sure API server is running at " + BASE_URL
    except requests.exceptions.Timeout:
        return False, "Request timed out."
    except Exception as e:
        return False, str(e)

