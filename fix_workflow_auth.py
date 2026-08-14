#!/usr/bin/env python3
"""Fix workflow tests - add missing auth headers"""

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

    # Find workflow methods and add auth to any client.post missing them
    lines = content.split('\n')
    i = 0
    
    while i < len(lines):
        line = lines[i]
        
        # If we're in a workflow method
        if 'def test_full_' in line:
            # Look for client.post without headers within this method
            j = i + 1
            method_indent = len(line) - len(line.lstrip())
            
            while j < len(lines) and (lines[j].strip() == '' or len(lines[j]) - len(lines[j].lstrip()) > method_indent):
                if 'client.post(' in lines[j] and 'headers=' not in lines[j]:
                    # Look for closing brace
                    k = j
                    brace_count = lines[j].count('{') - lines[j].count('}')
                    while k < len(lines) and brace_count != 0:
                        k += 1
                        brace_count += lines[k].count('{') - lines[k].count('}')
                    
                    if '),' in lines[k]:
                        lines[k] = lines[k].replace('),', ', headers={"Authorization": f"Bearer {service_token}"})')
                        j = k
                j += 1
        
        i += 1

    with open(api_file, 'w') as f:
        f.write('\n'.join(lines))

    print(f"Fixed workflow auth in {api_file}")
