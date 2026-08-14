#!/usr/bin/env python3
"""Fix stats verification calls to use admin_token after reset"""

import re

files = [
    "C:/Users/HP/Downloads/aegis-lens-main/packages/agents/tests/test_chronos_integration.py",
    "C:/Users/HP/Downloads/aegis-lens-main/packages/agents/tests/test_iris_integration.py",
    "C:/Users/HP/Downloads/aegis-lens-main/packages/agents/tests/test_lipsync_integration.py",
]

for api_file in files:
    with open(api_file, 'r') as f:
        content = f.read()

    # Find patterns like: client.get("/agents/xxx/stats", headers={"Authorization": f"Bearer {service_token}"})
    # that appear after a reset and change service_token to admin_token
    # This is tricky - we need to find reset methods and change the subsequent get
    
    lines = content.split('\n')
    i = 0
    while i < len(lines):
        line = lines[i]
        
        # If we're in a reset method and find a stats get with service_token
        if 'def test_reset_' in line:
            # Look ahead for the verify stats section
            j = i + 1
            while j < len(lines) and 'def ' not in lines[j]:
                if '# Verify stats are reset' in lines[j] or '# Verify stats' in lines[j]:
                    # Look for the next client.get
                    k = j + 1
                    while k < len(lines) and 'def ' not in lines[k]:
                        if 'client.get(' in lines[k] and 'service_token' in lines[k]:
                            lines[k] = lines[k].replace('service_token', 'admin_token')
                            break
                        k += 1
                    break
                j += 1
        
        i += 1

    with open(api_file, 'w') as f:
        f.write('\n'.join(lines))

    print(f"Fixed stats verification in {api_file}")
