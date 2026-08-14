#!/usr/bin/env python3
"""Manual fix for all integration tests - handle inline json"""

import re

files = [
    "C:/Users/HP/Downloads/aegis-lens-main/packages/agents/tests/test_echo_integration.py",
    "C:/Users/HP/Downloads/aegis-lens-main/packages/agents/tests/test_iris_integration.py",
    "C:/Users/HP/Downloads/aegis-lens-main/packages/agents/tests/test_lipsync_integration.py",
    "C:/Users/HP/Downloads/aegis-lens-main/packages/agents/tests/test_orchestrator_integration.py",
]

for api_file in files:
    with open(api_file, 'r') as f:
        content = f.read()

    # Replace the closing brace with headers for execute calls
    content = re.sub(
        r'(response = client\.post\(\s*"/execute",\s*json=\{.*?},\s*\n)\s*\)',
        r'\1            headers={"Authorization": f"Bearer {service_token}"})',
        content,
        flags=re.DOTALL
    )

    # Handle orchestrator execute endpoint
    content = re.sub(
        r'(response = client\.post\(\s*"/orchestrator/execute",\s*json=\{.*?},\s*\n)\s*\)',
        r'\1            headers={"Authorization": f"Bearer {service_token}"})',
        content,
        flags=re.DOTALL
    )

    with open(api_file, 'w') as f:
        f.write(content)

    print(f"Fixed {api_file}")
