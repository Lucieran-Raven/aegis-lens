#!/usr/bin/env python3
"""Fix echo integration tests with auth headers"""

import re

echo_file = "C:/Users/HP/Downloads/aegis-lens-main/packages/agents/tests/test_echo_integration.py"
with open(echo_file, 'r') as f:
    content = f.read()

# Add imports if not present
if "from packages.common.auth import create_access_token" not in content:
    content = re.sub(
        "from src.base import AgentConfig",
        "from src.base import AgentConfig\nimport sys\nimport os\n\n# Add common module to path\nsys.path.append(os.path.join(os.path.dirname(__file__), '../../..'))\nfrom packages.common.auth import create_access_token",
        content
    )

# Add fixtures if not present
if "def service_token():" not in content:
    content = re.sub(
        r'@pytest\.fixture\s+def client\(\):.*?return TestClient\(app\)',
        '\\0\n\n@pytest.fixture\ndef service_token():\n    return create_access_token("test_service", "service")\n\n@pytest.fixture\ndef admin_token():\n    return create_access_token("test_admin", "admin")',
        content,
        flags=re.DOTALL
    )

# Add service_token parameter to test methods
content = re.sub(
    'def test_execute_echo_via_api\\(self, client, echo_agent\\)',
    'def test_execute_echo_via_api(self, client, echo_agent, service_token)',
    content
)

content = re.sub(
    'def test_execute_echo_invalid_input\\(self, client, echo_agent\\)',
    'def test_execute_echo_invalid_input(self, client, echo_agent, service_token)',
    content
)

content = re.sub(
    'def test_list_agents_includes_echo\\(self, client, echo_agent\\)',
    'def test_list_agents_includes_echo(self, client, echo_agent, service_token)',
    content
)

content = re.sub(
    'def test_get_echo_stats\\(self, client, echo_agent\\)',
    'def test_get_echo_stats(self, client, echo_agent, service_token)',
    content
)

content = re.sub(
    'def test_reset_echo_stats\\(self, client, echo_agent\\)',
    'def test_reset_echo_stats(self, client, echo_agent, admin_token)',
    content
)

content = re.sub(
    'def test_execute_nonexistent_agent\\(self, client\\)',
    'def test_execute_nonexistent_agent(self, client, service_token)',
    content
)

content = re.sub(
    'def test_full_echo_workflow\\(self, client, echo_agent\\)',
    'def test_full_echo_workflow(self, client, echo_agent, service_token)',
    content
)

# Add auth headers to client.post calls
content = re.sub(
    'client\\.post\\(([^)]+)\\)\\)',
    'client.post(\\1, headers={"Authorization": f"Bearer {service_token}"})',
    content
)

# Add auth headers to client.get calls
content = re.sub(
    'client\\.get\\(([^)]+)\\)\\)',
    'client.get(\\1, headers={"Authorization": f"Bearer {service_token}"})',
    content
)

# Fix admin token references for reset stats
content = re.sub(
    'Bearer \\{service_token\\}.*?reset_echo_stats',
    'Bearer {admin_token}',
    content,
    flags=re.DOTALL
)

with open(echo_file, 'w') as f:
    f.write(content)

print("Fixed echo integration tests")
