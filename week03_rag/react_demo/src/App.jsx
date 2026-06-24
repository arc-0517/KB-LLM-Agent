import { useState, useEffect, useRef } from 'react'

const BUILD_STEPS = [
  { node: 'plan',  label: '전략 수립', desc: '의도·문서 특징 → 도구 선택 (LLM)' },
  { node: 'parse', label: '파싱',     desc: '선택된 파서로 텍스트 추출' },
  { node: 'chunk', label: '청킹',     desc: '의미 단위로 조각 분할' },
  { node: 'embed', label: '임베딩',   desc: '벡터로 변환·저장' },
]

const STRATEGY_LABEL = {
  parser:    { pypdf: 'pypdf', pdfplumber: 'pdfplumber' },
  chunking:  { recursive: 'recursive', semantic: 'semantic' },
  embedding: { small: 'embedding-3-small', large: 'embedding-3-large' },
}

// 👎 클릭 시 빠르게 고를 수 있는 사유
const DISLIKE_REASONS = ['근거가 부족해요', '사실과 달라요', '출처가 엉뚱해요', '질문과 안 맞아요']

export default function App() {
  const [cfg, setCfg] = useState({ langfuse_host: '', langfuse_connected: false })

  // 구축 상태
  const [file, setFile] = useState(null)
  const [intent, setIntent] = useState('재무제표의 정확한 수치를 표 단위로 정밀하게 분석하고 싶다. 정확성이 가장 중요하다.')
  const [docFeatures, setDocFeatures] = useState('표(재무제표)가 많은 재무 보고서')
  const [building, setBuilding] = useState(false)
  const [steps, setSteps] = useState([])      // {node,label,desc,status,log}
  const [strategy, setStrategy] = useState(null)
  const [vectorCount, setVectorCount] = useState(0)
  const [sessionId, setSessionId] = useState(null)
  const [buildTrace, setBuildTrace] = useState(null)
  const [built, setBuilt] = useState(false)

  // 채팅 상태
  const [messages, setMessages] = useState([])
  const [question, setQuestion] = useState('')
  const [asking, setAsking] = useState(false)
  const chatEndRef = useRef(null)

  useEffect(() => {
    fetch('/api/config').then(r => r.json()).then(setCfg).catch(() => {})
  }, [])

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, asking])

  // ── 구축 (SSE 스트리밍) ──
  async function handleBuild(e) {
    e.preventDefault()
    if (!file || building) return

    setBuilding(true)
    setBuilt(false)
    setStrategy(null)
    setVectorCount(0)
    setMessages([])
    setSteps(BUILD_STEPS.map((s, i) => ({ ...s, status: i === 0 ? 'active' : 'pending', log: '' })))

    const fd = new FormData()
    fd.append('file', file)
    fd.append('intent', intent)
    fd.append('doc_features', docFeatures)

    try {
      const res = await fetch('/api/build', { method: 'POST', body: fd })
      const reader = res.body.getReader()
      const decoder = new TextDecoder()
      let buf = ''

      while (true) {
        const { value, done } = await reader.read()
        if (done) break
        buf += decoder.decode(value, { stream: true })
        const parts = buf.split('\n\n')
        buf = parts.pop()
        for (const part of parts) {
          const line = part.trim()
          if (!line.startsWith('data:')) continue
          const evt = JSON.parse(line.slice(5).trim())
          handleBuildEvent(evt)
        }
      }
    } catch (err) {
      setSteps(prev => prev.map(s => s.status === 'active' ? { ...s, status: 'error', log: String(err) } : s))
    } finally {
      setBuilding(false)
    }
  }

  function handleBuildEvent(evt) {
    if (evt.type === 'start') {
      setSessionId(evt.session_id)
      setBuildTrace(evt.trace_id)
    } else if (evt.type === 'step') {
      if (evt.strategy) setStrategy(evt.strategy)
      if (evt.vector_count != null) setVectorCount(evt.vector_count)
      setSteps(prev => {
        const idx = prev.findIndex(s => s.node === evt.node)
        return prev.map((s, i) => {
          if (i === idx) return { ...s, status: 'done', log: evt.log }
          if (i === idx + 1 && s.status === 'pending') return { ...s, status: 'active' }
          return s
        })
      })
    } else if (evt.type === 'done') {
      setStrategy(evt.strategy)
      setVectorCount(evt.vector_count)
      setSessionId(evt.session_id)
      setBuildTrace(evt.trace_id)
      setBuilt(true)
    } else if (evt.type === 'error') {
      setSteps(prev => prev.map(s => s.status === 'active' ? { ...s, status: 'error', log: evt.message } : s))
    }
  }

  // ── 질의 ──
  async function handleAsk(e) {
    e.preventDefault()
    const q = question.trim()
    if (!q || !built || asking) return
    setQuestion('')
    setMessages(prev => [...prev, { role: 'user', content: q }])
    setAsking(true)
    try {
      const res = await fetch('/api/query', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ session_id: sessionId, question: q }),
      })
      const data = await res.json()
      if (data.ok) {
        setMessages(prev => [...prev, {
          role: 'assistant', content: data.answer,
          sources: data.sources || [], traceId: data.trace_id, feedback: null,
        }])
      } else {
        setMessages(prev => [...prev, { role: 'assistant', content: `⚠️ ${data.error}`, sources: [] }])
      }
    } catch (err) {
      setMessages(prev => [...prev, { role: 'assistant', content: `⚠️ 요청 실패: ${err}`, sources: [] }])
    } finally {
      setAsking(false)
    }
  }

  // 👎 클릭 → 사유 입력창 열기 (아직 전송 안 함)
  function openDislike(i) {
    setMessages(prev => prev.map((m, idx) => idx === i ? { ...m, reasonOpen: true } : m))
  }
  function setReason(i, text) {
    setMessages(prev => prev.map((m, idx) => idx === i ? { ...m, reasonText: text } : m))
  }
  function closeReason(i) {
    setMessages(prev => prev.map((m, idx) => idx === i ? { ...m, reasonOpen: false } : m))
  }

  // 실제 전송 — value(1/0)와 사유(comment)를 Langfuse로
  async function submitFeedback(i, value, reason) {
    const msg = messages[i]
    if (!msg?.traceId) return
    const r = (reason || '').trim()
    // 낙관적 표시
    setMessages(prev => prev.map((m, idx) =>
      idx === i ? { ...m, feedback: value, reasonOpen: false, savedReason: r, feedbackError: null } : m))
    try {
      const res = await fetch('/api/feedback', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ trace_id: msg.traceId, value, comment: r || null }),
      })
      const data = await res.json().catch(() => ({ ok: false, error: '응답 파싱 실패' }))
      if (!data.ok) {
        // 실패 시 되돌리고 에러 노출(재시도 가능)
        setMessages(prev => prev.map((m, idx) =>
          idx === i ? { ...m, feedback: null, feedbackError: data.error || '기록 실패' } : m))
      }
    } catch (err) {
      setMessages(prev => prev.map((m, idx) =>
        idx === i ? { ...m, feedback: null, feedbackError: String(err) } : m))
    }
  }

  return (
    <div className="app">
      {/* 헤더 */}
      <header className="topbar">
        <div className="brand">
          <div className="brand-mark">RAG</div>
          <div>
            <h1>KB RAG Studio</h1>
            <p>업로드 · 의도 기반 도구 선택 · 질의 · 출처 · Langfuse 추적</p>
          </div>
        </div>
        <a className={'lf-pill' + (cfg.langfuse_connected ? ' ok' : '')}
           href={cfg.langfuse_host || '#'} target="_blank" rel="noreferrer">
          <span className="dot" />
          Langfuse {cfg.langfuse_connected ? '연결됨' : '미연결'}
        </a>
      </header>

      <div className="workspace">
        {/* 좌측 — 지식 구축 */}
        <section className="panel build-panel">
          <div className="panel-head">
            <h2>1 · 지식 구축</h2>
            <span className="panel-sub">파일 업로드 + 의도 → 자동 파이프라인</span>
          </div>

          <form className="build-form" onSubmit={handleBuild}>
            <label className={'dropzone' + (file ? ' filled' : '')}>
              <input type="file" accept="application/pdf"
                     onChange={e => setFile(e.target.files?.[0] || null)} hidden />
              <div className="dz-icon">📄</div>
              <div className="dz-text">
                {file ? file.name : 'PDF 파일을 선택하세요'}
                <span>{file ? `${(file.size / 1024).toFixed(0)} KB` : 'KB 영업보고서 등'}</span>
              </div>
            </label>

            <label className="field">
              <span>사용 의도</span>
              <textarea rows={3} value={intent} onChange={e => setIntent(e.target.value)}
                        placeholder="이 문서를 어떻게 쓰려 하나요?" />
            </label>

            <label className="field">
              <span>문서 특징 <em>(선택)</em></span>
              <input value={docFeatures} onChange={e => setDocFeatures(e.target.value)}
                     placeholder="예: 표가 많은 재무 보고서 / 텍스트 위주" />
            </label>

            <button className="primary-btn" disabled={!file || building}>
              {building ? '구축 중…' : '⚡ 지식 구축 시작'}
            </button>
          </form>

          {/* 파이프라인 스테퍼 */}
          {steps.length > 0 && (
            <div className="pipeline">
              <div className="pipeline-title">구축 파이프라인 <span>실시간</span></div>
              {steps.map((s) => (
                <div key={s.node} className={'pstep ' + s.status}>
                  <div className="pstep-dot">
                    {s.status === 'done' ? '✓' : s.status === 'error' ? '!' : s.status === 'active' ? '' : ''}
                  </div>
                  <div className="pstep-body">
                    <div className="pstep-label">{s.label}</div>
                    <div className="pstep-desc">{s.log || s.desc}</div>
                  </div>
                </div>
              ))}
            </div>
          )}

          {/* 선택된 전략 */}
          {strategy && (
            <div className="strategy-card">
              <div className="strategy-title">선택된 전략</div>
              <div className="badges">
                <span className="badge b-parse">{STRATEGY_LABEL.parser[strategy.parser] || strategy.parser}</span>
                <span className="badge b-chunk">{STRATEGY_LABEL.chunking[strategy.chunking] || strategy.chunking}</span>
                <span className="badge b-embed">{STRATEGY_LABEL.embedding[strategy.embedding] || strategy.embedding}</span>
              </div>
              <p className="strategy-reason">“{strategy.reason}”</p>
              {built && <div className="build-done">✓ {vectorCount}개 벡터 저장 완료 — 이제 질문할 수 있어요</div>}
            </div>
          )}
        </section>

        {/* 우측 — 채팅 */}
        <section className="panel chat-panel">
          <div className="panel-head">
            <h2>2 · 질의 & 출처</h2>
            <span className="panel-sub">
              {built ? `세션 ${sessionId?.slice(0, 8)}…` : '문서를 먼저 구축하세요'}
            </span>
          </div>

          <div className="chat-scroll">
            {messages.length === 0 && (
              <div className="empty-chat">
                <div className="empty-emoji">💬</div>
                <p>{built ? '문서에 대해 무엇이든 물어보세요.' : '왼쪽에서 PDF를 업로드하고 지식을 구축하면\n여기서 대화를 시작할 수 있어요.'}</p>
                {built && (
                  <div className="suggest">
                    {['제25기 당기순이익은 얼마인가요?', '자기자본이익률(ROE)은 몇 %인가요?'].map(s => (
                      <button key={s} onClick={() => setQuestion(s)}>{s}</button>
                    ))}
                  </div>
                )}
              </div>
            )}

            {messages.map((m, i) => (
              <div key={i} className={'msg ' + m.role}>
                {m.role === 'assistant' && <div className="avatar">AI</div>}
                <div className="bubble">
                  <div className="bubble-text">{m.content}</div>

                  {m.sources?.length > 0 && (
                    <div className="sources">
                      <div className="sources-head">근거 출처</div>
                      {m.sources.map((s, j) => (
                        <div key={j} className="source-chip" title={s.snippet}>
                          <span className="src-name">{s.source}</span>
                          <span className="src-page">p.{s.page}</span>
                        </div>
                      ))}
                    </div>
                  )}

                  {m.role === 'assistant' && m.traceId && (
                    <>
                      <div className="bubble-foot">
                        <div className="fb">
                          <button className={m.feedback === 1 ? 'on' : ''}
                                  disabled={m.feedback != null}
                                  onClick={() => submitFeedback(i, 1)}>👍</button>
                          <button className={m.feedback === 0 ? 'on' : ''}
                                  disabled={m.feedback != null}
                                  onClick={() => openDislike(i)}>👎</button>
                        </div>
                        <a className="trace-link" href={cfg.langfuse_host || '#'} target="_blank" rel="noreferrer">
                          🔎 Langfuse trace · {m.traceId.slice(0, 8)}…
                        </a>
                        {m.feedback != null && <span className="fb-sent">피드백 기록됨 ✓</span>}
                        {m.feedback === 0 && m.savedReason && (
                          <span className="fb-reason">사유: {m.savedReason}</span>
                        )}
                        {m.feedbackError && (
                          <span className="fb-error">기록 실패: {m.feedbackError}</span>
                        )}
                      </div>

                      {m.reasonOpen && (
                        <div className="reason-box">
                          <div className="reason-title">어떤 점이 아쉬웠나요? <span>(선택 — 비워도 제출 가능)</span></div>
                          <div className="reason-chips">
                            {DISLIKE_REASONS.map(r => (
                              <button key={r} type="button"
                                      className={m.reasonText === r ? 'sel' : ''}
                                      onClick={() => setReason(i, r)}>{r}</button>
                            ))}
                          </div>
                          <div className="reason-input">
                            <input value={m.reasonText || ''}
                                   onChange={e => setReason(i, e.target.value)}
                                   onKeyDown={e => { if (e.key === 'Enter') submitFeedback(i, 0, m.reasonText) }}
                                   placeholder="이유를 간단히 적어주세요" autoFocus />
                            <button className="reason-submit" onClick={() => submitFeedback(i, 0, m.reasonText)}>제출</button>
                            <button className="reason-cancel" onClick={() => closeReason(i)}>취소</button>
                          </div>
                        </div>
                      )}
                    </>
                  )}
                </div>
              </div>
            ))}

            {asking && (
              <div className="msg assistant">
                <div className="avatar">AI</div>
                <div className="bubble"><div className="typing"><span /><span /><span /></div></div>
              </div>
            )}
            <div ref={chatEndRef} />
          </div>

          <form className="composer" onSubmit={handleAsk}>
            <input value={question} onChange={e => setQuestion(e.target.value)}
                   placeholder={built ? '질문을 입력하세요…' : '먼저 문서를 구축하세요'}
                   disabled={!built || asking} />
            <button className="send-btn" disabled={!built || asking || !question.trim()}>↑</button>
          </form>
        </section>
      </div>

      <footer className="footer">
        구축(전략 LLM·파싱·청킹·임베딩) · 질의(검색·리랭킹·생성) · 피드백 — 모든 단계가
        <strong> Langfuse</strong>에 Trace로 기록됩니다.
      </footer>
    </div>
  )
}
