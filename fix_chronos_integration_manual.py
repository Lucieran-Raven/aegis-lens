#!/usr/bin/env python3
"""Manual fix for chronos integration tests"""

import re

api_file = "C:/Users/HP/Downloads/aegis-lens-main/packages/agents/tests/test_chronos_integration.py"
with open(api_file, 'r') as f:
    content = f.read()

# Add service_token parameter to test methods
content = re.sub(
    r'def test_execute_chronos_via_api\(self, client, chronos_agent\)',
    r'def test_execute_chronos_via_api(self, client, chronos_agent, service_token)',
    content
)

content = re.sub(
    r'def test_execute_chronos_invalid_input\(self, client, chronos_agent\)',
    r'def test_execute_chronos_invalid_input(self, client, chronos_agent, service_token)',
    content
)

content = re.sub(
    r'def test_list_agents_includes_chronos\(self, client, chronos_agent\)',
    r'def test_list_agents_includes_chronos(self, client, chronos_agent, service_token)',
    content
)

content = re.sub(
    r'def test_get_chronos_stats\(self, client, chronos_agent\)',
    r'def test_get_chronos_stats(self, client, chronos_agent, service_token)',
    content
)

content = re.sub(
    r'def test_reset_chronos_stats\(self, client, chronos_agent\)',
    r'def test_reset_chronos_stats(self, client, chronos_agent, admin_token)',
    content
)

content = re.sub(
    r'def test_execute_nonexistent_agent\(self, client\)',
    r'def test_execute_nonexistent_agent(self, client, service_token)',
    content
)

content = re.sub(
    r'def test_full_chronos_workflow\(self, client, chronos_agent\)',
    r'def test_full_chronos_workflow(self, client, chronos_agent, service_token)',
    content
)

# Add auth headers to client.post calls - handle multi-line format
content = re.sub(
    r'response = client\.post\(\s*"/execute",\s*json=\{.*?\},\s*\)',
    r'response = client.post("/execute", json=request, headers={"Authorization": f"Bearer {service_token}"})',
    content,
    flags=re.DOTALL
)

# Add auth headers to client.get calls
content = re.sub(
    r'response = client\.get\("/agents"\)',
    r'response = client.get("/agents", headers={"Authorization": f"Bearer {service_token}"})',
    content
)

content = re.sub(
    r'response = client\.get\("/agents/chronos_integration/stats"\)',
    r'response = client.get("/agents/chronos_integration/stats", headers={"Authorization": f"Bearer {service_token}"})',
    content
)

# Add auth headers to reset endpoint
content = re.sub(
    r'response = client\.post\("/agents/chronos_integration/reset"\)',
    r'response = client.post("/agents/chronos_integration/reset", headers={"Authorization": f"Bearer {admin_token}"})',
    content
)

with open(api_file, 'w') as f:
    f.write(content)

print("Fixed test_chronos_integration.py")
