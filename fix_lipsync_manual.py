#!/usr/bin/env python3
"""Manual fix for lipsync stats tests"""

import re

api_file = "C:/Users/HP/Downloads/aegis-lens-main/packages/agents/tests/test_lipsync_integration.py"
with open(api_file, 'r') as f:
    content = f.read()

# Add auth to the get_stats and reset_stats client.post calls
lines = content.split('\n')
i = 0
while i < len(lines):
    line = lines[i]
    
    # Find get_lipsync_stats method
    if 'def test_get_lipsync_stats(self, client, lipsync_agent, service_token):' in line:
        # Look for the client.post within this method
        j = i + 1
        method_indent = len(line) - len(line.lstrip())
        while j < len(lines) and (lines[j].strip() == '' or len(lines[j]) - len(lines[j].lstrip()) > method_indent):
            if 'client.post(' in lines[j] and 'headers=' not in lines[j]:
                k = j
                brace_count = lines[j].count('{') - lines[j].count('}')
                while k < len(lines) and brace_count != 0:
                    k += 1
                    brace_count += lines[k].count('{') - lines[k].count('}')
                if '),' in lines[k]:
                    lines[k] = lines[k].replace('),', ', headers={"Authorization": f"Bearer {service_token}"})')
                    j = k
            j += 1
    
    # Find reset_lipsync_stats method
    elif 'def test_reset_lipsync_stats(self, client, lipsync_agent, admin_token):' in line:
        j = i + 1
        method_indent = len(line) - len(line.lstrip())
        while j < len(lines) and (lines[j].strip() == '' or len(lines[j]) - len(lines[j].lstrip()) > method_indent):
            if 'client.post(' in lines[j] and 'headers=' not in lines[j]:
                k = j
                brace_count = lines[j].count('{') - lines[j].count('}')
                while k < len(lines) and brace_count != 0:
                    k += 1
                    brace_count += lines[k].count('{') - lines[k].count('}')
                if '),' in lines[k]:
                    lines[k] = lines[k].replace('),', ', headers={"Authorization": f"Bearer {admin_token}"})')
                    j = k
            j += 1
    
    i += 1

with open(api_file, 'w') as f:
    f.write('\n'.join(lines))

print("Fixed lipsync stats auth")
