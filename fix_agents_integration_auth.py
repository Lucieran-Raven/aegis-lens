#!/usr/bin/env python3
"""Manual fix for remaining agents integration tests"""

import os
import re

def add_auth_to_test_method(content, method_name, needs_admin=False):
    """Add auth token parameter and headers to a test method"""
    # Add service_token parameter if not present
    if f"def {method_name}(self, client):" in content:
        token_param = "admin_token" if needs_admin else "service_token"
        content = re.sub(
            f"def {method_name}\\(self, client\\):",
            f"def {method_name}(self, client, {token_param}):",
            content
        )
    
    # Add auth headers to client.post calls
    content = re.sub(
        "client\\.post\\(([^)]+)\\)\\)",
        "client.post(\\1, headers={'Authorization': f'Bearer {service_token}'})",
        content
    )
    
    # Add auth headers to client.get calls
    content = re.sub(
        "client\\.get\\(([^)]+)\\)\\)",
        "client.get(\\1, headers={'Authorization': f'Bearer {service_token}'})",
        content
    )
    
    # Fix admin token references
    if needs_admin:
        content = re.sub(
            "Bearer \\{service_token\\}",
            "Bearer {admin_token}",
            content
        )
    
    return content

# Fix chronos integration
chronos_file = "C:/Users/HP/Downloads/aegis-lens-main/packages/agents/tests/test_chronos_integration.py"
with open(chronos_file, 'r') as f:
    chronos_content = f.read()

if "from packages.common.auth import create_access_token" not in chronos_content:
    # Add imports
    chronos_content = re.sub(
        "from src\\.agents\\.chronos_agent import ChronosAgent",
        "from src.agents.chronos_agent import ChronosAgent\nimport sys\nimport os\n\n# Add common module to path\nsys.path.append(os.path.join(os.path.dirname(__file__), '../../..'))\nfrom packages.common.auth import create_access_token",
        chronos_content
    )
    
    # Add fixtures
    chronos_content = re.sub(
        "@pytest.fixture\\s+def client\\(\\):.*?return TestClient\\(app\\)",
        "\\0\n\n@pytest.fixture\ndef service_token():\n    return create_access_token(\"test_service\", \"service\")\n\n@pytest.fixture\ndef admin_token():\n    return create_access_token(\"test_admin\", \"admin\")",
        chronos_content,
        flags=re.DOTALL
    )
    
    # Fix test methods
    chronos_content = add_auth_to_test_method(chronos_content, "test_execute_chronos_via_api")
    chronos_content = add_auth_to_test_method(chronos_content, "test_execute_chronos_invalid_input")
    chronos_content = add_auth_to_test_method(chronos_content, "test_list_agents_includes_chronos")
    chronos_content = add_auth_to_test_method(chronos_content, "test_get_chronos_stats")
    chronos_content = add_auth_to_test_method(chronos_content, "test_reset_chronos_stats", needs_admin=True)
    chronos_content = add_auth_to_test_method(chronos_content, "test_execute_nonexistent_agent")
    chronos_content = add_auth_to_test_method(chronos_content, "test_full_chronos_workflow")
    
    with open(chronos_file, 'w') as f:
        f.write(chronos_content)
    print("Fixed chronos_integration.py")

# Fix iris integration
iris_file = "C:/Users/HP/Downloads/aegis-lens-main/packages/agents/tests/test_iris_integration.py"
with open(iris_file, 'r') as f:
    iris_content = f.read()

if "from packages.common.auth import create_access_token" not in iris_content:
    # Add imports
    iris_content = re.sub(
        "from src\\.agents\\.iris_agent import IrisAgent",
        "from src.agents.iris_agent import IrisAgent\nimport sys\nimport os\n\n# Add common module to path\nsys.path.append(os.path.join(os.path.dirname(__file__), '../../..'))\nfrom packages.common.auth import create_access_token",
        iris_content
    )
    
    # Add fixtures
    iris_content = re.sub(
        "@pytest.fixture\\s+def client\\(\\):.*?return TestClient\\(app\\)",
        "\\0\n\n@pytest.fixture\ndef service_token():\n    return create_access_token(\"test_service\", \"service\")\n\n@pytest.fixture\ndef admin_token():\n    return create_access_token(\"test_admin\", \"admin\")",
        iris_content,
        flags=re.DOTALL
    )
    
    # Fix test methods
    iris_content = add_auth_to_test_method(iris_content, "test_execute_iris_via_api")
    iris_content = add_auth_to_test_method(iris_content, "test_execute_iris_invalid_input")
    iris_content = add_auth_to_test_method(iris_content, "test_list_agents_includes_iris")
    iris_content = add_auth_to_test_method(iris_content, "test_get_iris_stats")
    iris_content = add_auth_to_test_method(iris_content, "test_reset_iris_stats", needs_admin=True)
    iris_content = add_auth_to_test_method(iris_content, "test_execute_nonexistent_agent")
    iris_content = add_auth_to_test_method(iris_content, "test_full_iris_workflow")
    
    with open(iris_file, 'w') as f:
        f.write(iris_content)
    print("Fixed iris_integration.py")

