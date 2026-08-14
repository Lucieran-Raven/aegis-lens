#!/usr/bin/env python3
"""Add remaining auth headers to orchestrator integration"""

import re

api_file = "C:/Users/HP/Downloads/aegis-lens-main/packages/agents/tests/test_orchestrator_integration.py"
with open(api_file, 'r') as f:
    content = f.read()

# Look for client.post calls without headers
lines = content.split('\n')
i = 0
while i < len(lines):
    line = lines[i]
    if 'client.post(' in line and 'headers=' not in line:
        # Look for the closing brace
        j = i
        brace_count = 0
        while j < len(lines):
            brace_count += lines[j].count('{') - lines[j].count('}')
            if '),' in lines[j] and brace_count == 0:
                # Add headers before closing
                lines[j] = lines[j].replace('),', ', headers={"Authorization": f"Bearer {service_token}"})')
                break
            j += 1
    i += 1

with open(api_file, 'w') as f:
    f.write('\n'.join(lines))

print(f"Fixed {api_file}")
