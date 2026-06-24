"""
Week 03 RAG & Observability — Demo API Server
==============================================
React 데모 앱의 백엔드. NB01~NB05에서 배운 RAG 전 과정을 하나로 묶고,
모든 단계(전략 LLM·파싱·청킹·임베딩·검색·생성·피드백)를 Langfuse로 추적한다.

실행:
    cd week03_rag/api
    pip install -r requirements.txt
    uvicorn main:app --reload --port 8000

필요 환경변수(.env):
    OPENAI_API_KEY=sk-...
    LANGFUSE_PUBLIC_KEY=pk-lf-...
    LANGFUSE_SECRET_KEY=sk-lf-...
    LANGFUSE_HOST=https://cloud.langfuse.com   # US: https://us.cloud.langfuse.com
"""
import os
import re
import json
import uuid
import tempfile
import operator
from typing import Annotated, Any, Literal, Optional

from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from typing_extensions import TypedDict, NotRequired

from langchain.chat_models import init_chat_model
from langchain_openai import OpenAIEmbeddings
from langchain_core.documents import Document
from langchain_core.messages import SystemMessage, HumanMessage
from langchain_core.vectorstores import InMemoryVectorStore
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langgraph.graph import StateGraph, START, END

# Langfuse (v3) — LangChain/LangGraph 자동 추적
from langfuse import get_client
from langfuse.langchain import CallbackHandler

