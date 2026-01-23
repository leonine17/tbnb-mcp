# tBNB MCP

This repository hosts the experimental architecture and prototype services for a Model Context Protocol (MCP) powered faucet experience.

## Services

### Verification Service (`verification_service/`)
FastAPI service that verifies builders via GitHub API with rate limiting.

#### Configure (Optional)
Create `verification_service/.env` to increase GitHub API rate limits:
```env
GITHUB_TOKEN=ghp_your_personal_access_token_here
```

**Getting a GitHub Token:**
1. Go to https://github.com/settings/tokens
2. Click "Generate new token (classic)"
3. Set expiration and check `read:user` scope
4. Copy the token and add it to `.env`

**Rate Limits:**
- Without token: 60 requests/hour per IP
- With token: 5,000 requests/hour

#### Run locally (PowerShell)
```bash
cd verification_service
python -m venv .venv
.venv\Scripts\activate               # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8080
```

Test the service:
```bash
curl -X POST http://localhost:8080/verify ^
  -H "Content-Type: application/json" ^
  -d "{\"wallet_address\": \"0x1234\", \"github_username\": \"octocat\"}"
```

Expected response:
```json
{
  "wallet_address": "0x1234....",
  "verified": true,
  "confidence": 0.75,
  "reason": "All verification checks passed",
  "github_user_id": 1,
  "repo_count": 8,
  "account_age_days": 5000
}
```

### MCP Server (`mcp_server/`)
MCP (Model Context Protocol) compliant server that validates wallet requests via the verification service and, when approved, submits an actual tBNB transfer via Web3 (BSC testnet by default).

**This server implements the MCP protocol with JSON-RPC 2.0 over HTTP**, enabling agents to discover and execute tools.

#### Configure secrets
Create `mcp_server/.env` (never commit this) with:
```
BSC_RPC_URL=https://data-seed-prebsc-1-s1.bnbchain.org:8545
TREASURY_PRIVATE_KEY=<raw private key OR 12-word mnemonic separated by commas/spaces>
DEFAULT_PAYOUT_AMOUNT=0.01          # optional, defaults to 0.3
PAYOUT_GAS_LIMIT=21000               # optional
VERIFICATION_SERVICE_URL=http://localhost:8080/verify
```

The server will interpret `TREASURY_PRIVATE_KEY` as a mnemonic when it contains multiple words (commas or spaces). Make sure the wallet has enough tBNB to cover both payouts and gas.

#### Run locally (PowerShell)
```bash
cd mcp_server
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8090
```

#### MCP Protocol Endpoints

**1. List Available Tools:**
```bash
# JSON-RPC 2.0 format
curl -X POST http://localhost:8090/mcp/v1/tools \
  -H "Content-Type: application/json" \
  -d '{
    "jsonrpc": "2.0",
    "id": 1,
    "method": "tools/list"
  }'

# Or simplified format (returns tools directly)
curl -X POST http://localhost:8090/mcp/v1/tools \
  -H "Content-Type: application/json" \
  -d '{}'
```

**2. Call a Tool (MCP Protocol):**
```bash
curl -X POST http://localhost:8090/mcp/v1/tools/call \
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
        "builder_id": "user-123",
        "channel": "web"
      }
    }
  }'
```

**3. Simplified Tool Call (Non-JSON-RPC):**
```bash
curl -X POST http://localhost:8090/mcp/v1/tools/call \
  -H "Content-Type: application/json" \
  -d '{
    "name": "issue_tbnb",
    "arguments": {
      "github_username": "octocat",
      "wallet_address": "0x1234567890123456789012345678901234567890",
      "channel": "web"
    }
  }'
```

**Expected MCP Response:**
```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "result": {
    "content": [
      {
        "type": "text",
        "text": "{\n  \"request_id\": \"uuid\",\n  \"status\": \"approved\",\n  \"message\": \"Disbursement submitted to BSC testnet\",\n  \"tx_hash\": \"0x...\",\n  \"verification\": {...}\n}"
      }
    ],
    "isError": false
  }
}
```

#### Legacy REST Endpoint (Backward Compatibility)

The legacy `/requests` endpoint is still available for backward compatibility:

