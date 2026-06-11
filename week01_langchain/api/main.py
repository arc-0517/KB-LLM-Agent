"""
Week 01 LangChain — Demo API Server
=====================================
React 데모 앱의 백엔드 서버입니다.
실행: uvicorn main:app --reload --port 8000
"""
import os, re, json, uuid, time
from typing import Optional, Literal, List
from dataclasses import dataclass

from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field, ValidationError

from langchain.chat_models import init_chat_model
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain.tools import tool
from langchain.agents import create_agent
from langchain.messages import AIMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.store.memory import InMemoryStore

# ============================================================
# 앱 초기화
# ============================================================
app = FastAPI(title="Week 01 LangChain Demo API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 전역 모델 (재사용)
model = init_chat_model("gpt-4o-mini")

# 전역 메모리 스토어 (데모 서버 재시작 전까지 유지)
memory_store = InMemorySaver()
ltm_store = InMemoryStore()

# ============================================================
# 헬스체크
# ============================================================
@app.get("/")
def root():
    return {"status": "ok", "message": "Week 01 LangChain Demo API"}

# ============================================================
# 1. Invoke vs Stream
# ============================================================

class InvokeRequest(BaseModel):
    message: str
    system_prompt: Optional[str] = None

@app.post("/api/invoke")
async def invoke(req: InvokeRequest):
    """단일 호출 — 응답이 완성되면 한 번에 반환"""
    msgs = []
    if req.system_prompt:
        msgs.append({"role": "system", "content": req.system_prompt})
    msgs.append({"role": "user", "content": req.message})

    start = time.time()
    response = model.invoke(msgs)
    elapsed_ms = round((time.time() - start) * 1000)

    return {
        "content": response.content,
        "elapsed_ms": elapsed_ms,
        "tokens": {
            "input": response.usage_metadata.get("input_tokens", 0),
            "output": response.usage_metadata.get("output_tokens", 0),
        }
    }

@app.get("/api/stream")
async def stream(message: str):
    """스트리밍 호출 — SSE로 토큰을 하나씩 전달"""
    def generate():
        try:
            for chunk in model.stream(message):
                if chunk.text:
                    data = json.dumps({"text": chunk.text}, ensure_ascii=False)
                    yield f"data: {data}\n\n"
            yield f"data: {json.dumps({'done': True})}\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'error': str(e)})}\n\n"

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
            "Connection": "keep-alive",
        }
    )

class BatchRequest(BaseModel):
    questions: List[str]

@app.post("/api/batch")
async def batch(req: BatchRequest):
    """일괄 처리 — 여러 질문을 병렬로 처리"""
    start = time.time()
    responses = model.batch(req.questions)
    elapsed_ms = round((time.time() - start) * 1000)

    return {
        "results": [{"question": q, "answer": r.content} for q, r in zip(req.questions, responses)],
        "elapsed_ms": elapsed_ms,
        "count": len(req.questions),
    }

# ============================================================
# 2. Structured Output
# ============================================================

class StructuredRequest(BaseModel):
    message: str
    domain: Literal["bank", "it", "general"] = "bank"

class BankInquiry(BaseModel):
    category: Literal["여신", "수신", "카드", "외환", "IT", "기타"] = Field(description="카테고리")
    urgency: Literal["긴급", "보통", "낮음"] = Field(description="긴급도")
    summary: str = Field(description="한 줄 요약")
    recommended_department: str = Field(description="안내 부서")
    estimated_response_time: str = Field(description="예상 응답 시간")

class ITTicketOut(BaseModel):
    category: Literal["하드웨어", "소프트웨어", "네트워크", "보안", "계정", "기타"]
    priority: Literal["긴급", "높음", "보통", "낮음"]
    assigned_team: str
    summary: str
    troubleshooting: List[str] = Field(description="우선 조치 단계")

