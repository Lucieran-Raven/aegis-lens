#!/usr/bin/env python3
"""Add missing auth headers to client.post calls that don't have them"""

import re

files = [
    "C:/Users/HP/Downloads/aegis-lens-main/packages/agents/tests/test_chronos_integration.py",
    "C:/Users/HP/Downloads/aegis-lens-main/packages/agents/tests/test_echo_integration.py",
    "C:/Users/HP/Downloads/aegis-lens-main/packages/agents/tests/test_iris_integration.py",
    "C:/Users/HP/Downloads/aegis-lens-main/packages/agents/tests/test_lipsync_integration.py",
]

for api_file in files:
    with open(api_file, 'r') as f:
        content = f.read()

    # Find client.post calls without headers and add them
    # This pattern matches client.post calls that don't already have headers
    lines = content.split('\n')
    in_post_call = False
    brace_count = 0
    modified_lines = []

    for i, line in enumerate(lines):
        if 'client.post(' in line and 'headers=' not in line:
            in_post_call = True
            brace_count = line.count('{') - line.count('}')
            modified_lines.append(line)
        elif in_post_call:
            brace_count += line.count('{') - line.count('}')
            if '),' in line and brace_count == 0:
                # This is the closing line - add headers before the closing paren
                line = line.replace('),', ', headers={"Authorization": f"Bearer {service_token}"})')
                in_post_call = False
            modified_lines.append(line)
        else:
            modified_lines.append(line)

    with open(api_file, 'w') as f:
        f.write('\n'.join(modified_lines))

    print(f"Fixed {api_file}")
