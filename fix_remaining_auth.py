#!/usr/bin/env python3
"""Add remaining auth headers to specific test methods"""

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

    # Look for the pattern in test_get_*_stats and test_full_*_workflow methods
    # These have client.post calls without headers inside a with patch
    lines = content.split('\n')
    i = 0
    while i < len(lines):
        line = lines[i]
        # Check if we're in a stats or workflow test method
        if 'def test_get_' in line or 'def test_full_' in line:
            # Look ahead for client.post without headers
            j = i
            while j < len(lines) and 'assert' not in lines[j]:
                if 'client.post(' in lines[j] and 'headers=' not in lines[j]:
                    # Found it - look for the closing brace
                    k = j
                    brace_count = 0
                    while k < len(lines):
                        brace_count += lines[k].count('{') - lines[k].count('}')
                        if '),' in lines[k] and brace_count == 0:
                            # Add headers before closing
                            lines[k] = lines[k].replace('),', ', headers={"Authorization": f"Bearer {service_token}"})')
                            break
                        k += 1
                    break
                j += 1
        i += 1

    with open(api_file, 'w') as f:
        f.write('\n'.join(lines))

    print(f"Fixed {api_file}")
