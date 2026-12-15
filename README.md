# MCP Agent Runtime Platform

AI-powered Kubernetes troubleshooting using Model Context Protocol
(MCP), Microsoft Agent Framework, Azure OpenAI, Langfuse, and
Streamlit on Azure Kubernetes Service (AKS).

## Overview

This project implements a user-request-driven SRE troubleshooting
agent that investigates Kubernetes workload failures using MCP tools
and generates evidence-based root cause analysis (RCA).

The platform was deployed and tested on a single-node AKS cluster.

### Implemented Features

- Kubernetes MCP Server deployed on AKS
- Dynamic MCP tool discovery and execution
- SRE Agent built using Microsoft Agent Framework
- Azure OpenAI GPT-4.1-nano integration
- FastAPI backend for agent requests
- Streamlit browser-based chat interface
- Langfuse tracing for LLM and MCP operations
- Token usage, estimated cost, and latency monitoring
- ImagePullBackOff root cause analysis
- CrashLoopBackOff root cause analysis
- GitHub Actions container builds
- GitHub Container Registry image hosting

## Architecture

User → Streamlit → FastAPI → SRE Agent → Azure OpenAI

The SRE Agent uses an internal MCP Client to communicate with
the Kubernetes MCP Server.

MCP Client → MCP Server → Kubernetes API

The MCP Server retrieves Kubernetes information, including
pod status, events, and container logs.

The SRE Agent analyzes the evidence using Azure OpenAI and
returns the probable root cause and recommended remediation.

Langfuse captures agent execution traces, LLM generations,
MCP tool calls, token consumption, estimated cost, and latency.

## Tested Scenarios

### ImagePullBackOff

Deployed an nginx container using an invalid image tag.

The agent successfully:
- Detected ImagePullBackOff
- Retrieved Kubernetes events
- Identified the invalid image reference
- Recommended correcting the image tag

Result: PASSED

### CrashLoopBackOff

Deployed a BusyBox container configured to exit with an error.

Application logs contained:

ERROR: Application failed to connect to database
ERROR: DATABASE_HOST is not configured

The agent successfully identified the configuration-related
startup failure after debugging MCP log retrieval.

Result: PASSED

## Observability

Langfuse Cloud provides:

- End-to-end agent traces
- Azure OpenAI generation spans
- MCP tool execution spans
- Tool inputs and outputs
- Token consumption
- Estimated inference cost
- Individual and total request latency
- User and session tracking

## Deployment

Infrastructure was provisioned manually using Azure CLI.

The SRE Agent container is built using GitHub Actions and
published to GitHub Container Registry.

## Project Scope

Implemented:
- User-triggered Kubernetes troubleshooting
- MCP-based Kubernetes operations
- AI-powered RCA
- Langfuse observability
- Streamlit chat interface

Excluded:
- Autonomous incident detection
- Prometheus workload metrics integration
- Automated remediation
- Self-hosted LLM inference using vLLM

## Project Outcome

Successfully built and validated an AI-powered Kubernetes
troubleshooting platform using MCP, Microsoft Agent Framework,
Azure OpenAI, and Langfuse.

The project demonstrates practical AI Platform Engineering
capabilities involving Kubernetes, agent orchestration,
tool integration, containerization, and observability.
