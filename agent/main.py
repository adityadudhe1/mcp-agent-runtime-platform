from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from agent import troubleshoot

app = FastAPI(
    title="MCP SRE Agent Runtime",
    description="AI-powered Kubernetes troubleshooting using MCP and Azure OpenAI",
    version="1.0.0"
)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1)
    session_id: str = "default-session"
    user_id: str = "devops-user"


class ChatResponse(BaseModel):
    response: str
    session_id: str


@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "service": "sre-agent"
    }


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):

    try:
        result = await troubleshoot(
            message=request.message,
            session_id=request.session_id,
            user_id=request.user_id
        )

        return ChatResponse(
            response=result,
            session_id=request.session_id
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Agent troubleshooting request failed"
        )
