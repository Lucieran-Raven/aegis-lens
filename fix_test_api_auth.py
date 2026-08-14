#!/usr/bin/env python3
"""Fix test_api.py with auth headers"""

import re

api_file = "C:/Users/HP/Downloads/aegis-lens-main/packages/agents/tests/test_api.py"
with open(api_file, 'r') as f:
    content = f.read()

# Add service_token parameter to test methods that need it
content = re.sub(
    'def test_execute_agent_success\\(self, client, mock_agent\\)',
    'def test_execute_agent_success(self, client, mock_agent, service_token)',
    content
)

content = re.sub(
    'def test_execute_agent_not_found\\(self, client\\)',
    'def test_execute_agent_not_found(self, client, service_token)',
    content
)

content = re.sub(
    'def test_execute_agent_invalid_input\\(self, client, mock_agent\\)',
    'def test_execute_agent_invalid_input(self, client, mock_agent, service_token)',
    content
)

content = re.sub(
    'def test_execute_agent_invalid_config\\(self, client\\)',
    'def test_execute_agent_invalid_config(self, client, service_token)',
    content
)

content = re.sub(
    'def test_execute_agent_priority_variations\\(self, client, mock_agent\\)',
    'def test_execute_agent_priority_variations(self, client, mock_agent, service_token)',
    content
)

content = re.sub(
    'def test_list_agents_empty\\(self, client\\)',
    'def test_list_agents_empty(self, client, service_token)',
    content
)

content = re.sub(
    'def test_list_agents_with_registered\\(self, client, mock_agent\\)',
    'def test_list_agents_with_registered(self, client, mock_agent, service_token)',
    content
)

content = re.sub(
    'def test_get_agent_stats\\(self, client, mock_agent\\)',
    'def test_get_agent_stats(self, client, mock_agent, service_token)',
    content
)

content = re.sub(
    'def test_get_agent_stats_not_found\\(self, client\\)',
    'def test_get_agent_stats_not_found(self, client, service_token)',
    content
)

content = re.sub(
    'def test_reset_agent_stats\\(self, client, mock_agent\\)',
    'def test_reset_agent_stats(self, client, mock_agent, admin_token)',
    content
)

content = re.sub(
    'def test_reset_agent_stats_not_found\\(self, client\\)',
    'def test_reset_agent_stats_not_found(self, client, admin_token)',
    content
)

# Add auth headers to client.post calls
content = re.sub(
    'client\\.post\\("([^"]+)",\\s*json=([^)]+)\\)',
    'client.post("\\1", json=\\2, headers={"Authorization": f"Bearer {service_token}"})',
    content
)

# Add auth headers to client.get calls
content = re.sub(
    'client\\.get\\("([^"]+)"\\)',
    'client.get("\\1", headers={"Authorization": f"Bearer {service_token}"})',
    content
)

# Fix admin token references for reset stats
content = re.sub(
    'Bearer \\{service_token\\}.*?reset_agent_stats',
    'Bearer {admin_token}',
    content,
    flags=re.DOTALL
)

with open(api_file, 'w') as f:
    f.write(content)

print("Fixed test_api.py")
