# KB LLM Agent 실습

LangChain · LangGraph 기반 LLM Agent 실습 코드 모음입니다.

---

## 목차

| 주차 | 주제 | 폴더 |
|------|------|------|
| Week 01 | LangChain 기초 · LCEL · Agent · Middleware | `week01_langchain/` |
| Week 03 | RAG (파싱·청킹·임베딩·검색·생성) & Langfuse Observability | `week03_rag/` |

> 각 주차의 강의 노트북은 저장소에 포함하지 않으며, **터미널 스크립트와 데모 앱(FastAPI 백엔드 + React 프론트엔드)** 만 제공합니다.

---

## Week 01 — LangChain 실습

### 구조

```
week01_langchain/
├── scripts/          # 터미널 대화형 실습 스크립트
│   ├── 01_basics.py       invoke / stream / batch / 멀티턴
│   ├── 02_chain.py        ChatPromptTemplate / LCEL / Structured Output
│   ├── 03_agent.py        Tool 정의 / Agent 대화 / Memory Agent
│   ├── 04_middleware.py   PII 마스킹 / 가드레일 / 컴플라이언스
│   └── 05_memory.py       InMemoryStore / Long-term Memory / Pydantic
├── api/              # React 데모 앱의 FastAPI 백엔드
│   ├── main.py
│   └── requirements.txt
└── react_demo/       # LangChain 개념 시각화 React 앱
    ├── src/
    └── package.json
```

---

## 시작하기

### 1. 저장소 클론

```bash
git clone https://github.com/arc-0517/KB-LLM-Agent.git
cd KB-LLM-Agent
```

### 2. Python 환경 설정

Python 3.11 이상을 권장합니다.

```bash
cd week01_langchain

# 가상환경 생성 및 활성화
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS / Linux
source .venv/bin/activate

# 의존성 설치
pip install -r api/requirements.txt
```

### 3. 환경 변수 설정

`week01_langchain/` 폴더에 `.env` 파일을 생성합니다.

```
OPENAI_API_KEY=sk-...
```

---

## 스크립트 실습 (터미널)

각 스크립트는 번호 메뉴로 실습 항목을 선택하고, 직접 메시지를 입력해 결과를 확인합니다.

```bash
cd week01_langchain/scripts

python 01_basics.py       # invoke / stream / batch / 멀티턴 대화
python 02_chain.py        # ChatPromptTemplate / LCEL 체인 / Structured Output
python 03_agent.py        # Tool 정의 및 Agent 대화
python 04_middleware.py   # PII 마스킹 / 입력-출력 가드레일
python 05_memory.py       # InMemoryStore CRUD / Long-term Memory
```

실행 예시:

```
┌──────────────────────────────────────────┐
│   Week 01 · Script 01 — LangChain 기초   │
├──────────────────────────────────────────┤
│  1  invoke()       단일 응답              │
│  2  stream()       실시간 스트리밍        │
│  3  batch()        다중 질문 병렬 처리    │
│  4  SystemMessage  역할 부여              │
│  5  멀티턴 대화    맥락 유지              │
│  0  종료                                  │
└──────────────────────────────────────────┘
  선택 > 2

  질문: 파이썬 제너레이터를 한 문장으로 설명해줘
  응답: 제너레이터는 yield 키워드를 사용해...
```

---

## React 데모 앱

LangChain 핵심 개념을 브라우저에서 인터랙티브하게 체험할 수 있는 데모 앱입니다.

| 페이지 | 내용 |
|--------|------|
| invoke / stream | 두 방식의 응답 속도 차이를 직접 비교 |
| Structured Output | 고객 문의 → JSON 자동 분류 |
| Tool & Agent | Agent의 Tool 선택 과정 시각화 |
| Memory Chat | InMemorySaver 멀티턴 대화 |
| PII 마스킹 | 전화번호·주민번호 실시간 마스킹 |

### FastAPI 서버 실행

```bash
cd week01_langchain/api
uvicorn main:app --reload --port 8000
```

### React 개발 서버 실행

```bash
cd week01_langchain/react_demo
npm install
npm run dev
```

브라우저에서 `http://localhost:5173` 접속

> FastAPI 서버(8000)가 먼저 실행된 상태여야 데모가 정상 동작합니다.

---

## 요구 사항

| 항목 | 버전 |
|------|------|
| Python | 3.11+ |
| Node.js | 18+ |
| OpenAI API Key | gpt-4o-mini 사용 |

