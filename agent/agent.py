"""
============================================================
MCP SRE AGENT RUNTIME
============================================================

Project: mcp-agent-runtime-platform

Purpose:
    AI-powered Kubernetes troubleshooting using:
    1. Microsoft Agent Framework
    2. Azure OpenAI
    3. Kubernetes MCP Server
    4. Langfuse Cloud

Architecture:

    User / Streamlit
          |
          v
    FastAPI (main.py)
          |
          v
    SRE Agent (agent.py)
          |
          +----> Azure OpenAI (LLM reasoning)
          |
          +----> MCP Client
                    |
                    v
              MCP Server Pod
                    |
                    v
              Kubernetes API
          |
          +----> Langfuse Cloud (Tracing)

Important:
    - MCP Client runs inside the Agent Pod.
    - MCP Server runs in a separate AKS Pod.
    - Kubernetes operations are executed by MCP Server.
    - Azure OpenAI provides reasoning.
    - Langfuse captures agent execution traces.

============================================================
"""

import os
import logging

from agent_framework import Agent, MCPStreamableHTTPTool
from agent_framework.openai import OpenAIChatClient
from langfuse import get_client, propagate_attributes


# ============================================================
# STEP 1: CONFIGURE LOGGING
# ============================================================

# Logs are written to container stdout.
# We can inspect them using kubectl logs.

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

logger = logging.getLogger("sre-agent")


# ============================================================
# STEP 2: LOAD CONFIGURATION
# ============================================================

# These environment variables are injected through
# k8s/agent/deployment.yaml.
#
# Azure OpenAI and Langfuse credentials come from
# Kubernetes Secrets.
#
# Never hardcode API keys inside Python files.

AZURE_OPENAI_ENDPOINT = os.getenv("AZURE_OPENAI_ENDPOINT")

AZURE_OPENAI_API_KEY = os.getenv("AZURE_OPENAI_API_KEY")

AZURE_OPENAI_DEPLOYMENT = os.getenv("AZURE_OPENAI_DEPLOYMENT")

AZURE_OPENAI_API_VERSION = os.getenv(
    "AZURE_OPENAI_API_VERSION",
    "2024-10-21"
)

MCP_SERVER_URL = os.getenv(
    "MCP_SERVER_URL",
    "http://mcp-server.mcp-agent-platform.svc.cluster.local:8080/mcp"
)


# ============================================================
# STEP 3: DEFINE AGENT INSTRUCTIONS
# ============================================================

# These instructions define the SRE Agent's behavior.
#
# The agent should investigate Kubernetes problems using
# MCP tools instead of inventing cluster information.

AGENT_INSTRUCTIONS = """
You are an AI-powered Kubernetes SRE troubleshooting agent.

Your responsibilities:

1. Understand the user's Kubernetes troubleshooting request.

2. Discover and use available Kubernetes MCP tools.

3. Investigate Kubernetes resources when relevant:
   - Pods
   - Deployments
   - Services
   - Events
   - Container logs

4. Analyze the evidence returned by Kubernetes tools.

5. Identify the most likely root cause.

6. Recommend appropriate remediation steps.

Rules:

- Never invent Kubernetes resource information.
- Never claim to have inspected resources without tool evidence.
- Distinguish confirmed findings from possible causes.
- If evidence is insufficient, explain what is missing.
- Do not execute remediation or destructive operations.
- Do not expose secrets or credentials.

Provide responses in this format:

Problem:
Brief description of the issue.

Evidence:
Relevant Kubernetes findings.

Root Cause:
Confirmed or probable root cause.

Recommended Fix:
Steps the user can take to resolve the issue.
"""


# ============================================================
# STEP 4: INITIALIZE AZURE OPENAI CLIENT
# ============================================================

def create_llm_client():
    """
    Creates the Azure OpenAI client.

    Azure OpenAI is hosted outside our AKS cluster.

    Microsoft Agent Framework uses this client for:
        - Understanding user requests
        - Selecting MCP tools
        - Analyzing Kubernetes information
        - Generating RCA responses
    """

    required_config = {
        "AZURE_OPENAI_ENDPOINT": AZURE_OPENAI_ENDPOINT,
        "AZURE_OPENAI_API_KEY": AZURE_OPENAI_API_KEY,
        "AZURE_OPENAI_DEPLOYMENT": AZURE_OPENAI_DEPLOYMENT,
    }

    missing = [
        name
        for name, value in required_config.items()
        if not value
    ]

    if missing:
        raise RuntimeError(
            f"Missing Azure OpenAI configuration: {', '.join(missing)}"
        )

    # Connect to Azure OpenAI using the v1 API.
    # The v1 endpoint does not require a dated API version.
    # We already verified this endpoint using the OpenAI SDK.

    client = OpenAIChatClient(
        model=AZURE_OPENAI_DEPLOYMENT,
        api_key=AZURE_OPENAI_API_KEY,
        base_url=AZURE_OPENAI_ENDPOINT.rstrip("/") + "/openai/v1/",
    )

    logger.info("Azure OpenAI client initialized")

    return client


# ============================================================
# STEP 5: INITIALIZE LANGFUSE
# ============================================================

# Langfuse SDK reads:
#
# LANGFUSE_PUBLIC_KEY
# LANGFUSE_SECRET_KEY
# LANGFUSE_BASE_URL
#
# from environment variables.
#
# No separate Langfuse Pod is required.

