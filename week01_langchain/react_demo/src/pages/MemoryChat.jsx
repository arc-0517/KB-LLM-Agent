import { useState, useRef, useEffect } from 'react'

const CODE = `from langgraph.checkpoint.memory import InMemorySaver
from langchain.agents import create_agent

# Checkpointer를 연결하면 대화가 저장됩니다
memory_agent = create_agent(
    model=model,
    tools=[...],
    checkpointer=InMemorySaver(),
)

# thread_id로 세션을 구분합니다
config = {"configurable": {"thread_id": "customer_001"}}

# 1차 대화
r1 = memory_agent.invoke(
    {"messages": [{"role": "user", "content": "저는 이영희입니다."}]},
    config   # ← 같은 config를 전달
)

# 2차 대화 — 이전 맥락을 기억합니다
r2 = memory_agent.invoke(
    {"messages": [{"role": "user", "content": "제 이름이 뭐죠?"}]},
    config   # ← 같은 thread_id
)
# → "이영희"라고 기억합니다`

const SUGGESTIONS = [
  '안녕하세요, 저는 김민준이고 직업은 개발자입니다.',
  '제 이름이 뭐라고 했죠?',
  '제 직업도 기억하나요?',
  '지금까지 우리가 어떤 대화를 했는지 요약해주세요.',
]

function genThreadId() {
  return 'session_' + Math.random().toString(36).slice(2, 8)
}

export default function MemoryChat() {
  const [threadId, setThreadId] = useState(genThreadId())
  const [messages, setMessages] = useState([])
  const [input, setInput]       = useState('')
  const [loading, setLoading]   = useState(false)
  const [turnInfo, setTurnInfo] = useState(null)
  const bottomRef = useRef(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  async function send() {
    if (!input.trim() || loading) return
    const userMsg = input.trim()
    setInput('')
    setMessages(prev => [...prev, { role: 'user', content: userMsg }])
    setLoading(true)

    try {
      const res = await fetch('/api/memory/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: userMsg, thread_id: threadId }),
      })
      const data = await res.json()
      setMessages(prev => [...prev, { role: 'ai', content: data.answer }])
      setTurnInfo({ turn: data.turn, total: data.total_messages })
    } catch (e) {
      setMessages(prev => [...prev, { role: 'ai', content: '오류: ' + e.message }])
    }
    setLoading(false)
  }

  function newSession() {
    setThreadId(genThreadId())
    setMessages([{ role: 'system', content: '새 세션이 시작되었습니다. 이전 대화가 초기화되었습니다.' }])
    setTurnInfo(null)
  }

  function onKeyDown(e) {
    if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); send() }
  }

  return (
    <div className="page">
      <div className="page-header">
        <div className="concept-tag">Notebook 03 — InMemorySaver</div>
        <h1>Memory Chat</h1>
        <p>
          <strong>InMemorySaver</strong>를 연결한 Agent는 이전 대화를 기억합니다.
          이름이나 정보를 알려준 후 다시 물어보면 기억하는지 확인하세요.
          <strong> 새 세션 시작</strong> 버튼을 누르면 메모리가 초기화됩니다.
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
            <div className="card-header"><span className="card-title">세션 정보</span></div>
            <div className="card-body">
              <div className="struct-field" style={{ padding: '8px 0', borderBottom: '1px solid var(--border)' }}>
                <span className="struct-label">thread_id</span>
                <code style={{ fontSize: 11, color: 'var(--accent)', fontFamily: 'var(--mono)' }}>{threadId}</code>
              </div>
              <div className="struct-field" style={{ padding: '8px 0', borderBottom: '1px solid var(--border)' }}>
                <span className="struct-label">대화 턴</span>
                <span className="struct-value">{turnInfo ? `${turnInfo.turn}회` : '-'}</span>
              </div>
              <div className="struct-field" style={{ padding: '8px 0' }}>
                <span className="struct-label">누적 메시지</span>
                <span className="struct-value">{turnInfo ? `${turnInfo.total}개` : '-'}</span>
              </div>
              <div className="mt12">
                <button className="btn btn-danger" onClick={newSession}>새 세션 시작</button>
              </div>
              <div style={{ marginTop: 10, fontSize: 11, color: 'var(--text-dim)', lineHeight: 1.6 }}>
                thread_id가 바뀌면 이전 대화를 전혀 모르는 새 Agent와 대화합니다.
                같은 thread_id이면 이전 맥락을 기억합니다.
              </div>
            </div>
          </div>
        </div>

        <div>
          <div className="card" style={{ height: 500, display: 'flex', flexDirection: 'column' }}>
            <div className="card-header">
              <span className="card-title">대화 (thread: {threadId})</span>
              {turnInfo && <span className="meta-chip blue">{turnInfo.turn}번째 대화</span>}
            </div>

            <div className="chat-messages" style={{ flex: 1, maxHeight: '100%' }}>
              {messages.length === 0 && (
                <div style={{ textAlign: 'center', color: 'var(--text-dim)', fontSize: 12, padding: '20px 0' }}>
                  아래 입력창에 메시지를 입력하세요.<br/>
                  이름이나 정보를 알려주고 나중에 다시 물어보세요.
                </div>
              )}
              {messages.map((m, i) => (
                <div key={i} className={`chat-bubble ${m.role === 'user' ? 'user' : m.role === 'system' ? 'system' : 'ai'}`}>
                  {m.content}
                </div>
              ))}
              {loading && (
                <div className="chat-bubble ai">
                  <div className="dot-anim"><span/><span/><span/></div>
                </div>
              )}
              <div ref={bottomRef} />
            </div>

            <div className="chat-input-row">
              <textarea
                value={input}
                onChange={e => setInput(e.target.value)}
                onKeyDown={onKeyDown}
                placeholder="메시지 입력 (Enter로 전송, Shift+Enter 줄바꿈)"
                style={{ resize: 'none' }}
              />
              <button className="btn btn-primary" onClick={send} disabled={loading || !input.trim()}>
                {loading ? <div className="spinner" /> : '전송'}
              </button>
            </div>
          </div>

          <div style={{ marginTop: 10 }}>
            <div style={{ fontSize: 11, color: 'var(--text-dim)', marginBottom: 5 }}>추천 메시지</div>
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 5 }}>
              {SUGGESTIONS.map(s => (
                <button key={s} className="btn btn-outline" style={{ fontSize: 11, padding: '3px 9px' }}
                  onClick={() => setInput(s)}>{s.slice(0, 22)}...</button>
              ))}
            </div>
          </div>
        </div>
      </div>

    </div>
  )
}
