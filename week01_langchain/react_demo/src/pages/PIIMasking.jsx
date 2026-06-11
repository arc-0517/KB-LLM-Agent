import { useState, useEffect } from 'react'

const CODE_INPUT = `import re
from langchain.agents.middleware import PIIMiddleware, before_agent

# 방법 1: PIIMiddleware (LangChain 내장)
phone_mask = PIIMiddleware(
    pii_type="phone_number",
    detector=r"01[016789]-?\\d{3,4}-?\\d{4}",
    strategy="mask",
    apply_to_input=True,
)

# 방법 2: before_agent (커스텀)
@before_agent
def password_mask(state, runtime):
    last = state["messages"][-1]
    content = last.content
    content = re.sub(
        r"(비밀번호)\\s*[:=]?\\s*(\\S+)",
        r"\\1: [마스킹됨]",
        content
    )
    last.content = content
    return None

agent = create_agent(
    model=model, tools=[...],
    middleware=[phone_mask, password_mask],
)`

const CODE_OUTPUT = `from langchain.agents.middleware import after_agent

# 모델 답변에서 계좌번호/카드번호 마스킹
@after_agent
def output_pii_mask(state, runtime):
    last = state["messages"][-1]
    if not isinstance(last, AIMessage): return None
    # 계좌번호: 110-123-456789
    last.content = re.sub(
        r"\\d{3}-\\d{3}-\\d{6}",
        "[계좌번호-마스킹]",
        last.content
    )
    # 카드번호: 1234-5678-9012-3456
    last.content = re.sub(
        r"\\d{4}[-\\s]?\\d{4}[-\\s]?\\d{4}[-\\s]?\\d{4}",
        "[카드번호-마스킹]",
        last.content
    )
    return None`

const SAMPLES = [
  { label: '전화번호', text: '고객 박민수(010-9876-5432)가 계좌 이체 문의를 했습니다.' },
  { label: '주민번호', text: '신청인 생년월일: 850101-1234567 확인 요청.' },
  { label: '비밀번호', text: '비밀번호 P@ssw0rd123으로 로그인이 안 됩니다.' },
  { label: '계좌번호', text: '제 계좌 110-123-456789 잔고와 카드 1234-5678-9012-3456 정지 요청입니다.' },
  { label: '복합',     text: '홍길동(주민번호: 900101-1234567, 전화: 010-1111-2222)의 비밀번호는 abc1234! 입니다.' },
]

const DIRECTION_LABEL = { input: '입력 마스킹', output: '출력 마스킹' }
const TYPE_COLOR = {
  전화번호: '#dc2626', 주민번호: '#ea580c',
  비밀번호: '#7c3aed', 계좌번호: '#2563eb', 카드번호: '#0891b2',
}

function highlight(text) {
  const masks = ['[전화번호_마스킹]', '[주민번호_마스킹]', '[비밀번호_마스킹]', '[계좌번호-마스킹]', '[카드번호-마스킹]']
  let result = text
  masks.forEach(m => {
    result = result.split(m).join(`<span class="pii-masked">${m}</span>`)
  })
  return result
}

