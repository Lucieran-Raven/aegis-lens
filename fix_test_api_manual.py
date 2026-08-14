#!/usr/bin/env python3
"""Manual fix for test_api.py - add auth headers carefully"""

import re

api_file = "C:/Users/HP/Downloads/aegis-lens-main/packages/agents/tests/test_api.py"
with open(api_file, 'r') as f:
    content = f.read()

# Add service_token parameter to tests that need it
content = re.sub(
    r'def test_execute_agent_invalid_config\(self, client\)',
    r'def test_execute_agent_invalid_config(self, client, service_token)',
    content
)

content = re.sub(
    r'def test_execute_agent_priority_variations\(self, client, mock_agent\)',
    r'def test_execute_agent_priority_variations(self, client, mock_agent, service_token)',
    content
)

content = re.sub(
    r'def test_list_agents_empty\(self, client\)',
    r'def test_list_agents_empty(self, client, service_token)',
    content
)

content = re.sub(
    r'def test_list_agents_with_registered\(self, client, mock_agent\)',
    r'def test_list_agents_with_registered(self, client, mock_agent, service_token)',
    content
)

content = re.sub(
    r'def test_get_agent_stats\(self, client, mock_agent\)',
    r'def test_get_agent_stats(self, client, mock_agent, service_token)',
    content
)

content = re.sub(
    r'def test_get_agent_stats_not_found\(self, client\)',
    r'def test_get_agent_stats_not_found(self, client, service_token)',
    content
)

content = re.sub(
    r'def test_reset_agent_stats\(self, client, mock_agent\)',
    r'def test_reset_agent_stats(self, client, mock_agent, admin_token)',
    content
)

content = re.sub(
    r'def test_reset_agent_stats_not_found\(self, client\)',
    r'def test_reset_agent_stats_not_found(self, client, admin_token)',
    content
)

# Add auth headers to client.post calls - only for execute endpoint
content = re.sub(
    r'response = client\.post\("/execute", json=request\)',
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
    r'response = client\.get\("/agents/test_agent/stats"\)',
    r'response = client.get("/agents/test_agent/stats", headers={"Authorization": f"Bearer {service_token}"})',
    content
)

content = re.sub(
    r'response = client\.get\("/agents/non_existent/stats"\)',
    r'response = client.get("/agents/non_existent/stats", headers={"Authorization": f"Bearer {service_token}"})',
    content
)

# Add auth headers to reset endpoint
content = re.sub(
    r'response = client\.post\("/agents/test_agent/reset"\)',
    r'response = client.post("/agents/test_agent/reset", headers={"Authorization": f"Bearer {admin_token}"})',
    content
)

content = re.sub(
    r'response = client\.post\("/agents/non_existent/reset"\)',
    r'response = client.post("/agents/non_existent/reset", headers={"Authorization": f"Bearer {admin_token}"})',
    content
)

with open(api_file, 'w') as f:
    f.write(content)

print("Fixed test_api.py")