```bash
curl -X POST http://localhost:8090/requests \
  -H "Content-Type: application/json" \
  -d '{
    "builder_id": "user-123",
    "wallet_address": "0x1234",
    "github_username": "octocat",
    "channel": "discord"
  }'
```

#### Available MCP Tools

**`issue_tbnb`** - Request tBNB payout for a verified GitHub user
- **Parameters:**
  - `github_username` (required): GitHub username for verification
  - `wallet_address` (required): BSC wallet address to receive tBNB
  - `builder_id` (optional): Builder identifier
  - `channel` (optional): Support channel (discord, telegram, web)
- **Returns:** Transaction hash and verification details

#### Testing the MCP Server

**Option 1: Using Python Test Script**

```bash
cd mcp_server

# Install test dependencies (if not already installed)
pip install httpx

# Run tests (defaults to http://localhost:8090)
python test_mcp.py

# Test against remote server
python test_mcp.py http://your-ec2-ip:8090

# Skip tool call test (faster, only tests endpoints)
python test_mcp.py http://localhost:8090 --skip-call
```

**Option 2: Using Shell Script (curl)**

```bash
cd mcp_server

# Make script executable
chmod +x test_mcp.sh

# Run tests (defaults to http://localhost:8090)
./test_mcp.sh

# Test against remote server
./test_mcp.sh http://your-ec2-ip:8090
```

**Option 3: Manual Testing with curl**

```bash
# 1. Health check
curl http://localhost:8090/health

# 2. List tools
curl -X POST http://localhost:8090/mcp/v1/tools \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc": "2.0", "id": 1, "method": "tools/list"}'

# 3. Call tool (replace with real GitHub username and wallet)
curl -X POST http://localhost:8090/mcp/v1/tools/call \
  -H "Content-Type: application/json" \
  -d '{
    "jsonrpc": "2.0",
    "id": 1,
    "method": "tools/call",
    "params": {
      "name": "issue_tbnb",
      "arguments": {
        "github_username": "your-github-username",
        "wallet_address": "0xYourWalletAddress"
      }
    }
  }'
```

**Option 4: Using MCP Testing Platform**

1. **URL:** `http://your-ec2-ip:8090/mcp/v1/tools`
2. **Headers:** `Content-Type: application/json`
3. **List Tools Request:**
   ```json
   {
     "jsonrpc": "2.0",
     "id": 1,
     "method": "tools/list"
   }
   ```
4. **Call Tool Request:**
   ```json
   {
     "jsonrpc": "2.0",
     "id": 1,
     "method": "tools/call",
     "params": {
       "name": "issue_tbnb",
       "arguments": {
         "github_username": "test-user",
         "wallet_address": "0x..."
       }
     }
   }
   ```

### LangChain Chat Bot (`langchain_bot/`)
Interactive CLI that role-plays the BNB Support AI. When a builder asks for tBNB, the agent calls the MCP server via a LangChain tool and relays the returned transaction hash.

#### Configure secrets
Create `langchain_bot/.env` with:
```
OPENAI_API_KEY=sk-...
MCP_SERVER_URL=http://127.0.0.1:8090/requests   # or your tunnel URL
```

#### Run locally (PowerShell)
```bash
cd langchain_bot
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python chat.py
```

Keep the verification service and MCP server running. Sample session:
```
builder> hey support, can I get tBNB sent to 0x76c9...15ce?
assistant> Payout approved ... tx_hash=0x...
```

