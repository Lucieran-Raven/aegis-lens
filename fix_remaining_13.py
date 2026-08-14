#!/usr/bin/env python3
"""Fix the remaining 13 test failures by adding auth headers to specific methods"""

import re

files_and_methods = [
    ("C:/Users/HP/Downloads/aegis-lens-main/packages/agents/tests/test_chronos_integration.py", "test_full_chronos_workflow"),
    ("C:/Users/HP/Downloads/aegis-lens-main/packages/agents/tests/test_iris_integration.py", "test_get_iris_stats"),
    ("C:/Users/HP/Downloads/aegis-lens-main/packages/agents/tests/test_iris_integration.py", "test_reset_iris_stats"),
    ("C:/Users/HP/Downloads/aegis-lens-main/packages/agents/tests/test_iris_integration.py", "test_full_iris_workflow"),
    ("C:/Users/HP/Downloads/aegis-lens-main/packages/agents/tests/test_lipsync_integration.py", "test_get_lipsync_stats"),
    ("C:/Users/HP/Downloads/aegis-lens-main/packages/agents/tests/test_lipsync_integration.py", "test_reset_lipsync_stats"),
    ("C:/Users/HP/Downloads/aegis-lens-main/packages/agents/tests/test_lipsync_integration.py", "test_full_lipsync_workflow"),
    ("C:/Users/HP/Downloads/aegis-lens-main/packages/agents/tests/test_orchestrator_integration.py", "test_orchestrator_via_api"),
    ("C:/Users/HP/Downloads/aegis-lens-main/packages/agents/tests/test_orchestrator_integration.py", "test_list_all_agents"),
]

for api_file, method_name in files_and_methods:
    with open(api_file, 'r') as f:
        content = f.read()

    # Find the method definition
    method_pattern = rf'def {method_name}\(self, client[^)]*\):'
    if not re.search(method_pattern, content):
        print(f"Method {method_name} not found in {api_file}")
        continue

    # Find all client.post calls within this method and add headers if missing
    lines = content.split('\n')
    in_method = False
    method_indent = 0
    i = 0
    
    while i < len(lines):
        line = lines[i]
        
        # Check if we're entering the target method
        if f'def {method_name}' in line:
            in_method = True
            method_indent = len(line) - len(line.lstrip())
        
        # Check if we're leaving the method (same or less indentation)
        elif in_method and line.strip() and len(line) - len(line.lstrip()) <= method_indent and not line.strip().startswith('#'):
            in_method = False
        
        # If we're in the method, find client.post without headers
        elif in_method and 'client.post(' in line and 'headers=' not in line:
            # Look ahead for the closing brace
            j = i
            brace_count = line.count('{') - line.count('}')
            while j < len(lines) and brace_count != 0:
                j += 1
                brace_count += lines[j].count('{') - lines[j].count('}')
            
            # Add headers before the closing paren
            if '),' in lines[j]:
                lines[j] = lines[j].replace('),', ', headers={"Authorization": f"Bearer {service_token}"})')
                i = j  # Skip ahead
        
        i += 1

    with open(api_file, 'w') as f:
        f.write('\n'.join(lines))

    print(f"Fixed {method_name} in {api_file}")