---

# Week 03 — RAG & Observability

LangChain RAG의 전 과정(**파싱 · 청킹 · 임베딩 · 검색 · 생성**)과 **Langfuse 기반 Observability**를 다룹니다.
이 저장소에는 강의 노트북을 제외하고, 배운 내용을 하나로 묶은 풀스택 데모 **KB RAG Studio**(FastAPI 백엔드 + React 프론트엔드)를 제공합니다.

### 구조

```
week03_rag/
├── api/              # KB RAG Studio FastAPI 백엔드
│   ├── main.py            구축 그래프(LangGraph) · 검색/리랭킹/생성 · Langfuse 추적
│   ├── requirements.txt
│   └── .env.example       OPENAI_API_KEY / LANGFUSE_* 예시
└── react_demo/       # KB RAG Studio React 프론트엔드 (Vite)
    ├── src/               App.jsx · App.css · main.jsx
    ├── index.html
    ├── vite.config.js     /api → http://localhost:8000 프록시
    └── package.json
```

### KB RAG Studio — 흐름

**PDF 업로드 → 사용 의도 입력 → (전략 자동 선택) 파싱·청킹·임베딩 실시간 진행 → 질의·답변·출처 표기 → 피드백**,
그리고 **이 모든 단계가 Langfuse Trace로 기록**됩니다.

```
[React UI] ──/api/build (SSE)──▶ [FastAPI] ──▶ LangGraph 구축 그래프 ─┐
           ──/api/query ───────▶            ──▶ 검색·리랭킹·생성      ├─▶ Langfuse
           ──/api/feedback ────▶            ──▶ Score(👍/👎 + 사유)  ─┘
```

### 1. 백엔드 실행

```bash
cd week03_rag/api

# (권장) 가상환경
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt

# 키 설정: 예시 파일을 복사해 실제 키 입력
cp .env.example .env

uvicorn main:app --reload --port 8000
```

`.env` 에 필요한 키:

```
OPENAI_API_KEY=sk-...
LANGFUSE_PUBLIC_KEY=pk-lf-...
LANGFUSE_SECRET_KEY=sk-lf-...
LANGFUSE_HOST=https://cloud.langfuse.com   # US 리전: https://us.cloud.langfuse.com
```

### 2. 프론트엔드 실행

```bash
cd week03_rag/react_demo
npm install
npm run dev        # http://localhost:5173 (/api 요청은 8000으로 프록시)
```

> 백엔드(8000)가 먼저 실행된 상태여야 데모가 정상 동작합니다.

### 3. 사용 흐름

1. 왼쪽에서 **PDF 업로드** + **사용 의도** 입력 → `지식 구축 시작`
2. **구축 파이프라인**(전략 수립 → 파싱 → 청킹 → 임베딩)이 실시간으로 진행되고, 선택된 전략(파서/청킹/임베딩)이 배지로 표시됩니다.
3. 오른쪽 채팅에서 질문 → 답변과 함께 **근거 출처(파일·쪽)** 가 칩으로 표시됩니다.
4. 답변에 **👍/👎 피드백**(👎는 사유 입력 가능) → Langfuse **Score**로 기록됩니다.
5. **Langfuse 링크**로 대시보드에서 Trace(구축·질의·피드백)를 확인합니다.

### API 엔드포인트

| 메서드 | 경로 | 설명 |
|---|---|---|
| GET | `/api/config` | Langfuse 연결 상태·호스트 |
| POST | `/api/build` | PDF+의도 → 구축 그래프 실행 (SSE 스트리밍, Langfuse Trace) |
| POST | `/api/query` | 질의 → 검색·리랭킹·생성 (출처 포함, Langfuse Trace) |
| POST | `/api/feedback` | 답변 피드백(👍/👎 + 사유)을 Langfuse Score로 기록 |

> 데모용으로 벡터 저장소는 서버 메모리(`InMemoryVectorStore`)에 세션별 보관합니다. 서버를 재시작하면 초기화됩니다.
> 업로드 PDF는 비용·시간 보호를 위해 앞 40쪽까지만 처리합니다(`MAX_PAGES`).

---

## 요구 사항 (Week 03)

| 항목 | 버전/비고 |
|------|------|
| Python | 3.11+ |
| Node.js | 18+ |
| OpenAI API Key | gpt-4o-mini · text-embedding-3 사용 |
| Langfuse | Cloud(무료) 또는 self-host — Public/Secret Key, Host |
