from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from app.api.deps import get_current_user

router = APIRouter(prefix="/copilot", tags=["copilot"])

class ChatRequest(BaseModel):
    message: str

class ChatResponse(BaseModel):
    response: str

@router.post("/chat", response_model=ChatResponse)
async def chat_with_copilot(
    request: ChatRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    Interact with the AI Copilot.
    """
    msg = request.message.lower()
    
    # Very basic placeholder logic for now. We will integrate a real LLM service later.
    response_text = "مرحباً! أنا مساعدك الذكي. (هذه نسخة تجريبية)"
    
    if "بيانات" in msg or "data" in msg:
        response_text = "يمكنني مساعدتك في تحليل بياناتك، هل تريدني أن أقوم باكتشاف الشذوذ أو استخراج العلاقات؟"
    elif "مشكلة" in msg or "error" in msg:
        response_text = "يبدو أنك تواجه مشكلة. هل يمكنك توضيحها أكثر؟"
        
    return {"response": response_text}