export default function PIIMasking() {
  const [text, setText]       = useState(SAMPLES[4].text)
  const [result, setResult]   = useState(null)
  const [loading, setLoading] = useState(false)
  const [autoMode, setAuto]   = useState(false)

  useEffect(() => {
    if (!autoMode) return
    const tid = setTimeout(() => analyze(), 400)
    return () => clearTimeout(tid)
  }, [text, autoMode])

  async function analyze() {
    if (!text.trim()) return
    setLoading(true)
    try {
      const res = await fetch('/api/pii/analyze', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text }),
      })
      setResult(await res.json())
    } catch { setResult(null) }
    setLoading(false)
  }

  return (
    <div className="page">
      <div className="page-header">
        <div className="concept-tag">Notebook 04 — PII & Middleware</div>
        <h1>PII 마스킹</h1>
        <p>
          금융 서비스에서 고객의 <strong>전화번호·주민번호·비밀번호</strong>가 LLM에 그대로 전달되면 개인정보보호법 위반이 될 수 있습니다.
          Middleware로 입력 마스킹과 출력 마스킹을 적용하는 방법을 확인하세요.
        </p>
      </div>

      <div className="demo-grid wide">
        <div>
          <div className="card" style={{ marginBottom: 12 }}>
            <div className="card-header"><span className="card-title">입력 마스킹 코드</span></div>
            <div className="card-body no-pad">
              <div className="code-block"><pre style={{ padding: 14, fontSize: 11 }}>{CODE_INPUT}</pre></div>
            </div>
          </div>
          <div className="card">
            <div className="card-header"><span className="card-title">출력 마스킹 코드</span></div>
            <div className="card-body no-pad">
              <div className="code-block"><pre style={{ padding: 14, fontSize: 11 }}>{CODE_OUTPUT}</pre></div>
            </div>
          </div>
        </div>

        <div>
          <div className="card" style={{ marginBottom: 12 }}>
            <div className="card-header">
              <span className="card-title">마스킹 테스트</span>
              <label style={{ display: 'flex', alignItems: 'center', gap: 5, fontSize: 12, cursor: 'pointer', color: 'var(--text-muted)' }}>
                <input type="checkbox" checked={autoMode} onChange={e => setAuto(e.target.checked)} />
                실시간
              </label>
            </div>
            <div className="card-body">
              <div className="row" style={{ marginBottom: 8, flexWrap: 'wrap', gap: 5 }}>
                {SAMPLES.map(s => (
                  <button key={s.label} className="btn btn-outline" style={{ fontSize: 11, padding: '2px 7px' }}
                    onClick={() => setText(s.text)}>{s.label}</button>
                ))}
              </div>
              <textarea value={text} onChange={e => setText(e.target.value)}
                placeholder="PII가 포함된 텍스트를 입력하세요..." rows={3} />
              {!autoMode && (
                <div className="mt8">
                  <button className="btn btn-primary" onClick={analyze} disabled={loading || !text.trim()}>
                    {loading ? <><div className="spinner" />분석 중...</> : '마스킹 분석'}
                  </button>
                </div>
              )}
            </div>
          </div>

          {result && (
            <>
              <div style={{ marginBottom: 10 }}>
                <div style={{ fontSize: 11, color: 'var(--text-muted)', marginBottom: 6 }}>
                  탐지된 PII {result.detected?.length}건
                </div>
                <div className="detected-list">
                  {result.detected?.length === 0
                    ? <span style={{ fontSize: 12, color: 'var(--green)', fontWeight: 500 }}>PII 없음 — 안전합니다</span>
                    : result.detected?.map((d, i) => (
                      <span key={i} style={{
                        padding: '2px 9px', borderRadius: 4, fontSize: 12, fontWeight: 600,
                        background: `${TYPE_COLOR[d.type] || '#64748b'}18`,
                        color: TYPE_COLOR[d.type] || '#64748b',
                        border: `1px solid ${TYPE_COLOR[d.type] || '#64748b'}30`,
                      }}>
                        {d.type} ({DIRECTION_LABEL[d.direction]})
                      </span>
                    ))
                  }
                </div>
              </div>

              <div className="pii-diff">
                <div>
                  <div className="pii-box before">
                    <div className="pii-box-label">원본 (LLM에 전달 금지)</div>
                    {result.original}
                  </div>
                </div>
                <div>
                  <div className="pii-box after">
                    <div className="pii-box-label">마스킹 후 (LLM 전달 가능)</div>
                    <span dangerouslySetInnerHTML={{ __html: highlight(result.masked) }} />
                  </div>
                </div>
              </div>
            </>
          )}
          {!result && !loading && (
            <div style={{ padding: 20, textAlign: 'center', color: 'var(--text-dim)', fontSize: 12 }}>
              텍스트를 입력하고 분석하세요
            </div>
          )}
        </div>
      </div>

    </div>
  )
}
