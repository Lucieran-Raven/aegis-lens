#!/usr/bin/env python3
"""Fix all agents integration tests with auth headers"""

import re

def fix_integration_file(filepath, agent_name):
    with open(filepath, 'r') as f:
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
        f'def test_execute_{agent_name.lower()}_via_api\\(self, client, {agent_name.lower()}_agent\\)',
        f'def test_execute_{agent_name.lower()}_via_api(self, client, {agent_name.lower()}_agent, service_token)',
        content
    )
    
    content = re.sub(
        f'def test_execute_{agent_name.lower()}_invalid_input\\(self, client, {agent_name.lower()}_agent\\)',
        f'def test_execute_{agent_name.lower()}_invalid_input(self, client, {agent_name.lower()}_agent, service_token)',
        content
    )
    
    content = re.sub(
        f'def test_list_agents_includes_{agent_name.lower()}\\(self, client, {agent_name.lower()}_agent\\)',
        f'def test_list_agents_includes_{agent_name.lower()}(self, client, {agent_name.lower()}_agent, service_token)',
        content
    )
    
    content = re.sub(
        f'def test_get_{agent_name.lower()}_stats\\(self, client, {agent_name.lower()}_agent\\)',
        f'def test_get_{agent_name.lower()}_stats(self, client, {agent_name.lower()}_agent, service_token)',
        content
    )
    
    content = re.sub(
        f'def test_reset_{agent_name.lower()}_stats\\(self, client, {agent_name.lower()}_agent\\)',
        f'def test_reset_{agent_name.lower()}_stats(self, client, {agent_name.lower()}_agent, admin_token)',
        content
    )
    
    content = re.sub(
        'def test_execute_nonexistent_agent\\(self, client\\)',
        'def test_execute_nonexistent_agent(self, client, service_token)',
        content
    )
    
    content = re.sub(
        f'def test_full_{agent_name.lower()}_workflow\\(self, client, {agent_name.lower()}_agent\\)',
        f'def test_full_{agent_name.lower()}_workflow(self, client, {agent_name.lower()}_agent, service_token)',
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
        f'Bearer \\{{service_token\\}}.*?reset_{agent_name.lower()}_stats',
        f'Bearer {{admin_token}}',
        content,
        flags=re.DOTALL
    )
    
    # Fix orchestrator integration separately
    if "orchestrator" in filepath:
        content = re.sub(
            'def test_orchestrator_via_api\\(self, client\\)',
            'def test_orchestrator_via_api(self, client, service_token)',
            content
        )
        content = re.sub(
            'def test_list_all_agents\\(self, client\\)',
            'def test_list_all_agents(self, client, service_token)',
            content
        )
    
    with open(filepath, 'w') as f:
        f.write(content)
    
    print(f"Fixed {filepath}")

# Fix all integration files
files = [
    ("C:/Users/HP/Downloads/aegis-lens-main/packages/agents/tests/test_iris_integration.py", "Iris"),
    ("C:/Users/HP/Downloads/aegis-lens-main/packages/agents/tests/test_lipsync_integration.py", "Lipsync"),
    ("C:/Users/HP/Downloads/aegis-lens-main/packages/agents/tests/test_orchestrator_integration.py", "orchestrator"),
]

for filepath, agent_name in files:
    fix_integration_file(filepath, agent_name)

print("All agents integration tests fixed")