# ============================================================
# 앱 / 전역 객체
# ============================================================
app = FastAPI(title="Week 03 RAG & Observability Demo API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173", "http://127.0.0.1:5173",
        "http://localhost:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

model = init_chat_model("gpt-4o-mini", model_provider="openai", temperature=0)

langfuse = get_client()
langfuse_handler = CallbackHandler()

# ── Langfuse 버전 호환 헬퍼 ──────────────────────────────────
# langfuse v3라도 마이너 버전에 따라 메서드명이 다릅니다.
#   - 일부: langfuse.start_as_current_span(name=...)
#   - 일부: langfuse.start_as_current_observation(name=..., as_type="span")
# 어느 쪽이 있든 동작하도록, 없으면 추적 없이도 앱이 죽지 않도록 방어합니다.
import contextlib

def lf_current_span(name: str):
    """버전 무관 current-span 컨텍스트 매니저. 없으면 nullcontext."""
    fn = getattr(langfuse, "start_as_current_span", None)
    if fn:
        try:
            return fn(name=name)
        except Exception:
            pass
    fn = getattr(langfuse, "start_as_current_observation", None)
    if fn:
        for kwargs in ({"name": name, "as_type": "span"}, {"name": name}):
            try:
                return fn(**kwargs)
            except Exception:
                continue
    return contextlib.nullcontext()

def lf_trace_id():
    """현재 활성 trace id (없으면 None)."""
    fn = getattr(langfuse, "get_current_trace_id", None)
    try:
        return fn() if fn else None
    except Exception:
        return None

def lf_span_trace_id(span):
    """span 객체에서 직접 trace id 취득(가장 신뢰). 없으면 현재 컨텍스트에서."""
    for attr in ("trace_id", "trace_context"):
        v = getattr(span, attr, None)
        if isinstance(v, str) and v:
            return v
        if isinstance(v, dict) and v.get("trace_id"):
            return v["trace_id"]
    return lf_trace_id()

def lf_start_span(name: str):
    """현재 OTEL 컨텍스트를 건드리지 않는 span 생성(제너레이터/스트리밍에 안전).
    start_as_current_span(컨텍스트 매니저)을 generator 안에서 쓰면 'Failed to detach
    context' 오류가 나므로, 비-current span을 만들어 수동으로 end() 한다."""
    for attr, kwargs in (("start_span", {"name": name}),
                         ("start_observation", {"name": name, "as_type": "span"})):
        fn = getattr(langfuse, attr, None)
        if not fn:
            continue
        for kw in (kwargs, {"name": name}):
            try:
                return fn(**kw)
            except TypeError:
                continue
            except Exception:
                break
    return None

def lf_end_span(span):
    try:
        if span is not None and hasattr(span, "end"):
            span.end()
    except Exception:
        pass

def lf_finalize(span, *, input=None, output=None, **trace_attrs):
    """단일 Trace에 input/output·세션·태그를 깔끔하게 기록. 버전 차이/실패에 무해.
    langfuse는 trace의 IO를 root observation(span)의 IO에서 자동 유도하므로,
    span.update(input/output)가 핵심이다(Traces 목록 Input/Output 컬럼 표시)."""
    # 1) root observation(span)에 IO 기록 — 이게 가장 확실히 목록에 뜬다
    try:
        if span is not None and hasattr(span, "update"):
            span.update(input=input, output=output)
    except Exception:
        pass

    # 2) trace 속성(session_id·user_id·tags) + IO 보강.
    #    IO 포함 호출이 실패해도(인자 차이) 속성만이라도 남도록 두 번 시도.
    base = {k: v for k, v in trace_attrs.items() if v is not None}
    for attrs in ({**base, "input": input, "output": output}, base):
        if not attrs:
            break
        try:
            if span is not None and hasattr(span, "update_trace"):
                span.update_trace(**attrs)
                return
            fn = getattr(langfuse, "update_current_trace", None)
            if fn:
                fn(**attrs)
                return
        except Exception:
            continue

LANGFUSE_HOST = os.environ.get("LANGFUSE_HOST", "https://cloud.langfuse.com")
MAX_PAGES = 40   # 업로드 PDF는 앞 40쪽까지만 처리(비용·시간 보호)

# 세션별로 구축된 벡터 저장소 보관 (데모 서버 재시작 전까지 유지)
SESSIONS: dict[str, dict] = {}

# ============================================================
# 파싱 — 파서별로 페이지 단위 Document(출처: 파일명·쪽) 생성
# ============================================================
def load_documents(path: str, parser: str, display_name: str) -> list[Document]:
    """parser('pypdf'|'pdfplumber')에 따라 PDF를 페이지 단위 Document로 로딩."""
    docs: list[Document] = []

    if parser == "pdfplumber":
        import pdfplumber
        with pdfplumber.open(path) as pdf:
            for i, page in enumerate(pdf.pages[:MAX_PAGES]):
                parts = [page.extract_text() or ""]
                for tbl in (page.extract_tables() or []):
                    for row in tbl:
                        parts.append(" | ".join((c or "") for c in row))
                text = "\n".join(parts)
                if text.strip():
                    docs.append(Document(page_content=text,
                                         metadata={"source": display_name, "page": i + 1}))
    else:  # pypdf (PyPDFLoader) — 정확한 페이지 메타데이터
        from langchain_community.document_loaders import PyPDFLoader
        from itertools import islice
        pages = list(islice(PyPDFLoader(path).lazy_load(), MAX_PAGES))
        for d in pages:
            if d.page_content.strip():
                label = d.metadata.get("page_label")
                d.metadata["page"] = label or (d.metadata.get("page", 0) + 1)
                d.metadata["source"] = display_name
                docs.append(d)
    return docs

# ============================================================
# 구축 그래프 — 전략(LLM) → 파싱 → 청킹 → 임베딩 (Chaining)
# ============================================================
class Strategy(BaseModel):
    parser: Literal["pypdf", "pdfplumber"] = Field(
        description="표가 중요하면 pdfplumber, 일반 텍스트 위주면 pypdf")
    chunking: Literal["recursive", "semantic"] = Field(
        description="문맥 보존이 매우 중요하면 semantic, 일반적이면 recursive")
    embedding: Literal["small", "large"] = Field(
        description="정밀도가 중요하면 large, 비용·속도 균형이면 small")
    reason: str = Field(description="이 전략을 고른 이유 한 문장")

planner_llm = model.with_structured_output(Strategy)


class BuildState(TypedDict):
    user_intent: str
    doc_features: str
    pdf_path: str
    display_name: str
    strategy: NotRequired[dict]
    docs: NotRequired[list]
    chunks: NotRequired[list]
    store: NotRequired[Any]
    vector_count: NotRequired[int]
    log: Annotated[list, operator.add]


def plan_node(s: BuildState):
    prompt = (
        "당신은 RAG 지식 구축 전략을 설계합니다.\n"
        f"[사용자 의도] {s['user_intent']}\n"
        f"[문서 특징] {s.get('doc_features', '미상')}\n\n"
        "위 정보를 바탕으로 파서·청킹·임베딩 전략을 결정하세요."
    )
    st = planner_llm.invoke(prompt).model_dump()
    return {"strategy": st,
            "log": [f"전략 수립: {st['parser']} / {st['chunking']} / {st['embedding']} — {st['reason']}"]}


def parse_node(s: BuildState):
    docs = load_documents(s["pdf_path"], s["strategy"]["parser"], s["display_name"])
    total = sum(len(d.page_content) for d in docs)
    return {"docs": docs,
            "log": [f"파싱({s['strategy']['parser']}): {len(docs)}쪽 · {total:,}자 추출"]}


def chunk_node(s: BuildState):
    method = s["strategy"]["chunking"]
    if method == "semantic":
        from langchain_experimental.text_splitter import SemanticChunker
        splitter = SemanticChunker(OpenAIEmbeddings(model="text-embedding-3-small"))
    else:
        splitter = RecursiveCharacterTextSplitter(chunk_size=400, chunk_overlap=80)
    chunks = splitter.split_documents(s["docs"])
    return {"chunks": chunks,
            "log": [f"청킹({method}): {len(chunks)}개 조각 (출처 메타데이터 유지)"]}


def embed_node(s: BuildState):
    name = "text-embedding-3-large" if s["strategy"]["embedding"] == "large" else "text-embedding-3-small"
    store = InMemoryVectorStore.from_documents(s["chunks"], embedding=OpenAIEmbeddings(model=name))
    return {"store": store, "vector_count": len(s["chunks"]),
            "log": [f"임베딩({name}): {len(s['chunks'])}개 벡터 저장 완료"]}


_b = StateGraph(BuildState)
_b.add_node("plan", plan_node)
_b.add_node("parse", parse_node)
_b.add_node("chunk", chunk_node)
_b.add_node("embed", embed_node)
_b.add_edge(START, "plan")
_b.add_edge("plan", "parse")
_b.add_edge("parse", "chunk")
_b.add_edge("chunk", "embed")
_b.add_edge("embed", END)
build_app = _b.compile()

# 노드명 → UI 표시용 라벨
STEP_LABELS = {"plan": "전략 수립", "parse": "파싱", "chunk": "청킹", "embed": "임베딩"}

# ============================================================
# 검색 고도화 — 2단계(넓게 검색 → LLM 리랭킹) + 출처
# ============================================================
def llm_rerank(question: str, docs: list[Document], top_n: int = 4, config=None) -> list[Document]:
    listing = "\n\n".join(f"[{i}] {d.page_content[:300]}" for i, d in enumerate(docs))
    prompt = (
        f"질문: {question}\n\n"
        f"아래 후보 문단 중 질문에 답하는 데 가장 도움이 되는 것부터 순서대로 "
        f"번호만 콤마로 나열하세요. 상위 {top_n}개만.\n\n{listing}"
    )
    out = model.invoke(prompt, config=config).content
    order, seen = [int(x) for x in re.findall(r"\d+", out)], []
    for i in order:
        if i < len(docs) and i not in seen:
            seen.append(i)
    if not seen:
        seen = list(range(min(top_n, len(docs))))
    return [docs[i] for i in seen[:top_n]]


def format_context(docs: list[Document]) -> str:
    blocks = []
    for d in docs:
        src, pg = d.metadata.get("source", "?"), d.metadata.get("page", "?")
        blocks.append(f"[출처: {src} p.{pg}]\n{d.page_content}")
    return "\n\n".join(blocks)

# ============================================================
# API
# ============================================================
@app.get("/")
def root():
    return {"status": "ok", "message": "Week 03 RAG & Observability Demo API"}


@app.get("/api/config")
def config():
    """프론트엔드에 Langfuse 연결 상태/호스트 전달."""
    try:
        ok = langfuse.auth_check()
    except Exception:
        ok = False
    return {"langfuse_host": LANGFUSE_HOST, "langfuse_connected": ok}


@app.post("/api/build")
async def build(
    file: UploadFile = File(...),
    intent: str = Form(...),
    doc_features: str = Form(""),
    session_id: Optional[str] = Form(None),
):
    """PDF 업로드 + 사용자 의도 → 전략 수립→파싱→청킹→임베딩 그래프 실행.
    각 단계를 SSE로 실시간 스트리밍하고, 전 과정을 Langfuse 한 Trace로 기록한다."""
    sid = session_id or str(uuid.uuid4())
    raw = await file.read()
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".pdf")
    tmp.write(raw)
    tmp.close()

    def sse(obj: dict) -> str:
        return f"data: {json.dumps(obj, ensure_ascii=False)}\n\n"

    def event_stream():
        # 제너레이터 안에서는 current-span(with) 대신 비-current span을 써야
        # OTEL 'Failed to detach context' 오류가 나지 않는다.
        span = lf_start_span("rag-build")
        trace_id = lf_span_trace_id(span)
        print(f"[build] trace_id={trace_id} session={sid}")
        yield sse({"type": "start", "session_id": sid, "trace_id": trace_id})

        final = {"strategy": None, "vector_count": 0}
        try:
            inputs = {"user_intent": intent, "doc_features": doc_features,
                      "pdf_path": tmp.name, "display_name": file.filename}
            # 콜백 핸들러 없이 span 하나로만 묶어 단일 Trace 유지 (중복 방지)
            for chunk in build_app.stream(inputs):
                for node, update in chunk.items():
                    log = (update.get("log") or [""])[-1]
                    evt = {"type": "step", "node": node,
                           "label": STEP_LABELS.get(node, node), "log": log}
                    if node == "plan":
                        final["strategy"] = update["strategy"]
                        evt["strategy"] = update["strategy"]
                    if node == "chunk":
                        evt["chunk_count"] = len(update.get("chunks", []))
                    if node == "embed":
                        final["vector_count"] = update.get("vector_count", 0)
                        evt["vector_count"] = final["vector_count"]
                        SESSIONS[sid] = {"store": update["store"],
                                         "strategy": final["strategy"],
                                         "filename": file.filename}
                    yield sse(evt)

            lf_finalize(
                span,
                input={"intent": intent, "doc_features": doc_features, "file": file.filename},
                output={"strategy": final["strategy"], "vector_count": final["vector_count"]},
                session_id=sid, tags=["RAG", "build"],
            )
            yield sse({"type": "done", "session_id": sid, "trace_id": trace_id,
                       "strategy": final["strategy"], "vector_count": final["vector_count"]})
        except Exception as e:
            yield sse({"type": "error", "message": str(e)})
        finally:
            lf_end_span(span)
            langfuse.flush()
            try:
                os.unlink(tmp.name)
            except OSError:
                pass

    return StreamingResponse(event_stream(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


class QueryRequest(BaseModel):
    session_id: str
    question: str
    user_id: Optional[str] = "demo-user"


@app.post("/api/query")
async def query(req: QueryRequest):
    """질의 — 넓게 검색 → 리랭킹 → 출처와 함께 생성. Langfuse Trace로 기록."""
    sess = SESSIONS.get(req.session_id)
    if not sess:
        return {"ok": False, "error": "세션을 찾을 수 없습니다. 먼저 문서를 구축(업로드)하세요."}

    store = sess["store"]
    # 비-current span 하나로 깔끔한 단일 Trace 생성 (콜백 핸들러 미사용 → 중복 방지)
    span = lf_start_span("rag-query")
    trace_id = lf_span_trace_id(span)
    print(f"[query] trace_id={trace_id} session={req.session_id}")
    try:
        wide = store.similarity_search(req.question, k=20)
        docs = llm_rerank(req.question, wide, top_n=4)
        context = format_context(docs)
        messages = [
            SystemMessage(
                "당신은 업로드된 문서 기반 답변 도우미입니다. "
                "아래 [자료]에 근거해서만 답하고, 답변 끝에 [출처: 파일명 p.쪽] 형식으로 출처를 표기하세요. "
                "자료에 없으면 모른다고 답하세요."),
            HumanMessage(f"[자료]\n{context}\n\n[질문]\n{req.question}"),
        ]
        answer = model.invoke(messages).content

        sources = []
        seen = set()
        for d in docs:
            key = (d.metadata.get("source"), d.metadata.get("page"))
            if key in seen:
                continue
            seen.add(key)
            sources.append({"source": d.metadata.get("source", "?"),
                            "page": d.metadata.get("page", "?"),
                            "snippet": d.page_content[:160].strip()})

        # Input = 사용자 질의(문자열), Output = 답변 + 출처
        src_label = ", ".join(f"{s['source']} p.{s['page']}" for s in sources)
        lf_finalize(
            span,
            input=req.question,
            output={"answer": answer, "sources": src_label},
            session_id=req.session_id, user_id=req.user_id, tags=["RAG", "query"],
        )
    finally:
        lf_end_span(span)
        langfuse.flush()

    return {"ok": True, "answer": answer, "sources": sources, "trace_id": trace_id}


class FeedbackRequest(BaseModel):
    trace_id: Optional[str] = None
    value: int                 # 1=좋아요, 0=별로예요
    comment: Optional[str] = None


@app.post("/api/feedback")
async def feedback(req: FeedbackRequest):
    """사용자 피드백을 Langfuse Score로 해당 Trace에 부착.
    버전별 메서드/인자 차이를 모두 시도하고, 실패 원인을 서버 로그·응답에 남긴다."""
    if not req.trace_id:
        return {"ok": False, "error": "trace_id가 없어 점수를 연결할 수 없습니다(추적 비활성)."}

    reason = (req.comment or "").strip()
    if req.value == 1:
        comment = "좋아요 👍" + (f" — {reason}" if reason else "")
    else:
        comment = f"별로예요 👎 — {reason}" if reason else "별로예요 👎 (사유 미입력)"

    base = {"trace_id": req.trace_id, "name": "user-feedback",
            "value": req.value, "comment": comment}
    # 메서드(create_score/score) × 인자 변형(data_type 유무, value 타입)을 차례로 시도
    candidates = [
        ("create_score", {**base, "data_type": "NUMERIC"}),
        ("create_score", dict(base)),
        ("create_score", {**base, "data_type": "NUMERIC", "value": float(req.value)}),
        ("score",        {**base, "data_type": "NUMERIC"}),
        ("score",        dict(base)),
    ]

    errors = []
    for method, kwargs in candidates:
        fn = getattr(langfuse, method, None)
        if not fn:
            continue
        try:
            fn(**kwargs)
            langfuse.flush()
            print(f"[feedback] OK via {method}() trace={req.trace_id} "
                  f"value={req.value} reason={reason!r}")
            return {"ok": True, "method": method}
        except TypeError as e:
            errors.append(f"{method}(TypeError): {e}")
        except Exception as e:
            errors.append(f"{method}: {type(e).__name__}: {e}")

    msg = " | ".join(errors) or "사용 가능한 score API가 없습니다."
    print(f"[feedback] FAILED trace={req.trace_id}: {msg}")
    return {"ok": False, "error": msg}