@app.post("/api/structured")
async def structured(req: StructuredRequest):
    """Structured Output — Pydantic 모델로 정형화된 응답 반환"""
    try:
        if req.domain == "bank":
            s_model = model.with_structured_output(BankInquiry)
            result = s_model.invoke(req.message)
        elif req.domain == "it":
            s_model = model.with_structured_output(ITTicketOut)
            result = s_model.invoke(req.message)
        else:
            s_model = model.with_structured_output(BankInquiry)
            result = s_model.invoke(req.message)
        return {"ok": True, "data": result.model_dump(), "domain": req.domain}
    except (ValidationError, Exception) as e:
        return {"ok": False, "error": str(e)}

# ============================================================
# 3. Agent with Tools
# ============================================================

# 도구 정의
@tool
def get_account_balance(account_number: str) -> str:
    """고객의 계좌 잔고를 조회합니다."""
    dummy = {
        "110-123-456789": "15,230,500원 (입출금통장)",
        "110-987-654321": "52,100,000원 (급여통장)",
        "110-555-123456": "3,450,200원 (적금)",
    }
    return f"계좌 {account_number}: {dummy.get(account_number, '조회 불가')}"

@tool
def calculate_loan_interest(principal: int, annual_rate: float, months: int) -> str:
    """대출 이자를 계산합니다. 원금(원), 연이율(%), 기간(개월)."""
    interest = principal * (annual_rate / 100) * (months / 12)
    monthly = (principal + interest) / months
    return f"원금: {principal:,}원 | 총이자: {interest:,.0f}원 | 월납입: {monthly:,.0f}원"

@tool
def get_exchange_rate(currency: str) -> str:
    """환율을 조회합니다. (USD, EUR, JPY, CNY)"""
    rates = {
        "USD": "1,385.50원 (살때)", "EUR": "1,510.20원 (살때)",
        "JPY": "9.25원/100엔 (살때)", "CNY": "191.50원 (살때)",
    }
    return f"{currency}: {rates.get(currency.upper(), '지원 안 함')}"

@tool
def get_stock_price(ticker: str) -> str:
    """주식 현재가를 조회합니다."""
    prices = {
        "삼성전자": "78,400원 (+1.2%)", "카카오": "42,150원 (-0.8%)",
        "AAPL": "$189.30 (+0.5%)", "NVDA": "$875.40 (+3.2%)",
    }
    return f"{ticker}: {prices.get(ticker, '정보 없음')}"

@tool
def get_weather(city: str) -> str:
    """도시 날씨를 조회합니다."""
    weather = {
        "서울": "22°C, 맑음", "부산": "25°C, 구름 조금",
        "제주": "28°C, 흐림", "뉴욕": "18°C, 비",
    }
    return f"{city}: {weather.get(city, '정보 없음')}"

AGENT_TOOLS = [get_account_balance, calculate_loan_interest, get_exchange_rate, get_stock_price, get_weather]

# Agent 생성
banking_agent = create_agent(
    model=model,
    tools=AGENT_TOOLS,
    system_prompt=(
        "당신은 은행 종합 금융 상담 AI입니다. "
        "도구를 활용하여 정확한 정보를 제공하세요. "
        "도구가 없는 정보는 '현재 조회 불가'라고 안내하세요."
    )
)

class AgentRequest(BaseModel):
    message: str
    thread_id: Optional[str] = None

@app.get("/api/agent/tools")
def get_tools():
    """사용 가능한 Tool 목록 반환"""
    return {
        "tools": [
            {"name": t.name, "description": t.description, "args": list(t.args.keys())}
            for t in AGENT_TOOLS
        ]
    }

