import { useState, useRef } from 'react'

const CODE_INVOKE = `from langchain.chat_models import init_chat_model

model = init_chat_model("gpt-4o-mini")

# invoke() — 응답 완성 후 한 번에 반환
response = model.invoke("질문")
print(response.content)        # 전체 텍스트
print(response.usage_metadata) # 토큰 정보`

const CODE_STREAM = `# stream() — 토큰을 하나씩 실시간 전달
for chunk in model.stream("질문"):
    print(chunk.text, end="", flush=True)

# FastAPI SSE 방식:
# @app.get("/api/stream")
# def stream(message: str):
#     def generate():
#         for chunk in model.stream(message):
#             yield f"data: {json.dumps({'text': chunk.text})}\\n\\n"
#     return StreamingResponse(generate(),
#         media_type="text/event-stream")`

const PRESETS = [
  "퇴직연금(DB형, DC형, IRP)의 차이를 설명해주세요.",
  "주택담보대출 LTV, DTI, DSR을 쉽게 설명해주세요.",
  "Python 제너레이터(yield)란 무엇인지 예제와 함께 설명해주세요.",
]

export default function InvokeStream() {
  const [message, setMessage]           = useState(PRESETS[0])
  const [invokeResult, setInvokeResult] = useState(null)
  const [streamText, setStreamText]     = useState('')
  const [invokeLoading, setInvokeLoading] = useState(false)
  const [streamLoading, setStreamLoading] = useState(false)
  const esRef = useRef(null)

  async function runInvoke() {
    setInvokeResult(null)
    setInvokeLoading(true)
    try {
      const res = await fetch('/api/invoke', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message }),
      })
      const data = await res.json()
      setInvokeResult(data)
    } catch (e) {
      setInvokeResult({ content: '오류: ' + e.message, elapsed_ms: 0, tokens: {} })
    } finally {
      setInvokeLoading(false)
    }
  }

  function runStream() {
    if (esRef.current) esRef.current.close()
    setStreamText('')
    setStreamLoading(true)

    const url = `/api/stream?message=${encodeURIComponent(message)}`
    const es = new EventSource(url)
    esRef.current = es

    es.onmessage = (e) => {
      try {
        const data = JSON.parse(e.data)
        if (data.done) { es.close(); setStreamLoading(false); return }
        if (data.error) { es.close(); setStreamLoading(false); setStreamText('오류: ' + data.error); return }
        setStreamText(prev => prev + (data.text || ''))
      } catch { /* ignore */ }
    }
    es.onerror = () => { es.close(); setStreamLoading(false) }
  }

  return (
    <div className="page">
      <div className="page-header">
        <div className="concept-tag">Notebook 01 — invoke / stream</div>
        <h1>invoke() vs stream()</h1>
        <p>
          같은 질문을 두 가지 방식으로 전송합니다.
          <strong> invoke()</strong>는 응답이 완성되면 한 번에 반환하고,
          <strong> stream()</strong>은 토큰을 실시간으로 전달합니다.
          어떤 차이가 있는지 직접 느껴보세요.
        </p>
      </div>

      <div className="card" style={{ marginBottom: 18 }}>
        <div className="card-header"><span className="card-title">질문 입력</span></div>
        <div className="card-body">
          <textarea value={message} onChange={e => setMessage(e.target.value)} rows={2} />
          <div className="row mt8">
            <span style={{ fontSize: 11, color: 'var(--text-dim)' }}>예시: </span>
            {PRESETS.map(p => (
              <button key={p} className="btn btn-outline" style={{ fontSize: 11, padding: '3px 9px' }}
                onClick={() => setMessage(p)}>
                {p.slice(0, 20)}...
              </button>
            ))}
          </div>
        </div>
      </div>

      <div className="compare-row">

        <div>
          <div className="col-label">invoke() — 전체 완성 후 반환</div>
          <div className="card">
            <div className="card-header">
              <span className="card-title">model.invoke(message)</span>
              <button className="btn btn-primary" onClick={runInvoke} disabled={invokeLoading || !message.trim()}>
                {invokeLoading ? <><div className="spinner" />처리 중...</> : '실행'}
              </button>
            </div>
            <div className="card-body">
              <div className="code-block" style={{ marginBottom: 12 }}>
                <pre>{CODE_INVOKE}</pre>
              </div>
              {invokeLoading && (
                <div className="loading">
                  <div className="dot-anim"><span/><span/><span/></div>
                  <span>LLM이 응답을 생성하는 중... (이 동안 화면에 아무것도 표시되지 않습니다)</span>
                </div>
              )}
              {invokeResult && !invokeLoading && (
                <>
                  <div className="response-box">{invokeResult.content}</div>
                  <div className="response-meta">
                    <span className="meta-chip blue">{invokeResult.elapsed_ms}ms</span>
                    <span className="meta-chip">입력 {invokeResult.tokens?.input || 0} 토큰</span>
                    <span className="meta-chip">출력 {invokeResult.tokens?.output || 0} 토큰</span>
                  </div>
                </>
              )}
              {!invokeResult && !invokeLoading && (
                <div className="response-box empty">실행 버튼을 누르면 응답이 표시됩니다.</div>
              )}
            </div>
          </div>
        </div>

        <div>
          <div className="col-label">stream() — 토큰 단위 실시간 전달</div>
          <div className="card">
            <div className="card-header">
              <span className="card-title">model.stream(message)</span>
              <button className="btn btn-green" onClick={runStream} disabled={streamLoading || !message.trim()}>
                {streamLoading ? <><div className="spinner" />스트리밍 중...</> : '실행'}
              </button>
            </div>
            <div className="card-body">
              <div className="code-block" style={{ marginBottom: 12 }}>
                <pre>{CODE_STREAM}</pre>
              </div>
              <div className={`response-box ${streamLoading ? 'streaming' : ''}`}>
                {streamText || (!streamLoading && <span style={{ color: 'var(--text-dim)', fontStyle: 'italic' }}>실행 버튼을 누르면 토큰이 실시간으로 나타납니다.</span>)}
                {streamLoading && <span className="cursor">▌</span>}
              </div>
              {streamText && !streamLoading && (
                <div className="response-meta">
                  <span className="meta-chip green">스트리밍 완료</span>
                  <span className="meta-chip">{streamText.length}자</span>
                </div>
              )}
            </div>
          </div>
        </div>
      </div>

    </div>
  )
}