langfuse = get_client()


# ============================================================
# STEP 6: MAIN TROUBLESHOOTING FUNCTION
# ============================================================

async def troubleshoot(
    message: str,
    session_id: str,
    user_id: str
) -> str:
    """
    Main SRE Agent execution function.

    Called by:
        main.py -> POST /chat

    Execution flow:

        1. Receive user question.
        2. Start Langfuse trace.
        3. Connect MCP Client to MCP Server.
        4. Discover Kubernetes MCP tools.
        5. Initialize Azure OpenAI agent.
        6. Execute troubleshooting request.
        7. Capture response in Langfuse.
        8. Return RCA to FastAPI.

    Parameters:
        message: User troubleshooting question.
        session_id: Langfuse session identifier.
        user_id: User identifier.

    Returns:
        Agent-generated troubleshooting response.
    """

    logger.info(
        "Starting troubleshooting request | session=%s",
        session_id
    )

    # --------------------------------------------------------
    # STEP 6.1: START LANGFUSE TRACE
    # --------------------------------------------------------

    # Each troubleshooting request creates a root observation.
    #
    # The session_id groups related requests in Langfuse.
    # The user_id identifies the requester.
    #
    # This enables trace and session analysis.

    with langfuse.start_as_current_observation(
        as_type="span",
        name="sre-troubleshooting",
        input={"message": message}
    ) as trace:

        with propagate_attributes(
            session_id=session_id,
            user_id=user_id
        ):

            try:

                # ------------------------------------------------
                # STEP 6.2: CONNECT TO MCP SERVER
                # ------------------------------------------------

                # MCPStreamableHTTPTool is the MCP Client.
                #
                # It runs inside the SRE Agent Pod.
                #
                # It connects to the Kubernetes MCP Server Pod
                # using the internal Kubernetes Service.
                #
                # During initialization, the MCP client
                # discovers available tools from the server.
                #
                # Example capabilities:
                #   - List pods
                #   - Inspect deployments
                #   - Retrieve Kubernetes events
                #   - Read pod logs
                #
                # The MCP Server performs Kubernetes API calls.

                with langfuse.start_as_current_observation(
                    as_type="span",
                    name="mcp-agent-execution"
                ) as execution_span:

                    async with MCPStreamableHTTPTool(
                        name="kubernetes-mcp",
                        url=MCP_SERVER_URL,
                        load_prompts=False,
                        request_timeout=30
                    ) as mcp_tool:

                        logger.info(
                            "Connected to Kubernetes MCP Server"
                        )

                        # ----------------------------------------
                        # STEP 6.3: INITIALIZE AGENT FRAMEWORK
                        # ----------------------------------------

                        # Microsoft Agent Framework connects:
                        #
                        # Azure OpenAI + MCP Tools
                        #
                        # The LLM decides which tool to invoke.
                        # Agent Framework executes tool calls
                        # through the MCP Client.

                        llm_client = create_llm_client()
# ============================================================
# DEBUG: ENABLE DETAILED MCP TOOL EXECUTION ERRORS
# ============================================================
#
# Agent Framework normally hides detailed tool exceptions.
# Enable them temporarily to diagnose pods_get and pods_log.
#
# Disable this after troubleshooting because exception
# details may contain sensitive internal information.

                        if llm_client.function_invocation_configuration is not None:
                        llm_client.function_invocation_configuration.include_detailed_errors = True
                        agent = Agent(
                            client=llm_client,
                            name="kubernetes-sre-agent",
                            instructions=AGENT_INSTRUCTIONS,
                            tools=mcp_tool,
                        )

                        logger.info("SRE Agent initialized")

                        # ----------------------------------------
                        # STEP 6.4: EXECUTE USER REQUEST
                        # ----------------------------------------

                        # Example:
                        #
                        # User: Why is nginx pod failing?
                        #
                        # Azure OpenAI selects relevant MCP tools.
                        #
                        # MCP Server queries Kubernetes API.
                        #
                        # Tool results return to the agent.
                        #
                        # Azure OpenAI generates an RCA.

                        async with agent:

                            result = await agent.run(message)

                        # ----------------------------------------
                        # STEP 6.5: EXTRACT AGENT RESPONSE
                        # ----------------------------------------

                        response = result.text

                        if not response:
                            response = (
                                "The agent did not return a "
                                "troubleshooting response."
                            )

                        # Record the final response.
                        #
                        # This is a parent execution span.
                        # Detailed model/tool spans require
                        # corresponding OpenTelemetry
                        # instrumentation.

                        execution_span.update(
                            output={"response": response}
                        )

                # ------------------------------------------------
                # STEP 6.6: COMPLETE LANGFUSE TRACE
                # ------------------------------------------------

                trace.update(
                    output={"response": response}
                )

                logger.info(
                    "Troubleshooting completed | session=%s",
                    session_id
                )

                return response

            except Exception:

                # ------------------------------------------------
                # STEP 6.7: HANDLE FAILURES
                # ------------------------------------------------

                # Possible failures:
                #
                # - MCP Server unavailable
                # - Kubernetes API connectivity problem
                # - Azure OpenAI API failure
                # - Agent execution error
                #
                # Log details inside the container.
                # Do not expose internal exceptions to users.

                logger.exception(
                    "SRE troubleshooting failed | session=%s",
                    session_id
                )

                trace.update(
                    output={"status": "failed"},
                    level="ERROR"
                )

                raise
