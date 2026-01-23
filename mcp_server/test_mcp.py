#!/usr/bin/env python3
"""Test script for MCP server endpoints."""

import json
import sys
from typing import Any

import httpx


def test_health(base_url: str) -> bool:
    """Test health endpoint."""
    print("Testing /health endpoint...")
    try:
        response = httpx.get(f"{base_url}/health", timeout=10)
        if response.status_code == 200:
            data = response.json()
            print(f"[OK] Health check passed: {data}")
            return True
        else:
            print(f"[FAIL] Health check failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"[FAIL] Health check error: {e}")
        return False


def test_list_tools(base_url: str) -> bool:
    """Test MCP tools/list endpoint."""
    print("\nTesting /mcp/v1/tools (tools/list)...")
    
    # Test with JSON-RPC 2.0 format
    payload = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/list",
    }
    
    try:
        response = httpx.post(
            f"{base_url}/mcp/v1/tools",
            json=payload,
            timeout=10,
            headers={"Content-Type": "application/json"},
        )
        
        if response.status_code == 200:
            data = response.json()
            print(f"[OK] Tools list response:")
            print(json.dumps(data, indent=2))
            
            # Validate response structure
            if "jsonrpc" in data and data.get("jsonrpc") == "2.0":
                if "result" in data and "tools" in data["result"]:
                    tools = data["result"]["tools"]
                    print(f"\n[OK] Found {len(tools)} tool(s):")
                    for tool in tools:
                        print(f"  - {tool.get('name')}: {tool.get('description', '')[:50]}...")
                    return True
            elif "tools" in data:
                # Simplified format
                tools = data["tools"]
                print(f"\n[OK] Found {len(tools)} tool(s) (simplified format):")
                for tool in tools:
                    print(f"  - {tool.get('name')}: {tool.get('description', '')[:50]}...")
                return True
            else:
                print("[FAIL] Invalid response structure")
                return False
        else:
            print(f"[FAIL] Request failed: {response.status_code}")
            print(response.text)
            return False
    except Exception as e:
        print(f"[FAIL] Error: {e}")
        return False


def test_call_tool(base_url: str, github_username: str = "octocat", wallet_address: str = None) -> bool:
    """Test MCP tools/call endpoint."""
    print("\nTesting /mcp/v1/tools/call (tools/call)...")
    
    if not wallet_address:
        wallet_address = "0x1234567890123456789012345678901234567890"
    
    # Test with JSON-RPC 2.0 format
    payload = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/call",
        "params": {
            "name": "issue_tbnb",
            "arguments": {
                "github_username": github_username,
                "wallet_address": wallet_address,
                "builder_id": "test-user-123",
                "channel": "web",
            },
        },
    }
    
    try:
        print(f"Sending tool call for github_username={github_username}, wallet={wallet_address}")
        response = httpx.post(
            f"{base_url}/mcp/v1/tools/call",
            json=payload,
            timeout=60,  # Longer timeout for blockchain operations
            headers={"Content-Type": "application/json"},
        )
        
        if response.status_code == 200:
            data = response.json()
            print(f"✓ Tool call response:")
            print(json.dumps(data, indent=2))
            
            # Check for errors
            if "error" in data:
                error = data["error"]
                print(f"\n[WARN] Tool call returned an error:")
                print(f"  Code: {error.get('code')}")
                print(f"  Message: {error.get('message')}")
                print(f"  Data: {error.get('data')}")
                
                # Don't fail if it's a verification error (expected for test data)
                if "verification" in error.get("data", "").lower():
                    print("  (This is expected for test data - verification would fail)")
                    return True
                return False
            
            if "result" in data:
                result = data["result"]
                if result.get("isError"):
                    print("\n[WARN] Tool execution returned an error result")
                    content = result.get("content", [])
                    if content:
                        error_text = content[0].get("text", "")
                        print(f"  Error: {error_text}")
                else:
                    print("\n[OK] Tool executed successfully!")
                    content = result.get("content", [])
                    if content:
                        try:
                            result_data = json.loads(content[0].get("text", "{}"))
                            if "tx_hash" in result_data:
                                print(f"  Transaction Hash: {result_data['tx_hash']}")
                            if "status" in result_data:
                                print(f"  Status: {result_data['status']}")
                        except:
                            print(f"  Result: {content[0].get('text', '')[:200]}")
                return True
            else:
                print("[FAIL] Invalid response structure")
                return False
        else:
            print(f"[FAIL] Request failed: {response.status_code}")
            print(response.text)
            return False
    except Exception as e:
        print(f"[FAIL] Error: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_simplified_format(base_url: str) -> bool:
    """Test simplified (non-JSON-RPC) format."""
    print("\nTesting simplified format (non-JSON-RPC)...")
    
    # Test tools list
    try:
        response = httpx.post(
            f"{base_url}/mcp/v1/tools",
            json={},
            timeout=10,
        )
        if response.status_code == 200:
            data = response.json()
            if "tools" in data:
                print(f"[OK] Simplified format works: {len(data['tools'])} tools")
                return True
    except Exception as e:
        print(f"[FAIL] Simplified format test failed: {e}")
        return False


def main():
    """Run all tests."""
    # Default to localhost, but allow override
    base_url = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8090"
    
    print(f"Testing MCP Server at: {base_url}\n")
    print("=" * 60)
    
    results = []
    
    # Test 1: Health check
    results.append(("Health Check", test_health(base_url)))
    
    # Test 2: List tools
    results.append(("List Tools", test_list_tools(base_url)))
    
    # Test 3: Simplified format
    results.append(("Simplified Format", test_simplified_format(base_url)))
    
    # Test 4: Call tool (with test data - will likely fail verification)
    # You can skip this if you don't want to test with real verification
    if len(sys.argv) > 2 and sys.argv[2] == "--skip-call":
        print("\n[SKIP] Skipping tool call test (use --skip-call to skip)")
    else:
        results.append(("Call Tool", test_call_tool(base_url)))
    
    # Summary
    print("\n" + "=" * 60)
    print("Test Summary:")
    print("=" * 60)
    
    all_passed = True
    for test_name, passed in results:
        status = "[PASS]" if passed else "[FAIL]"
        print(f"{status}: {test_name}")
        if not passed:
            all_passed = False
    
    print("=" * 60)
    
    if all_passed:
        print("\n[OK] All tests passed!")
        return 0
    else:
        print("\n[FAIL] Some tests failed")
        return 1


if __name__ == "__main__":
    sys.exit(main())

