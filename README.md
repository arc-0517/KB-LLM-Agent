# KB LLM Agent 실습

LangChain 기반 LLM Agent 실습 코드 모음입니다.

---

## 목차

| 주차 | 주제 | 폴더 |
|------|------|------|
| Week 01 | LangChain 기초 · LCEL · Agent · Middleware | `week01_langchain/` |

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