## End-to-End Flow (Sequence)
```mermaid
sequenceDiagram
    participant Builder
    participant Bot as LangChain Bot
    participant OpenAI as OpenAI Chat API
    participant GitHub as GitHub API
    participant MCP as MCP Server
    participant Verify as Verification Service
    participant Chain as BSC Testnet

    Builder->>Bot: "I want tBNB, my GitHub is @username"
    Bot->>OpenAI: Chat completion w/ tool schemas
    OpenAI-->>Bot: Function-call to `issue_tbnb` (github_username, repo_url?)
    Bot->>GitHub: GET /repos/{username}/{repo}/contents/bsc.address
    alt Wallet found in GitHub repo
        GitHub-->>Bot: bsc.address file content (wallet address)
        Bot->>MCP: POST /requests (github_username, wallet_address, builder_id, channel)
        MCP->>Verify: POST /verify (github_username, wallet_address)
        Verify->>GitHub: GET /users/{username} (verify account exists)
        alt GitHub user exists
            GitHub-->>Verify: User data (id, repos, created_at)
            Verify->>Verify: Check: account age >= 30 days
            Verify->>Verify: Check: repo count >= 1
            Verify->>Verify: Check: rate limit (24h cooldown per user_id)
            alt Verification passes
                Verify-->>MCP: { verified: true, github_user_id, confidence }
                MCP->>Chain: Send tBNB transaction (signed)
                Chain-->>MCP: Tx hash / receipt
                MCP->>Verify: POST /record-payout (github_user_id)
                Verify-->>MCP: Payout recorded
                MCP-->>Bot: Approval + tx_hash + verification details
                Bot-->>OpenAI: Tool result / assistant message
                OpenAI-->>Bot: Final LLM reply text
                Bot-->>Builder: Confirmation + tx_hash + verification status
            else Verification fails
                Verify-->>MCP: { verified: false, reason: "Account too new" / "No repos" / "Rate limited" }
                MCP-->>Bot: HTTP 403 - Verification failed + reason
                Bot-->>OpenAI: Tool result (error message)
                OpenAI-->>Bot: Final LLM reply text
                Bot-->>Builder: Error message explaining why verification failed
            end
        else GitHub user not found
            GitHub-->>Verify: 404 Not Found
            Verify-->>MCP: { verified: false, reason: "GitHub account not found" }
            MCP-->>Bot: HTTP 403 - Verification failed
            Bot-->>OpenAI: Tool result (error message)
            OpenAI-->>Bot: Final LLM reply text
            Bot-->>Builder: Error: GitHub account not found
        end
    else Wallet not found in GitHub repo
        GitHub-->>Bot: 404 Not Found (bsc.address file missing)
        Bot-->>OpenAI: Tool result (error: wallet not found)
        OpenAI-->>Bot: Final LLM reply text
        Bot-->>Builder: Error: bsc.address file not found in repository
    end
```

## Verification (Via GitHub)

The verification service performs the following checks:

1. **GitHub Account Exists**: Verifies the GitHub username exists
2. **Repository Count**: Builder must have at least 1 public repository
3. **Account Age**: GitHub account must be at least 30 days old
4. **Rate Limiting**: Each GitHub user can only collect tBNB once per 24 hours

### Database Schema

The verification service uses SQLite to track rate limiting:
- `github_user_id` (INTEGER PRIMARY KEY): GitHub's numeric user ID
- `last_payout_timestamp` (TIMESTAMP): When the user last received tBNB

### API Changes

All requests now require `github_username`:
- **Verification Service**: `POST /verify` expects `github_username` in request body
- **MCP Server**: `POST /requests` expects `github_username` in request body
- **LangChain Bot**: `issue_tbnb` tool now requires `github_username` parameter

### Rate Limiting

Rate limiting is enforced per GitHub user ID (not username), preventing users from bypassing limits by changing usernames. The 24-hour cooldown is checked during verification and recorded after successful payout. 

to prevent users from using multiple repos, the verification service will check in the url, the username, the repos, file name, wallet address and commit hash. data stored in SQL is username, commit hash, wallet address and time stamp.

## Docker Deployment

Both services can be containerized and deployed using Docker. This is recommended for production deployments on AWS EC2 or other cloud platforms.

### Prerequisites

- Docker Engine 20.10+ 
- Docker Compose 2.0+ (optional, for orchestration)

### Quick Start with Docker Compose

1. **Create environment file** (`.env` in project root):
```env
# Required for MCP Server
BSC_RPC_URL=https://data-seed-prebsc-1-s1.bnbchain.org:8545
TREASURY_PRIVATE_KEY=your_private_key_or_mnemonic_here

# Optional
GITHUB_TOKEN=ghp_your_token_here  # For higher GitHub API rate limits
DEFAULT_PAYOUT_AMOUNT=0.3
PAYOUT_GAS_LIMIT=21000
```

