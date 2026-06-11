import { useState } from 'react'

const CODE = `from pydantic import BaseModel, Field
from typing import Literal

class CustomerInquiry(BaseModel):
    category: Literal["여신","수신","카드","외환","IT","기타"]
    urgency:  Literal["긴급","보통","낮음"]
    summary: str
    recommended_department: str
    estimated_response_time: str

# with_structured_output() — JSON으로 강제 출력
structured_model = model.with_structured_output(CustomerInquiry)
result = structured_model.invoke("고객 문의 텍스트")

# 타입이 보장된 객체로 바로 사용
print(result.category)   # "카드"
print(result.urgency)    # "긴급"
print(result.summary)    # "카드 분실 신고 요청"`

const PRESETS = [
  { label: '카드 긴급', text: '카드를 지하철에 잃어버렸어요! 지금 당장 정지시켜야 합니다!' },
  { label: '대출 문의', text: '전세자금대출을 신청하고 싶은데 어떤 서류가 필요한가요?' },
  { label: '외환',      text: '미국 유학 중인 딸에게 달러를 정기 송금하고 싶습니다.' },
  { label: 'IT 오류',   text: '모바일앱이 자꾸 충돌합니다. 로그인 화면에서 튕겨요.' },
]

const URGENCY_CLASS = { 긴급: 'urgent', 보통: 'normal', 낮음: 'low', 높음: 'urgent' }

export default function StructuredOutput() {
  const [text, setText]       = useState(PRESETS[0].text)
  const [domain, setDomain]   = useState('bank')
  const [result, setResult]   = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError]     = useState(null)

  async function run() {
    setResult(null); setError(null); setLoading(true)
    try {
      const res = await fetch('/api/structured', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: text, domain }),
      })
      const data = await res.json()
      if (data.ok) setResult(data.data)
      else setError(data.error)
    } catch (e) { setError(e.message) }
    setLoading(false)
  }

  return (
    <div className="page">
      <div className="page-header">
        <div className="concept-tag">Notebook 02 — Structured Output</div>
        <h1>Structured Output</h1>
        <p>
          고객 문의를 입력하면 LLM이 자유 텍스트 대신 <strong>정해진 JSON 구조</strong>로 응답합니다.
          Pydantic으로 스키마를 정의하면, 응답을 파싱하지 않고 바로 객체로 사용할 수 있습니다.
        </p>
      </div>

      <div className="demo-grid wide">
        <div className="card">
          <div className="card-header"><span className="card-title">Python 코드</span></div>
          <div className="card-body">
            <div className="code-block">
              <pre>{CODE}</pre>
            </div>
            <div style={{ marginTop: 12, padding: '10px 12px', background: 'var(--purple-bg)', borderRadius: 6, border: '1px solid rgba(124,58,237,0.15)', fontSize: 12, color: 'var(--text-muted)' }}>
              <strong style={{ color: 'var(--purple)' }}>핵심:</strong> 일반 model.invoke()는 문자열을 반환하지만,
              model.with_structured_output()은 Pydantic 모델 인스턴스를 반환합니다.
              result.category, result.urgency처럼 타입 안전하게 접근할 수 있습니다.
            </div>
          </div>
        </div>

        <div>
          <div className="card" style={{ marginBottom: 12 }}>
            <div className="card-header">
              <span className="card-title">문의 입력</span>
              <div className="row" style={{ gap: 5 }}>
                <button className={`btn ${domain === 'bank' ? 'btn-primary' : 'btn-outline'}`}
                  style={{ fontSize: 11, padding: '3px 9px' }}
                  onClick={() => setDomain('bank')}>은행</button>
                <button className={`btn ${domain === 'it' ? 'btn-primary' : 'btn-outline'}`}
                  style={{ fontSize: 11, padding: '3px 9px' }}
                  onClick={() => setDomain('it')}>IT</button>
              </div>
            </div>
            <div className="card-body">
              <div className="row" style={{ marginBottom: 8, flexWrap: 'wrap', gap: 5 }}>
                {PRESETS.map(p => (
                  <button key={p.label} className="btn btn-outline" style={{ fontSize: 11, padding: '2px 7px' }}
                    onClick={() => setText(p.text)}>{p.label}</button>
                ))}
              </div>
              <textarea value={text} onChange={e => setText(e.target.value)} rows={3} />
              <div className="mt8">
                <button className="btn btn-primary" onClick={run} disabled={loading || !text.trim()}>
                  {loading ? <><div className="spinner" />분류 중...</> : '분석'}
                </button>
              </div>
            </div>
          </div>

          {error && (
            <div style={{ padding: 12, background: 'var(--red-bg)', borderRadius: 6, border: '1px solid rgba(220,38,38,0.2)', color: 'var(--red)', fontSize: 12 }}>
              오류: {error}
            </div>
          )}
          {result && (
            <div className="struct-card">
              <div className="struct-card-header">
                <div className="row" style={{ justifyContent: 'space-between' }}>
                  <strong style={{ fontSize: 13 }}>분류 결과</strong>
                  <span className={`badge ${URGENCY_CLASS[result.urgency] || 'blue'}`}>
                    {result.urgency}
                  </span>
                </div>
              </div>
              {Object.entries(result).map(([k, v]) => (
                <div key={k} className="struct-field">
                  <span className="struct-label">{k}</span>
                  <span className="struct-value">
                    {k === 'urgency'
                      ? <span className={`badge ${URGENCY_CLASS[v] || 'blue'}`}>{v}</span>
                      : Array.isArray(v)
                        ? v.map(i => <span key={i} className="badge blue" style={{ marginRight: 4 }}>{i}</span>)
                        : String(v)}
                  </span>
                </div>
              ))}
            </div>
          )}
          {!result && !loading && !error && (
            <div style={{ padding: 20, textAlign: 'center', color: 'var(--text-dim)', fontSize: 12 }}>
              문의를 입력하고 분석 버튼을 누르세요
            </div>
          )}
        </div>
      </div>

    </div>
  )
}