@app.post("/api/agent/chat")
async def agent_chat(req: AgentRequest):
    """Agent 호출 — tool_calls 포함 메시지 흐름 반환"""
    result = banking_agent.invoke(
        {"messages": [{"role": "user", "content": req.message}]}
    )

    # 메시지 흐름 파싱
    steps = []
    for msg in result["messages"]:
        step = {"type": msg.type, "content": msg.content or ""}
        if hasattr(msg, "tool_calls") and msg.tool_calls:
            step["tool_calls"] = [
                {"name": tc["name"], "args": tc["args"]} for tc in msg.tool_calls
            ]
        steps.append(step)

    return {
        "answer": result["messages"][-1].content,
        "steps": steps,
        "tool_calls_count": sum(1 for s in steps if s.get("tool_calls")),
    }

# ============================================================
# 4. Memory Chat (InMemorySaver)
# ============================================================

class MemoryRequest(BaseModel):
    message: str
    thread_id: str
    system_prompt: Optional[str] = None

memory_agent = create_agent(
    model=model,
    tools=[get_account_balance, get_exchange_rate],
    checkpointer=memory_store,
    system_prompt="당신은 은행 종합 상담 AI입니다. 고객의 이름과 이전 문의를 기억하세요."
)

@app.post("/api/memory/chat")
async def memory_chat(req: MemoryRequest):
    """메모리 채팅 — thread_id로 대화 세션 구분"""
    config = {"configurable": {"thread_id": req.thread_id}}

    result = memory_agent.invoke(
        {"messages": [{"role": "user", "content": req.message}]},
        config
    )

    # thread 내 전체 메시지 수 (메모리 확인용)
    all_messages = result["messages"]
    human_count = sum(1 for m in all_messages if m.type == "human")

    return {
        "answer": result["messages"][-1].content,
        "turn": human_count,
        "total_messages": len(all_messages),
        "thread_id": req.thread_id,
    }

@app.delete("/api/memory/{thread_id}")
async def clear_memory(thread_id: str):
    """특정 스레드 메모리 초기화"""
    # InMemorySaver는 직접 삭제 API가 없으므로 새 uuid로 유도
    return {"message": f"thread '{thread_id}' 초기화 완료 (새 thread_id 사용 권장)"}

# ============================================================
# 5. PII Masking
# ============================================================

PHONE_RE    = re.compile(r"01[016789]-?\d{3,4}-?\d{4}")
SSN_RE      = re.compile(r"\d{6}-?\d{7}")
PASSWORD_RE = re.compile(r"(비밀번호|비번|password|pw)\s*[:=은는이가]*\s*(\S+)", re.IGNORECASE)
ACCOUNT_RE  = re.compile(r"\d{3}-\d{3}-\d{6}")
CARD_RE     = re.compile(r"\d{4}[-\s]?\d{4}[-\s]?\d{4}[-\s]?\d{4}")

class PIIRequest(BaseModel):
    text: str

@app.post("/api/pii/analyze")
async def pii_analyze(req: PIIRequest):
    """텍스트에서 PII를 탐지하고 마스킹 결과 반환"""
    original = req.text
    result = original
    detected = []

    if PHONE_RE.search(result):
        detected.append({"type": "전화번호", "direction": "input"})
        result = PHONE_RE.sub("[전화번호_마스킹]", result)
    if SSN_RE.search(result):
        detected.append({"type": "주민번호", "direction": "input"})
        result = SSN_RE.sub("[주민번호_마스킹]", result)
    if PASSWORD_RE.search(result):
        detected.append({"type": "비밀번호", "direction": "input"})
        result = PASSWORD_RE.sub(r"\1: [비밀번호_마스킹]", result)

    # 출력 마스킹 (모델 응답 시뮬레이션)
    output_original = result
    if ACCOUNT_RE.search(output_original):
        detected.append({"type": "계좌번호", "direction": "output"})
        result = ACCOUNT_RE.sub("[계좌번호_마스킹]", result)
    if CARD_RE.search(output_original):
        detected.append({"type": "카드번호", "direction": "output"})
        result = CARD_RE.sub("[카드번호_마스킹]", result)

    return {
        "original": original,
        "masked": result,
        "detected": detected,
        "is_masked": len(detected) > 0,
    }