2. **Build and start services**:
```bash
docker-compose up -d
```

3. **Check service status**:
```bash
docker-compose ps
docker-compose logs -f
```

4. **Test the services**:
```bash
# Test verification service
curl -X POST http://localhost:8080/verify ^
  -H "Content-Type: application/json" ^
  -d "{\"wallet_address\": \"0x1234\", \"github_username\": \"octocat\"}"

# Test MCP server
curl -X POST http://localhost:8090/requests ^
  -H "Content-Type: application/json" ^
  -d "{\"builder_id\": \"user-123\", \"wallet_address\": \"0x1234\", \"github_username\": \"octocat\", \"channel\": \"discord\"}"
```

### Individual Container Deployment

#### Verification Service

```bash
cd verification_service
docker build -t tbnb-verification-service .

# Run with environment variables
docker run -d \
  --name verification-service \
  -p 8080:8080 \
  -e GITHUB_TOKEN=ghp_your_token_here \
  -v verification_db:/app/data \
  tbnb-verification-service
```

#### MCP Server

```bash
cd mcp_server
docker build -t tbnb-mcp-server .

# Run with environment variables
docker run -d \
  --name mcp-server \
  -p 8090:8090 \
  -e BSC_RPC_URL=https://data-seed-prebsc-1-s1.bnbchain.org:8545 \
  -e TREASURY_PRIVATE_KEY=your_private_key_or_mnemonic \
  -e VERIFICATION_SERVICE_URL=http://verification-service:8080/verify \
  --link verification-service \
  tbnb-mcp-server
```

### AWS EC2 Deployment

1. **Launch EC2 instance** (Ubuntu 22.04 LTS recommended)

2. **Install Docker on EC2**:
```bash
# Update system
sudo apt-get update

# Install Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh

# Add user to docker group (optional)
sudo usermod -aG docker $USER

# Install Docker Compose
sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose
```

3. **Clone repository and configure**:
```bash
git clone <your-repo-url>
cd tbnb-mcp

# Create .env file with your secrets
nano .env
# Add your BSC_RPC_URL, TREASURY_PRIVATE_KEY, etc.
```

4. **Start services**:
```bash
docker-compose up -d
```

5. **Configure Security Groups**:
   - Open ports 8080 (verification service) and 8090 (MCP server) in EC2 Security Group
   - Or use a reverse proxy (nginx/traefik) for HTTPS

6. **Set up automatic restarts** (systemd service, optional):
Create `/etc/systemd/system/tbnb-mcp.service`:
```ini
[Unit]
Description=tBNB MCP Services
Requires=docker.service
After=docker.service

[Service]
Type=oneshot
RemainAfterExit=yes
WorkingDirectory=/home/ubuntu/tbnb-mcp
ExecStart=/usr/local/bin/docker-compose up -d
ExecStop=/usr/local/bin/docker-compose down
TimeoutStartSec=0

[Install]
WantedBy=multi-user.target
```

Enable and start:
```bash
sudo systemctl enable tbnb-mcp
sudo systemctl start tbnb-mcp
```

### Production Considerations

- **Database Persistence**: The verification service database is stored in a Docker volume. For production, consider:
  - Using AWS RDS for SQLite alternatives
  - Mounting an EBS volume for persistent storage
  - Regular database backups

- **Security**:
  - Never commit `.env` files
  - Use AWS Secrets Manager or Parameter Store for secrets
  - Enable HTTPS with a reverse proxy (nginx/traefik)
  - Restrict Security Group access to specific IPs

- **Monitoring**:
  - Set up CloudWatch logs: `docker-compose logs -f > /var/log/tbnb-mcp.log`
  - Monitor container health: `docker-compose ps`
  - Set up alerts for service failures

- **Scaling**:
  - For high traffic, use AWS ECS/EKS instead of single EC2
  - Consider load balancing for verification service
  - Use managed database service instead of SQLite

### Troubleshooting

- **Check container logs**: `docker-compose logs -f [service-name]`
- **Restart services**: `docker-compose restart`
- **Rebuild after code changes**: `docker-compose up -d --build`
- **Check health endpoints**: `curl http://localhost:8080/health` and `curl http://localhost:8090/health`