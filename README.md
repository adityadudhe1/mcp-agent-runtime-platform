# MCP Agent Runtime Platform

**AI-powered Kubernetes troubleshooting using MCP, Microsoft Agent Framework, Azure OpenAI, and Langfuse on AKS.**

## Objective

Build a lightweight, user-request-driven SRE agent platform on Azure Kubernetes Service (AKS). The agent investigates Kubernetes issues through an MCP server, uses Azure OpenAI for reasoning, and returns evidence-based root cause analysis (RCA) and remediation recommendations.

This is a hands-on learning and portfolio project, not a production deployment.

## Architecture

```text
User
  |
  v
Streamlit Chat UI (port-forward, added last)
  |
  v
FastAPI / SRE Agent Pod (AKS)
  |-- Microsoft Agent Framework: reasoning and orchestration
  |-- Azure OpenAI client --> Azure AI Foundry model endpoint
  |-- MCP Client --> Kubernetes MCP Server Pod --> Kubernetes API
  |-- Observability instrumentation --> Langfuse Cloud
  |
  v
Evidence-based RCA and recommended remediation

Later: Prometheus metrics integrated as additional agent tools
```

## Components

| Component | Role | Deployment |
|---|---|---|
| Kubernetes MCP Server | Exposes Kubernetes troubleshooting tools | AKS pod |
| SRE Agent Runtime | Agent orchestration and MCP client | AKS pod |
| FastAPI | HTTP endpoint for user requests | Inside agent pod |
| Azure OpenAI | LLM inference and reasoning | Azure AI Foundry endpoint |
| Langfuse | Agent, LLM, and tool-call observability | Langfuse Cloud |
| Prometheus | Infrastructure metrics for RCA | Later phase |
| Streamlit | Browser-based chat interface | AKS pod, final phase |

**Kubernetes MCP server:** [containers/kubernetes-mcp-server](https://github.com/containers/kubernetes-mcp-server)

**Agent framework:** [Microsoft Agent Framework](https://github.com/microsoft/agent-framework)

The MCP client runs **inside the agent pod** and communicates with the MCP server over an internal Kubernetes Service. It is not a separate pod. No vLLM or self-hosted Langfuse is required.

## Request Flow

1. A user submits a troubleshooting question through FastAPI, or later through Streamlit.
2. The agent uses Azure OpenAI to select relevant troubleshooting tools.
3. The MCP client invokes the Kubernetes MCP server over the cluster network.
4. The MCP server reads permitted Kubernetes resources, such as pods, events, and logs.
5. The agent combines the evidence and produces an RCA with recommended next steps.
6. Agent-side instrumentation sends configured traces and metadata to Langfuse Cloud.

**Example request:** "Why is the nginx deployment failing in namespace demo?"

**Expected output:** Root cause hypothesis, supporting Kubernetes evidence, and a recommended fix. The agent must distinguish confirmed evidence from hypotheses.

## Langfuse Observability

Instrument the SRE agent pod to capture:

- End-to-end troubleshooting traces
- Azure OpenAI generations, latency, and available token usage
- MCP tool invocations and duration
- Session and user identifiers
- Evaluation scores for RCA quality, when explicitly configured

Server-internal Kubernetes API operations are not automatically traced by agent-side instrumentation.

## Security and Guardrails

- Start with **read-only Kubernetes RBAC** for the MCP server.
- Keep the MCP server internal to AKS.
- Store credentials in Kubernetes Secrets or an approved secret-management solution.
- Do not expose credentials, sensitive logs, or unnecessary cluster data to the model or Langfuse.
- Require explicit human approval and narrowly scoped permissions before enabling remediation actions.
- Secure any externally accessible UI; initial UI access uses local port-forwarding.

## Implementation Roadmap

- [ ] **Phase 1:** Create a resource group, VNet, subnet, and small single-node AKS cluster using Azure CLI.
- [ ] **Phase 2:** Deploy the existing Kubernetes MCP server with restricted RBAC and an internal Service.
- [ ] **Phase 3:** Build and deploy the Python SRE agent with Microsoft Agent Framework, FastAPI, and an MCP client.
- [ ] **Phase 4:** Connect the agent to Azure OpenAI in Azure AI Foundry and validate Kubernetes troubleshooting.
- [ ] **Phase 5:** Integrate Langfuse Cloud and validate LLM and MCP traces.
- [ ] **Phase 6:** Add Prometheus metrics as an additional troubleshooting data source.
- [ ] **Phase 7:** Implement human-approved remediation with controlled write permissions.
- [ ] **Phase 8:** Deploy Streamlit as a chat UI and access it through `kubectl port-forward`.

## Planned Test Scenarios

1. **ImagePullBackOff:** Diagnose an invalid or inaccessible container image.
2. **CrashLoopBackOff:** Inspect container status, events, and logs.
3. **Service connectivity issue:** Investigate selectors, endpoints, and related resources.
4. **Resource pressure:** Correlate Kubernetes status and events with Prometheus metrics once integrated.
5. **Human-approved remediation:** Propose a fix and execute only after explicit approval, once enabled.

## Scope

**Included:** MCP deployment and integration, agent runtime on AKS, user-driven troubleshooting, Azure OpenAI reasoning, Langfuse tracing, Prometheus-based investigation, human-approved remediation, and Streamlit chat.

**Not included:** Autonomous incident triggers, unattended remediation, custom MCP server development, vLLM hosting, or production-grade multi-node infrastructure.

## Project Status

**Planned / implementation pending.** Roadmap checkboxes will be updated as components are deployed and verified.
