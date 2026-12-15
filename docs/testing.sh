User → FastAPI → Agent Framework → Azure OpenAI → MCP Client → MCP Server → Kubernetes API
#### Verify actual MCP tool discovery ####
k exec -n mcp-agent-platform mcp-server-975bb55bd-8h87v -ti -- bash
curl -i -X POST http://localhost:8080/mcp \
  -H "Content-Type: application/json" \
  -H "Accept: application/json, text/event-stream" \
  -d '{
    "jsonrpc": "2.0",
    "id": 1,
    "method": "initialize",
    "params": {
      "protocolVersion": "2025-03-26",
      "capabilities": {},
      "clientInfo": {
        "name": "sre-test-client",
        "version": "1.0.0"
      }
    }
  }'
  
  HTTP/1.1 200 OK
Cache-Control: no-cache, no-transform
Connection: keep-alive
Content-Type: text/event-stream
Mcp-Session-Id: 5LBK3HRUUXDMNIQCDHFVQOUZ2L
X-Accel-Buffering: no
Date: Mon, 14 Dec 2026 04:22:11 GMT
Transfer-Encoding: chunked

event: message
data: {"jsonrpc":"2.0","id":1,"result":{"capabilities":{"logging":{},"prompts":{"listChanged":true},"resources":{"listChanged":true},"tools":{"listChanged":true}},"protocolVersion":"2025-03-26","serverInfo":{"name":"kubernetes-mcp-server","title":"kubernetes-mcp-server","version":"","websiteUrl":"https://github.com/containers/kubernetes-mcp-server"}}}


#### Test tools/list ####
curl -s -X POST http://localhost:8080/mcp \
  -H "Content-Type: application/json" \
  -H "Accept: application/json, text/event-stream" \
  -H "Mcp-Session-Id: 5LBK3HRUUXDMNIQCDHFVQOUZ2L" \
  -d '{
    "jsonrpc": "2.0",
    "id": 2,
    "method": "tools/list",
    "params": {}
  }'
  
  curl -s -X POST http://localhost:8080/mcp \
  -H "Content-Type: application/json" \
  -H "Accept: application/json, text/event-stream" \
  -H "Mcp-Session-Id: 5LBK3HRUUXDMNIQCDHFVQOUZ2L" \
  -d '{"jsonrpc":"2.0","id":4,"method":"tools/list"}' \
  | grep -o '"name":"[^"]*"' 
  "name":"api_resources_list"
"name":"events_list"
"name":"namespaces_list"
"name":"nodes_log"
"name":"nodes_stats_summary"
"name":"nodes_top"
"name":"pods_get"
"name":"pods_list"
"name":"pods_list_in_namespace"
"name":"pods_log"
"name":"pods_top"
"name":"resources_get"
"name":"resources_list"

#### Execute a Kubernetes operation ####
curl -s -X POST http://localhost:8080/mcp \
  -H "Content-Type: application/json" \
  -H "Accept: application/json, text/event-stream" \
  -H "Mcp-Session-Id: 5LBK3HRUUXDMNIQCDHFVQOUZ2L" \
  -d '{
    "jsonrpc": "2.0",
    "id": 5,
    "method": "tools/call",
    "params": {
      "name": "pods_list_in_namespace",
      "arguments": {
        "namespace": "mcp-agent-platform"
      }
    }
  }'
  
  data: {"jsonrpc":"2.0","id":5,"result":{"content":[{"type":"text","text":"NAMESPACE            APIVERSION   KIND   NAME                         READY   STATUS    RESTARTS   AGE   IP             NODE                                NOMINATED NODE   READINESS GATES   LABELS\nmcp-agent-platform   v1           Pod    mcp-server-975bb55bd-8h87v   1/1     Running   0          12m   10.244.0.202   aks-agentpool-48163258-vmss000000   \u003cnone\u003e           \u003cnone\u003e            app=mcp-server,pod-template-hash=975bb55bd,topology.kubernetes.io/region=southindia,topology.kubernetes.io/zone=0\n"}],"structuredContent":{"columns":["Name","Namespace","Status","Age","Labels","apiVersion","kind"],"items":[{"Age":"12m","IP":"10.244.0.202","Labels":"app=mcp-server,pod-template-hash=975bb55bd,topology.kubernetes.io/region=southindia,topology.kubernetes.io/zone=0","Name":"mcp-server-975bb55bd-8h87v","Namespace":"mcp-agent-platform","Node":"aks-agentpool-48163258-vmss000000","Nominated Node":"\u003cnone\u003e","Readiness Gates":"\u003cnone\u003e","Ready":"1/1","Restarts":"0","Status":"Running","apiVersion":"v1","kind":"Pod"}]}}}


