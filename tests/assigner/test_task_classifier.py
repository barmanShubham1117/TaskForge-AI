from agents.assigner.task_classifier import TaskClassifier


def classify(text):
    return TaskClassifier().classify(text)


def test_nextjs_react_signup_task_is_frontend():
    result = classify("Implement React signup and login flow with embedded Next.js components")

    assert result.primary_category == "frontend"


def test_fastapi_auth_endpoint_task_is_backend():
    result = classify("Build FastAPI auth endpoint with JWT token validation middleware")

    assert result.primary_category == "backend"


def test_playwright_e2e_task_is_qa():
    result = classify("Create Playwright e2e tests for payment happy path and failure path")

    assert result.primary_category == "qa"


def test_azure_key_vault_secrets_task_is_devops_or_cloud():
    result = classify("Configure Azure Key Vault secrets for CI/CD deployment pipeline")

    assert result.primary_category in {"devops", "cloud"}


def test_webhook_signature_task_is_backend():
    result = classify("Implement webhook endpoint with signature verification and idempotency")

    assert result.primary_category == "backend"


def test_pci_compliance_review_task_is_security():
    result = classify("Perform PCI compliance and security review for payment flow")

    assert result.primary_category == "security"


def test_mixed_frontend_backend_task_is_full_stack():
    result = classify("Build React checkout UI that calls backend API endpoint for order creation")

    assert result.primary_category == "full_stack"


def test_unknown_vague_task_is_unknown():
    result = classify("Coordinate miscellaneous follow up items")

    assert result.primary_category == "unknown"
