#!/usr/bin/env python3
"""Fix chronos integration tests with auth headers"""

import re

chronos_file = "C:/Users/HP/Downloads/aegis-lens-main/packages/agents/tests/test_chronos_integration.py"
with open(chronos_file, 'r') as f:
    content = f.read()

# Add service_token parameter to all test methods (except the one that already has it)
content = re.sub(
    r'def test_(execute_chronos_invalid_input|list_agents_includes_chronos|get_chronos_stats|execute_nonexistent_agent)\(self, client, chronos_agent\)',
    r'def test_\1(self, client, chronos_agent, service_token)',
    content
)

# Add admin_token parameter to reset stats test
content = re.sub(
    r'def test_reset_chronos_stats\(self, client, chronos_agent\)',
    r'def test_reset_chronos_stats(self, client, chronos_agent, admin_token)',
    content
)

# Add service_token parameter to end-to-end test
content = re.sub(
    r'def test_full_chronos_workflow\(self, client, chronos_agent\)',
    r'def test_full_chronos_workflow(self, client, chronos_agent, service_token)',
    content
)

# Add auth headers to all client.post calls
content = re.sub(
    r'(client\.post\(\s*"/execute",\s*json=\{[^}]+\},\s*\))\)',
    r'\1, headers={"Authorization": f"Bearer {service_token}"})',
    content,
    flags=re.DOTALL
)

# Add auth headers to client.get calls
content = re.sub(
    r'client\.get\("([^"]+)"\)',
    r'client.get("\1", headers={"Authorization": f"Bearer {service_token}"})',
    content
)

# Fix admin token references in reset stats
content = re.sub(
    r'client\.post\("/agents/chronos_integration/reset",\s*headers=\{"Authorization": f"Bearer \{service_token\}"\}\)',
    r'client.post("/agents/chronos_integration/reset", headers={"Authorization": f"Bearer {admin_token}"})',
    content
)

# Fix the specific case where the execute call in reset stats uses service_token but should use admin_token
content = re.sub(
    r'(client\.post\(\s*"/execute",.*?headers=\{"Authorization": f"Bearer \{service_token\}"\}\))',
    r'\1',
    content,
    flags=re.DOTALL
)

with open(chronos_file, 'w') as f:
    f.write(content)

print("Fixed chronos integration tests")
