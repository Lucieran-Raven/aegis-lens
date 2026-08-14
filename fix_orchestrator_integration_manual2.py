#!/usr/bin/env python3
"""Manual fix for orchestrator integration tests - handle inline json"""

import re

api_file = "C:/Users/HP/Downloads/aegis-lens-main/packages/agents/tests/test_orchestrator_integration.py"
with open(api_file, 'r') as f:
    content = f.read()

# Replace the closing brace with headers for execute calls
content = re.sub(
    r'(response = client\.post\(\s*"/orchestrator/execute",\s*json=\{.*?},\s*\n)\s*\)',
    r'\1            headers={"Authorization": f"Bearer {service_token}"})',
    content,
    flags=re.DOTALL
)

with open(api_file, 'w') as f:
    f.write(content)

print("Fixed test_orchestrator_integration.py")
