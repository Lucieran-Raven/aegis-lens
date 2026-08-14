#!/usr/bin/env python3
"""Fix the final nested client.post in workflow tests"""

import re

files = [
    "C:/Users/HP/Downloads/aegis-lens-main/packages/agents/tests/test_iris_integration.py",
    "C:/Users/HP/Downloads/aegis-lens-main/packages/agents/tests/test_lipsync_integration.py",
]

for api_file in files:
    with open(api_file, 'r') as f:
        content = f.read()

    # Find the specific pattern: client.post with json followed by closing paren without headers
    # This is the second execute call in workflow tests
    lines = content.split('\n')
    i = 0
    
    while i < len(lines):
        line = lines[i]
        
        # Look for the pattern where we have a client.post call that starts a block
        # and then a few lines later has the closing ) without headers
        if 'client.post(' in line and 'headers=' not in line:
            # Check if this is inside a workflow method and a nested with block
            # Look ahead to see if there's a closing ) without headers
            j = i
            brace_count = line.count('{') - line.count('}')
            while j < len(lines) and brace_count != 0:
                j += 1
                brace_count += lines[j].count('{') - lines[j].count('}')
            
            # If we found the closing ) and it doesn't have headers
            if j < len(lines) and '),' in lines[j] and 'headers=' not in lines[j]:
                lines[j] = lines[j].replace('),', ', headers={"Authorization": f"Bearer {service_token}"})')
                i = j
        
        i += 1

    with open(api_file, 'w') as f:
        f.write('\n'.join(lines))

    print(f"Fixed final nested auth in {api_file}")
