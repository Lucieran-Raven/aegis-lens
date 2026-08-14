#!/usr/bin/env python3
"""Manual fix for iris integration tests"""

import re

api_file = "C:/Users/HP/Downloads/aegis-lens-main/packages/agents/tests/test_iris_integration.py"
with open(api_file, 'r') as f:
    content = f.read()

# Add auth imports if not present
if 'from packages.common.auth import create_access_token' not in content:
    content = re.sub(
        r'(from src\.base import AgentConfig)',
        r'import sys\nimport os\n\n# Add common module to path\nsys.path.append(os.path.join(os.path.dirname(__file__), "../../.."))\nfrom packages.common.auth import create_access_token\n\n\1',
        content
    )

# Add auth fixtures if not present
if 'def service_token()' not in content:
    content = re.sub(
        r'(@pytest.fixture\s+def iris_agent\(\)):',
        r'@pytest.fixture\ndef service_token():\n    return create_access_token("test_service", "service")\n\n@pytest.fixture\ndef admin_token():\n    return create_access_token("test_admin", "admin")\n\n\n\1:',
        content
    )

# Add service_token parameter to test methods
content = re.sub(
    r'def test_execute_iris_via_api\(self, client, iris_agent\)',
    r'def test_execute_iris_via_api(self, client, iris_agent, service_token)',
    content
)

content = re.sub(
    r'def test_execute_iris_invalid_input\(self, client, iris_agent\)',
    r'def test_execute_iris_invalid_input(self, client, iris_agent, service_token)',
    content
)

content = re.sub(
    r'def test_list_agents_includes_iris\(self, client, iris_agent\)',
    r'def test_list_agents_includes_iris(self, client, iris_agent, service_token)',
    content
)

content = re.sub(
    r'def test_get_iris_stats\(self, client, iris_agent\)',
    r'def test_get_iris_stats(self, client, iris_agent, service_token)',
    content
)

content = re.sub(
    r'def test_reset_iris_stats\(self, client, iris_agent\)',
    r'def test_reset_iris_stats(self, client, iris_agent, admin_token)',
    content
)

content = re.sub(
    r'def test_execute_nonexistent_agent\(self, client\)',
    r'def test_execute_nonexistent_agent(self, client, service_token)',
    content
)

content = re.sub(
    r'def test_full_iris_workflow\(self, client, iris_agent\)',
    r'def test_full_iris_workflow(self, client, iris_agent, service_token)',
    content
)

# Add auth headers to client.post calls
content = re.sub(
    r'response = client\.post\(\s*"/execute",\s*json=request,\s*\)',
    r'response = client.post("/execute", json=request, headers={"Authorization": f"Bearer {service_token}"})',
    content
)

# Add auth headers to client.get calls
content = re.sub(
    r'response = client\.get\("/agents"\)',
    r'response = client.get("/agents", headers={"Authorization": f"Bearer {service_token}"})',
    content
)

content = re.sub(
    r'response = client\.get\("/agents/iris_integration/stats"\)',
    r'response = client.get("/agents/iris_integration/stats", headers={"Authorization": f"Bearer {service_token}"})',
    content
)

# Add auth headers to reset endpoint
content = re.sub(
    r'response = client\.post\("/agents/iris_integration/reset"\)',
    r'response = client.post("/agents/iris_integration/reset", headers={"Authorization": f"Bearer {admin_token}"})',
    content
)

with open(api_file, 'w') as f:
    f.write(content)

print("Fixed test_iris_integration.py")
