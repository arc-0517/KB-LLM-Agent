import { Link } from 'react-router-dom'

const DEMOS = [
  {
    path: '/invoke-stream',
    nb: 'Notebook 01',
    title: 'invoke() vs stream()',
    desc: '같은 질문을 invoke와 stream 두 가지 방식으로 전송합니다. 챗봇 UX에서 왜 stream이 필요한지 직접 체감하세요.',
    tags: ['invoke()', 'stream()', 'batch()', 'SSE'],
  },
  {
    path: '/structured',
    nb: 'Notebook 02',
    title: 'Structured Output',
    desc: '고객 문의를 입력하면 카테고리·긴급도·담당부서를 JSON으로 추출합니다. CRM 자동화에 바로 쓸 수 있는 패턴입니다.',
    tags: ['Pydantic', 'with_structured_output()', 'LCEL'],
  },
  {
    path: '/agent',
    nb: 'Notebook 03',
    title: 'Tool & Agent',
    desc: 'Agent가 잔고조회·이자계산·환율조회 Tool 중 필요한 것을 스스로 선택해 답변합니다. 내부 사고 단계를 시각화합니다.',
    tags: ['@tool', 'create_agent()', 'tool_calls'],
  },
  {
    path: '/memory',
    nb: 'Notebook 03',
    title: 'Memory Chat',
    desc: 'InMemorySaver를 연결한 채팅 데모입니다. 이전 대화를 기억하는 Agent와 기억하지 못하는 Agent를 비교해보세요.',
    tags: ['InMemorySaver', 'thread_id', '멀티턴'],
  },
  {
    path: '/pii',
    nb: 'Notebook 04',
    title: 'PII 마스킹',
    desc: '전화번호·주민번호·비밀번호를 입력하면 LLM에 전달되기 전에 실시간으로 마스킹됩니다. 금융 컴플라이언스 필수 패턴.',
    tags: ['PIIMiddleware', 'before_agent', '개인정보보호'],
  },
]

export default function Home() {
  return (
    <div className="page">
      <div className="page-header">
        <div className="concept-tag">Week 01 — LangChain 1.0+</div>
        <h1>실습 데모 앱</h1>
        <p>
          노트북에서 배운 LangChain 코드가 실제 서비스에서 어떻게 동작하는지 직접 확인하세요.
          각 데모 페이지는 <strong>Python 코드 스니펫</strong>과 <strong>라이브 인터랙션</strong>을 함께 보여줍니다.
        </p>
      </div>

      <div style={{
        background: 'var(--yellow-bg)',
        border: '1px solid rgba(180,83,9,0.2)',
        borderRadius: 6,
        padding: '10px 14px',
        marginBottom: 22,
        fontSize: 12,
        color: 'var(--yellow)',
        display: 'flex',
        alignItems: 'center',
        gap: 8,
      }}>
        <span style={{ fontWeight: 600 }}>주의</span>
        데모를 실행하려면 FastAPI 서버가 먼저 실행 중이어야 합니다.
        {' '}
        <code style={{ background: 'rgba(0,0,0,0.06)', padding: '1px 6px', borderRadius: 4, fontFamily: 'var(--mono)' }}>
          cd api &amp;&amp; uvicorn main:app --reload
        </code>
      </div>

      <div className="home-grid">
        {DEMOS.map(d => (
          <Link key={d.path} to={d.path} className="home-card">
            <div className="hc-nb">{d.nb}</div>
            <h3>{d.title}</h3>
            <p>{d.desc}</p>
            <div className="hc-tags">
              {d.tags.map(t => <span key={t} className="hc-tag">{t}</span>)}
            </div>
          </Link>
        ))}
      </div>

    </div>
  )
}