#### Test Agent Health ####
aditya [ ~/mcp-agent-runtime-platform/k8s/agent ]$ kubectl exec -n mcp-agent-platform deploy/sre-agent -- \
  python -c "import urllib.request; print(urllib.request.urlopen('http://localhost:8000/health').read().decode())"
{"status":"healthy","service":"sre-agent"}



Test our first actual SRE Agent request
kubectl exec -n mcp-agent-platform deploy/sre-agent -- \
python -c '
import json, urllib.request

data = json.dumps({
    "message": "List all pods in namespace mcp-agent-platform",
    "session_id": "sre-test-001",
    "user_id": "aditya"
}).encode()

req = urllib.request.Request(
    "http://localhost:8000/chat",
    data=data,
    headers={"Content-Type": "application/json"},
    method="POST"
)

try:
    response = urllib.request.urlopen(req, timeout=120)
    print(response.read().decode())
except Exception as e:
    print("Request failed:", e)
'
{"response":"The namespace \"mcp-agent-platform\" has the following pods:\n\n1. mcp-server-975bb55bd-8h87v, Status: Running, Age: 60 minutes\n2. sre-agent-6ff9c4b969-4r4x8, Status: Running, Age: 36 seconds\n\nPlease let me know if you need further details or assistance.","session_id":"sre-test-001"}

#### Ask the SRE Agent to investigate ####
kubectl exec -n mcp-agent-platform deploy/sre-agent -- python -c '
import json, urllib.request

data = json.dumps({
    "message": "Investigate why nginx-broken deployment is failing in namespace demo. Check pod status and Kubernetes events, identify the root cause, and recommend a fix.",
    "session_id": "sre-rca-001",
    "user_id": "aditya"
}).encode()

req = urllib.request.Request(
    "http://localhost:8000/chat",
    data=data,
    headers={"Content-Type": "application/json"},
    method="POST"
)

try:
    response = urllib.request.urlopen(req, timeout=120)
    print(response.read().decode())
except Exception as e:
    print("Request failed:", e)
'
{"response":"Problem:\nThe nginx-broken deployment in namespace demo is failing. The pod status indicates \"ImagePullBackOff\" which suggests a problem pulling the container image.\n\nEvidence:\n- The pod 'nginx-broken-77d4c6776b-7qtdc' in namespace demo has status \"ImagePullBackOff\".\n- Events show it attempted to pull the image \"nginx:invalid-tag-for-testing\" and failed.\n- The failure reason is: \"failed to resolve image: docker.io/library/nginx:invalid-tag-for-testing: not found\".\n\nRoot Cause:\nThe pod is configured with an invalid image tag (\"invalid-tag-for-testing\") for nginx, which does not exist in the Docker registry, leading to image pull failure.\n\nRecommended Fix:\n- Correct the deployment configuration to specify a valid nginx image tag, such as \"nginx:latest\" or a specific existing version.\n- Update the deployment with the correct image and apply the change.\n- Once updated, Kubernetes should be able to pull the image successfully, resolving the failure.","session_id":"sre-rca-001"}

#### Test AI-powered RCA ####
kubectl exec -n mcp-agent-platform deploy/sre-agent -- python -c '
import json, urllib.request

data = json.dumps({
    "message": "Investigate why crash-app is failing in namespace demo. Check pod status, container logs and Kubernetes events. Identify the root cause and recommend a fix.",
    "session_id": "sre-rca-002",
    "user_id": "aditya"
}).encode()

req = urllib.request.Request(
    "http://localhost:8000/chat",
    data=data,
    headers={"Content-Type": "application/json"},
    method="POST"
)

try:
    response = urllib.request.urlopen(req, timeout=120)
    print(response.read().decode())
except Exception as e:
    print("Request failed:", e)
