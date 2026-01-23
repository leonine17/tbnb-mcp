#!/bin/bash
# Test script for MCP server using curl

BASE_URL="${1:-http://localhost:8090}"

echo "Testing MCP Server at: $BASE_URL"
echo "=================================="
echo ""

# Test 1: Health Check
echo "1. Testing /health endpoint..."
curl -s "$BASE_URL/health" | jq . || echo "Response: $(curl -s $BASE_URL/health)"
echo ""
echo ""

# Test 2: List Tools (JSON-RPC format)
echo "2. Testing /mcp/v1/tools (JSON-RPC 2.0 format)..."
curl -s -X POST "$BASE_URL/mcp/v1/tools" \
  -H "Content-Type: application/json" \
  -d '{
    "jsonrpc": "2.0",
    "id": 1,
    "method": "tools/list"
  }' | jq . || curl -s -X POST "$BASE_URL/mcp/v1/tools" \
  -H "Content-Type: application/json" \
  -d '{
    "jsonrpc": "2.0",
    "id": 1,
    "method": "tools/list"
  }'
echo ""
echo ""

# Test 3: List Tools (Simplified format)
echo "3. Testing /mcp/v1/tools (simplified format)..."
curl -s -X POST "$BASE_URL/mcp/v1/tools" \
  -H "Content-Type: application/json" \
  -d '{}' | jq . || curl -s -X POST "$BASE_URL/mcp/v1/tools" \
  -H "Content-Type: application/json" \
  -d '{}'
echo ""
echo ""

# Test 4: Call Tool (JSON-RPC format)
echo "4. Testing /mcp/v1/tools/call (JSON-RPC 2.0 format)..."
echo "Note: This will test with sample data - verification may fail"
curl -s -X POST "$BASE_URL/mcp/v1/tools/call" \
  -H "Content-Type: application/json" \
  -d '{
    "jsonrpc": "2.0",
    "id": 1,
    "method": "tools/call",
    "params": {
      "name": "issue_tbnb",
      "arguments": {
        "github_username": "octocat",
        "wallet_address": "0x1234567890123456789012345678901234567890",
        "builder_id": "test-user",
        "channel": "web"
      }
    }
  }' | jq . || curl -s -X POST "$BASE_URL/mcp/v1/tools/call" \
  -H "Content-Type: application/json" \
  -d '{
    "jsonrpc": "2.0",
    "id": 1,
    "method": "tools/call",
    "params": {
      "name": "issue_tbnb",
      "arguments": {
        "github_username": "octocat",
        "wallet_address": "0x1234567890123456789012345678901234567890",
        "builder_id": "test-user",
        "channel": "web"
      }
    }
  }'
echo ""
echo ""

echo "=================================="
echo "Tests completed!"

