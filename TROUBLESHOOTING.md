# Troubleshooting MCP Server Connection Issues

## Connection Timeout Errors

If you're getting connection timeout errors when testing from your local machine:

### 1. Check EC2 Security Group

**Most Common Issue:** Port 8090 is not open in the Security Group.

**Fix:**
1. AWS Console → EC2 → Your Instance → Security Tab
2. Click Security Group → Edit Inbound Rules
3. Add Rule:
   - Type: Custom TCP
   - Port: 8090
   - Source: 0.0.0.0/0 (or your specific IP)
   - Description: MCP Server HTTP
4. Save rules

### 2. Verify Containers are Running

**On EC2, run:**
```bash
docker ps
```

You should see both `mcp-server` and `verification-service` running.

**If containers stopped:**
```bash
# Check logs for errors
docker logs mcp-server
docker logs verification-service

# Restart containers
docker restart mcp-server verification-service
```

### 3. Test from Inside EC2

**Test locally on EC2:**
```bash
# Health check
curl http://localhost:8090/health

# MCP tools list
curl -X POST http://localhost:8090/mcp/v1/tools \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc": "2.0", "id": 1, "method": "tools/list"}'
```

If this works locally but not from outside, it's a Security Group issue.

### 4. Check Port Binding

**Verify port is listening:**
```bash
sudo netstat -tlnp | grep 8090
# or
sudo ss -tlnp | grep 8090

# Check Docker port mapping
docker port mcp-server
```

Should show: `0.0.0.0:8090->8090/tcp`

### 5. Check EC2 Instance Firewall

**Amazon Linux 2023:**
```bash
# Check if firewall is running
sudo systemctl status firewalld

# If running, allow port 8090
sudo firewall-cmd --permanent --add-port=8090/tcp
sudo firewall-cmd --reload
```

### 6. Verify Public IP

**Check your instance's public IP:**
```bash
# On EC2
curl http://169.254.169.254/latest/meta-data/public-ipv4
```

Make sure you're using this IP in your test script.

### 7. Container Logs Check

**Check for startup errors:**
```bash
docker logs mcp-server --tail=50
docker logs verification-service --tail=50
```

Look for:
- Missing environment variables
- Database connection errors
- Port binding errors
- Application crashes

## Common Error Messages

### "Connection refused"
- Container not running → Check `docker ps`
- Wrong port → Verify port mapping
- Application crashed → Check logs

### "Connection timeout"
- Security Group not allowing traffic → Add inbound rule
- Firewall blocking → Configure firewall
- Wrong IP address → Verify public IP

### "Method not found"
- Wrong endpoint URL → Use `/mcp/v1/tools` and `/mcp/v1/tools/call`
- Wrong request format → Use JSON-RPC 2.0 format

## Quick Test Checklist

- [ ] Security Group allows port 8090
- [ ] Containers are running (`docker ps`)
- [ ] Port is listening (`netstat -tlnp | grep 8090`)
- [ ] Test works locally on EC2 (`curl http://localhost:8090/health`)
- [ ] Using correct public IP address
- [ ] No firewall blocking port 8090
- [ ] Containers have environment variables set

## Still Having Issues?

1. **SSH into EC2** and run all checks above
2. **Share the output** of:
   - `docker ps`
   - `docker logs mcp-server --tail=50`
   - `curl http://localhost:8090/health`
   - Security Group inbound rules screenshot

