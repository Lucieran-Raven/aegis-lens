#!/usr/bin/env python3
"""Batch fix all integration tests with auth headers"""

import os
import re

def fix_integration_test_file(filepath):
    """Add auth to all HTTP requests in integration test file"""
    with open(filepath, 'r') as f:
        content = f.read()
    
    # Check if auth imports already exist
    if 'from packages.common.auth import create_access_token' in content:
        print(f"SKIPPING {filepath} - auth already imported")
        return
    
    # Add auth imports after regular imports
    import_pattern = r'(from src\..*?\n)'
    replacement = r'\1import sys\nimport os\n\n# Add common module to path\nsys.path.append(os.path.join(os.path.dirname(__file__), \'../../..\'))\nfrom packages.common.auth import create_access_token\n'
    content = re.sub(import_pattern, replacement, content, count=1)
    
    # Add service_token and admin_token fixtures after client fixture
    client_fixture_pattern = r'(@pytest.fixture\s+def client\(\):.*?return TestClient\(app\))'
    replacement = r'\1\n\n@pytest.fixture\ndef service_token():\n    """Create a service role JWT token for testing"""\n    return create_access_token("test_service", "service")\n\n@pytest.fixture\ndef admin_token():\n    """Create an admin role JWT token for testing"""\n    return create_access_token("test_admin", "admin")'
    content = re.sub(client_fixture_pattern, replacement, content, flags=re.DOTALL)
    
    # Add service_token parameter to all test methods
    content = re.sub(r'(def test_\w+\(self, client)(\)', r'\1, service_token\2', content)
    
    # Add auth headers to all client.post calls
    content = re.sub(r'(client\.post\([^)]+\))\)', r'\1, headers={"Authorization": f"Bearer {service_token}"})', content)
    
    # Add auth headers to all client.get calls
    content = re.sub(r'(client\.get\([^)]+\))\)', r'\1, headers={"Authorization": f"Bearer {service_token}"})', content)
    
    # Fix reset endpoints to use admin token
    content = re.sub(r'(def test_.*?reset.*?\(self, client), service_token\)', r'\1, admin_token)', content)
    content = re.sub(r'client\.post\(([^)]+reset[^)]+)\),\s*headers=\{"Authorization": f"Bearer \{service_token\}"\}', r'client.post(\1), headers={"Authorization": f"Bearer {admin_token}"})', content)
    
    with open(filepath, 'w') as f:
        f.write(content)
    
    print(f"FIXED {filepath}")

# Fix all integration test files
integration_files = [
    'packages/agents/tests/test_chronos_integration.py',
    'packages/agents/tests/test_iris_integration.py',
    'packages/agents/tests/test_lipsync_integration.py',
    'packages/agents/tests/test_orchestrator_integration.py',
]

for filepath in integration_files:
    full_path = os.path.join('C:/Users/HP/Downloads/aegis-lens-main', filepath)
    if os.path.exists(full_path):
        fix_integration_test_file(full_path)
    else:
        print(f"FILE NOT FOUND: {full_path}")
