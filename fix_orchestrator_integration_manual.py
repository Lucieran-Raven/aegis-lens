#!/usr/bin/env python3
"""Manual fix for orchestrator integration tests"""

import re

api_file = "C:/Users/HP/Downloads/aegis-lens-main/packages/agents/tests/test_orchestrator_integration.py"
with open(api_file, 'r') as f:
    content = f.read()

# Add auth imports if not present
if 'from packages.common.auth import create_access_token' not in content:
    content = re.sub(
        r'(from src\.orchestrator import AgentOrchestrator)',
        r'import sys\nimport os\n\n# Add common module to path\nsys.path.append(os.path.join(os.path.dirname(__file__), "../../.."))\nfrom packages.common.auth import create_access_token\n\n\1',
        content
    )

# Add auth fixtures if not present
if 'def service_token()' not in content:
    content = re.sub(
        r'(class TestOrchestratorWithFastAPI):',
        r'@pytest.fixture\ndef service_token():\n    return create_access_token("test_service", "service")\n\n\1:',
        content
    )

# Add service_token parameter to test methods
content = re.sub(
    r'def test_orchestrator_via_api\(self, client\)',
    r'def test_orchestrator_via_api(self, client, service_token)',
    content
)

content = re.sub(
    r'def test_list_all_agents\(self, client\)',
    r'def test_list_all_agents(self, client, service_token)',
    content
)

# Add auth headers to client.post calls
content = re.sub(
    r'response = client\.post\(\s*"/orchestrator/execute",\s*json=request,\s*\)',
    r'response = client.post("/orchestrator/execute", json=request, headers={"Authorization": f"Bearer {service_token}"})',
    content
)

# Add auth headers to client.get calls
content = re.sub(
    r'response = client\.get\("/agents"\)',
    r'response = client.get("/agents", headers={"Authorization": f"Bearer {service_token}"})',
    content
)

with open(api_file, 'w') as f:
    f.write(content)

print("Fixed test_orchestrator_integration.py")
