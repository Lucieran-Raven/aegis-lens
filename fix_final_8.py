#!/usr/bin/env python3
"""Fix the final 8 test failures"""

import re

# File, method, token_type to use
fixes = [
    ("C:/Users/HP/Downloads/aegis-lens-main/packages/agents/tests/test_lipsync_integration.py", "test_get_lipsync_stats", "service_token"),
    ("C:/Users/HP/Downloads/aegis-lens-main/packages/agents/tests/test_lipsync_integration.py", "test_reset_lipsync_stats", "admin_token"),
    ("C:/Users/HP/Downloads/aegis-lens-main/packages/agents/tests/test_chronos_integration.py", "test_full_chronos_workflow", "service_token"),
    ("C:/Users/HP/Downloads/aegis-lens-main/packages/agents/tests/test_echo_integration.py", "test_full_echo_workflow", "service_token"),
    ("C:/Users/HP/Downloads/aegis-lens-main/packages/agents/tests/test_iris_integration.py", "test_full_iris_workflow", "service_token"),
    ("C:/Users/HP/Downloads/aegis-lens-main/packages/agents/tests/test_lipsync_integration.py", "test_full_lipsync_workflow", "service_token"),
    ("C:/Users/HP/Downloads/aegis-lens-main/packages/agents/tests/test_orchestrator_integration.py", "test_orchestrator_via_api", "service_token"),
    ("C:/Users/HP/Downloads/aegis-lens-main/packages/agents/tests/test_orchestrator_integration.py", "test_list_all_agents", "service_token"),
]

for api_file, method_name, token_type in fixes:
    with open(api_file, 'r') as f:
        content = f.read()

    # Find the method
    method_pattern = rf'def {method_name}\(self, ([^)]+)\):'
    match = re.search(method_pattern, content)
    if not match:
        print(f"Method {method_name} not found in {api_file}")
        continue

    # Get the parameters
    params = match.group(1)

    # Add token parameter if not present
    if token_type not in params:
        content = re.sub(
            method_pattern,
            f'def {method_name}(self, {params}, {token_type}):',
            content
        )

    # Find client.post calls in this method and add headers
    lines = content.split('\n')
    in_method = False
    method_indent = 0
    i = 0
    
    while i < len(lines):
        line = lines[i]
        
        if f'def {method_name}' in line:
            in_method = True
            method_indent = len(line) - len(line.lstrip())
        elif in_method and line.strip() and len(line) - len(line.lstrip()) <= method_indent and not line.strip().startswith('#'):
            in_method = False
        elif in_method and 'client.post(' in line and 'headers=' not in line:
            # Look for closing brace
            j = i
            brace_count = line.count('{') - line.count('}')
            while j < len(lines) and brace_count != 0:
                j += 1
                brace_count += lines[j].count('{') - lines[j].count('}')
            
            if '),' in lines[j]:
                lines[j] = lines[j].replace('),', f', headers={{"Authorization": f"Bearer {{{token_type}}}"}})')
                i = j
        
        i += 1

    with open(api_file, 'w') as f:
        f.write('\n'.join(lines))

    print(f"Fixed {method_name} in {api_file}")