# Fix lipsync integration
lipsync_file = "C:/Users/HP/Downloads/aegis-lens-main/packages/agents/tests/test_lipsync_integration.py"
with open(lipsync_file, 'r') as f:
    lipsync_content = f.read()

if "from packages.common.auth import create_access_token" not in lipsync_content:
    # Add imports
    lipsync_content = re.sub(
        "from src\\.agents\\.lipsync_agent import LipsyncAgent",
        "from src.agents.lipsync_agent import LipsyncAgent\nimport sys\nimport os\n\n# Add common module to path\nsys.path.append(os.path.join(os.path.dirname(__file__), '../../..'))\nfrom packages.common.auth import create_access_token",
        lipsync_content
    )
    
    # Add fixtures
    lipsync_content = re.sub(
        "@pytest.fixture\\s+def client\\(\\):.*?return TestClient\\(app\\)",
        "\\0\n\n@pytest.fixture\ndef service_token():\n    return create_access_token(\"test_service\", \"service\")\n\n@pytest.fixture\ndef admin_token():\n    return create_access_token(\"test_admin\", \"admin\")",
        lipsync_content,
        flags=re.DOTALL
    )
    
    # Fix test methods
    lipsync_content = add_auth_to_test_method(lipsync_content, "test_execute_lipsync_via_api")
    lipsync_content = add_auth_to_test_method(lipsync_content, "test_execute_lipsync_invalid_input")
    lipsync_content = add_auth_to_test_method(lipsync_content, "test_list_agents_includes_lipsync")
    lipsync_content = add_auth_to_test_method(lipsync_content, "test_get_lipsync_stats")
    lipsync_content = add_auth_to_test_method(lipsync_content, "test_reset_lipsync_stats", needs_admin=True)
    lipsync_content = add_auth_to_test_method(lipsync_content, "test_execute_nonexistent_agent")
    lipsync_content = add_auth_to_test_method(lipsync_content, "test_full_lipsync_workflow")
    
    with open(lipsync_file, 'w') as f:
        f.write(lipsync_content)
    print("Fixed lipsync_integration.py")

# Fix orchestrator integration
orchestrator_file = "C:/Users/HP/Downloads/aegis-lens-main/packages/agents/tests/test_orchestrator_integration.py"
with open(orchestrator_file, 'r') as f:
    orchestrator_content = f.read()

if "from packages.common.auth import create_access_token" not in orchestrator_content:
    # Add imports
    orchestrator_content = re.sub(
        "from src\\.orchestrator\\.AgentOrchestrator",
        "from src.orchestrator.AgentOrchestrator\nimport sys\nimport os\n\n# Add common module to path\nsys.path.append(os.path.join(os.path.dirname(__file__), '../../..'))\nfrom packages.common.auth import create_access_token",
        orchestrator_content
    )
    
    # Add fixtures
    orchestrator_content = re.sub(
        "@pytest.fixture\\s+def client\\(\\):.*?return TestClient\\(app\\)",
        "\\0\n\n@pytest.fixture\ndef service_token():\n    return create_access_token(\"test_service\", \"service\")",
        orchestrator_content,
        flags=re.DOTALL
    )
    
    # Fix test methods
    orchestrator_content = add_auth_to_test_method(orchestrator_content, "test_orchestrator_via_api")
    orchestrator_content = add_auth_to_test_method(orchestrator_content, "test_list_all_agents")
    
    with open(orchestrator_file, 'w') as f:
        f.write(orchestrator_content)
    print("Fixed orchestrator_integration.py")

print("All agents integration tests fixed")
