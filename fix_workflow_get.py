#!/usr/bin/env python3
"""Fix client.get calls in workflow tests"""

import re

files = [
    "C:/Users/HP/Downloads/aegis-lens-main/packages/agents/tests/test_chronos_integration.py",
    "C:/Users/HP/Downloads/aegis-lens-main/packages/agents/tests/test_iris_integration.py",
    "C:/Users/HP/Downloads/aegis-lens-main/packages/agents/tests/test_lipsync_integration.py",
]

for api_file in files:
    with open(api_file, 'r') as f:
        content = f.read()

    # Find client.get calls in workflow methods and add headers
    lines = content.split('\n')
    i = 0
    
    while i < len(lines):
        line = lines[i]
        
        # If we're in a workflow method
        if 'def test_full_' in line:
            # Look for client.get calls without headers
            j = i + 1
            method_indent = len(line) - len(line.lstrip())
            
            while j < len(lines) and (lines[j].strip() == '' or len(lines[j]) - len(lines[j].lstrip()) > method_indent):
                if 'client.get(' in lines[j] and 'headers=' not in lines[j]:
                    # Add headers before closing paren
                    lines[j] = lines[j].replace(')', ', headers={"Authorization": f"Bearer {service_token}"})')
                j += 1
        
        i += 1

    with open(api_file, 'w') as f:
        f.write('\n'.join(lines))

    print(f"Fixed workflow get calls in {api_file}")
