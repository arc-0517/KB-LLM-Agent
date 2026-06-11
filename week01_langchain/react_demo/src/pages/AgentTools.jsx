import { useState, useEffect } from 'react'

const CODE = `from langchain.tools import tool
from langchain.agents import create_agent

# 1. @tool 데코레이터로 Tool 정의
@tool
def get_account_balance(account_number: str) -> str:
    """고객의 계좌 잔고를 조회합니다."""
    return "잔고: 15,230,500원"

@tool
def calculate_loan_interest(principal: int,
                             annual_rate: float, months: int) -> str:
    """대출 이자를 계산합니다."""
    interest = principal * (annual_rate/100) * (months/12)
    return f"이자: {interest:,.0f}원"

# 2. Agent 생성 — tools 리스트 전달
agent = create_agent(model=model, tools=[
    get_account_balance,
    calculate_loan_interest,
    get_exchange_rate,
    get_stock_price,
    get_weather,
])

# 3. Agent 실행 — LLM이 필요한 Tool을 자동 선택
result = agent.invoke({
    "messages": [{"role": "user", "content": "달러 환율이랑 2억 4.5% 3년 이자 계산해줘"}]
})
# 내부: HumanMsg → AIMsg(tool_calls) → ToolMsg → AIMsg(최종)
print(result["messages"][-1].content)`

const PRESETS = [
  '계좌 110-123-456789 잔고 확인해주세요.',
  '2억원을 연 4.5%로 3년 대출하면 이자가 얼마인가요?',
  '달러 환율과 삼성전자 주가를 알려주세요.',
  '서울 날씨와 엔화 환율을 함께 알려주세요.',
  '박지훈 신용등급 확인하고 주담대 금리도 알려주세요.',
]

const TYPE_LABEL = { human: 'U', ai: 'A', tool: 'T', system: 'S' }
const TYPE_CLASS = { human: 'user', ai: 'ai', tool: 'tool', system: 'ai' }

export default function AgentTools() {
  const [tools, setTools]     = useState([])
  const [message, setMessage] = useState(PRESETS[0])
  const [result, setResult]   = useState(null)
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    fetch('/api/agent/tools').then(r => r.json()).then(d => setTools(d.tools || [])).catch(() => {})
  }, [])

  async function run() {
    setResult(null); setLoading(true)
    try {
      const res = await fetch('/api/agent/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message }),
      })
      setResult(await res.json())
    } catch (e) { setResult({ answer: '오류: ' + e.message, steps: [] }) }
    setLoading(false)
  }

  return (
    <div className="page">
      <div className="page-header">
        <div className="concept-tag">Notebook 03 — Tool & Agent</div>
        <h1>Tool & Agent</h1>
        <p>
          Agent는 사용자의 요청을 분석하여 등록된 Tool 중 필요한 것을 <strong>스스로 선택</strong>합니다.
          아래에서 Agent의 사고 과정(어떤 Tool을 호출했는지)을 단계별로 확인하세요.
        </p>
      </div>

      <div className="demo-grid wide">
        <div>
          <div className="card" style={{ marginBottom: 12 }}>
            <div className="card-header"><span className="card-title">Python 코드</span></div>
            <div className="card-body no-pad">
              <div className="code-block"><pre style={{ padding: 14 }}>{CODE}</pre></div>
            </div>
          </div>

          <div className="card">
            <div className="card-header"><span className="card-title">등록된 Tool 목록</span></div>
            <div className="card-body" style={{ padding: '8px 14px' }}>
              {tools.length === 0
                ? <div style={{ color: 'var(--text-dim)', fontSize: 12 }}>API 서버 연결 중...</div>
                : tools.map(t => (
                  <div key={t.name} style={{ padding: '7px 0', borderBottom: '1px solid var(--border)', display: 'flex', gap: 10, alignItems: 'flex-start' }}>
                    <span className="tool-call-chip">{t.name}()</span>
                    <div>
                      <div style={{ fontSize: 12, color: 'var(--text)' }}>{t.description?.slice(0, 50)}...</div>
                      <div style={{ fontSize: 11, color: 'var(--text-dim)', marginTop: 2 }}>인자: {t.args?.join(', ')}</div>
                    </div>
                  </div>
                ))
              }
            </div>
          </div>
        </div>

        <div>
          <div className="card" style={{ marginBottom: 12 }}>
            <div className="card-header">
              <span className="card-title">Agent에게 질문</span>
              <button className="btn btn-primary" onClick={run} disabled={loading || !message.trim()}>
                {loading ? <><div className="spinner" />처리 중...</> : '실행'}
              </button>
            </div>
            <div className="card-body">
              <textarea value={message} onChange={e => setMessage(e.target.value)} rows={2} />
              <div className="row mt8" style={{ flexWrap: 'wrap', gap: 5 }}>
                {PRESETS.map((p, i) => (
                  <button key={i} className="btn btn-outline" style={{ fontSize: 11, padding: '2px 7px' }}
                    onClick={() => setMessage(p)}>{p.slice(0, 18)}...</button>
                ))}
              </div>
            </div>
          </div>

          {loading && (
            <div className="card">
              <div className="card-body">
                <div className="loading"><div className="dot-anim"><span/><span/><span/></div><span>Agent가 Tool을 선택하고 실행하는 중...</span></div>
              </div>
            </div>
          )}
          {result && (
            <div className="card">
              <div className="card-header">
                <span className="card-title">실행 단계</span>
                <span className="meta-chip blue">Tool 호출 {result.tool_calls_count}회</span>
              </div>
              <div className="card-body">
                <div className="step-list">
                  {result.steps?.map((step, i) => (
                    <div key={i} className="step-item">
                      <div className={`step-icon ${TYPE_CLASS[step.type] || 'ai'}`}>
                        {TYPE_LABEL[step.type] || 'A'}
                      </div>
                      <div className="step-body">
                        <div className="step-type">{step.type}</div>
                        {step.tool_calls?.map((tc, j) => (
                          <span key={j} className="tool-call-chip">
                            {tc.name}({Object.entries(tc.args || {}).map(([k,v]) => `${k}=${JSON.stringify(v)}`).join(', ')})
                          </span>
                        ))}
                        {step.content && (
                          <div className="step-content">{step.content.slice(0, 120)}{step.content.length > 120 && '...'}</div>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
                <div className="divider" />
                <div style={{ fontWeight: 600, fontSize: 12, marginBottom: 7, color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.5px' }}>최종 답변</div>
                <div className="response-box">{result.answer}</div>
              </div>
            </div>
          )}
        </div>
      </div>

    </div>
  )
}