'
{"response":"Problem:\nThe \"crash-app\" in namespace \"demo\" is failing to run. It appears to be crashing shortly after starting, with recurrent back-off restarts.\n\nEvidence:\n- The pod \"crash-app-cb97f47d9-jjbdh\" was successfully scheduled, image pulled, container created and started.\n- The events indicate repeated \"BackOff\" and \"Failed to restart\" messages, suggesting the container crashes repeatedly.\n- No logs from the container were retrieved, which might indicate the container exits immediately or logs are not accessible.\n\nRoot Cause:\nThe container within \"crash-app\" is likely crashing immediately after start, possibly due to configuration issues, missing dependencies, or internal errors. The immediate cause cannot be precisely diagnosed without container logs; however, the pattern suggests that the container is either crashing on startup or exiting with an error.\n\nRecommended Fix:\n- Access the container logs for \"crash-app\" to identify runtime errors or crashes.\n- Verify the container's entrypoint and command configuration.\n- Check if the application inside the container has dependencies or environment variables that are missing.\n- Once the root cause in logs is identified, update the image or configuration accordingly and redeploy.\n- If no logs are available, consider testing the container locally with the same image to diagnose startup issues.","session_id":"sre-rca-002"}

#### Test pods_log directly ####
curl -s -D /tmp/mcp-headers -o /dev/null \
  -X POST http://localhost:8080/mcp \
  -H "Content-Type: application/json" \
  -H "Accept: application/json, text/event-stream" \
  -d '{
    "jsonrpc": "2.0",
    "id": 1,
    "method": "initialize",
    "params": {
      "protocolVersion": "2025-03-26",
      "capabilities": {},
      "clientInfo": {
        "name": "mcp-debug",
        "version": "1.0"
      }
    }
  }'

grep -i Mcp-Session-Id /tmp/mcp-headers
curl -s -X POST http://localhost:8080/mcp \
  -H "Content-Type: application/json" \
  -H "Accept: application/json, text/event-stream" \
  -H "Mcp-Session-Id: VSIKMJYBH6OO3G6GUCLPBAV65D" \
  -d '{
    "jsonrpc": "2.0",
    "id": 2,
    "method": "tools/call",
    "params": {
      "name": "pods_log",
      "arguments": {
        "name": "crash-app-cb97f47d9-jjbdh",
        "namespace": "demo",
        "previous": true
      }
    }
  }'
  
  
  
  
####  Execute request through sre agent pod ####
kubectl exec -n mcp-agent-platform deploy/sre-agent -- python -c '
import json, urllib.request

data = json.dumps({
    "message": "Investigate why crash-app is failing in namespace demo. Check pod status, container logs and Kubernetes events. Identify the root cause and recommend a fix.",
    "session_id": "sre-rca-006",
    "user_id": "aditya"
}).encode()

req = urllib.request.Request(
    "http://localhost:8000/chat",
    data=data,
    headers={"Content-Type": "application/json"},
    method="POST"
)

try:
    response = urllib.request.urlopen(req, timeout=120)
    print(response.read().decode())
except Exception as e:
    print("Request failed:", e)
'

#### check tool mcp schema ####
kubectl exec -n mcp-agent-platform deploy/sre-agent -- python -c '
import asyncio
import os
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

async def main():
    async with streamable_http_client(
        os.environ["MCP_SERVER_URL"]
    ) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            result = await session.list_tools()

            for tool in result.tools:
                if tool.name in ["pods_get", "pods_log"]:
                    print("\nTool:", tool.name)
                    print("Input schema:", tool.input_schema)

asyncio.run(main())
'
Tool: pods_get
Input schema: {'type': 'object', 'properties': {'name': {'type': 'string', 'description': 'Name of the Pod'}, 'namespace': {'type': 'string', 'description': 'Namespace to get the Pod from'}}, 'required': ['name']}

Tool: pods_log
Input schema: {'type': 'object', 'properties': {'container': {'type': 'string', 'description': 'Name of the Pod container to get the logs from (Optional)'}, 'name': {'type': 'string', 'description': 'Name of the Pod to get the logs from'}, 'namespace': {'type': 'string', 'description': 'Namespace to get the Pod logs from'}, 'previous': {'type': 'boolean', 'description': 'Return previous terminated container logs (Optional)'}, 'tail': {'type': 'integer', 'description': 'Number of lines to retrieve from the end of the logs (Optional, default: 100)', 'default': 100, 'minimum': 0}}, 'required': ['name']}


#### call mcp using sre agent pod ####
kubectl exec -n mcp-agent-platform deploy/sre-agent -- python -c '
import asyncio
import os

from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

async def main():
    async with streamable_http_client(
        os.environ["MCP_SERVER_URL"]
    ) as (read, write):

        async with ClientSession(read, write) as session:
            await session.initialize()

            result = await session.call_tool(
                "pods_log",
                arguments={
                    "name": "crash-app-cb97f47d9-jjbdh",
                    "namespace": "demo",
                    "previous": True
                }
            )

            print("Is error:", result.is_error)
            print("Content:", result.content)

asyncio.run(main())
'
