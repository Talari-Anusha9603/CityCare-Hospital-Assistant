import { useEffect, useRef, useState } from 'react'
import { motion } from 'framer-motion'
import { Bot, Plus, Send, Trash2 } from 'lucide-react'
import Markdown from 'react-markdown'
import gfm from 'remark-gfm'
import { request, useData } from './api'

type Msg = { role: 'user' | 'assistant'; content: string; time: string; error?: boolean }
const now = () => new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
const prompts = ['List all hospital departments.', 'Find a cardiologist.', 'Show doctor consultation fees.', 'What are the OPD timings?', 'Which laboratory tests are available?', 'Explain hospital facilities.', 'What are the insurance policies?']

type Conv = { id: string; title: string; messages: Msg[] }
const KEY = 'citycare-chats'
const load = (): Conv[] => {
  try {
    const saved = JSON.parse(localStorage.getItem(KEY) ?? '[]')
    return Array.isArray(saved) ? saved : []
  } catch { return [] }
}

export function useChat() {
  const [chats, setChats] = useState<Conv[]>(load)
  const [active, setActive] = useState<string | null>(() => chats[0]?.id ?? null)
  const [pending, setPending] = useState<string[]>([])
  const messages = chats.find(c => c.id === active)?.messages ?? []
  const busy = active !== null && pending.includes(active)
  useEffect(() => { try { localStorage.setItem(KEY, JSON.stringify(chats)) } catch { /* storage blocked or full */ } }, [chats])

  async function send(text: string) {
    const message = text.trim()
    if (!message || busy) return
    const id = active ?? Date.now().toString(36) + Math.random().toString(36).slice(2)
    const history = messages.filter(m => !m.error).slice(-8).map(({ role, content }) => ({ role, content: content.slice(0, 4000) }))
    const question: Msg = { role: 'user', content: message, time: now() }
    setChats(all => {
      const old = all.find(c => c.id === id)
      return [{ id, title: old?.title ?? message.slice(0, 40), messages: [...(old?.messages ?? []), question] }, ...all.filter(c => c.id !== id)]
    })
    setActive(id)
    setPending(p => [...p, id])
    let reply: Msg
    try {
      const r = await request<{ response: string }>('chat', { message, history })
      reply = { role: 'assistant', content: r.response, time: now() }
    } catch {
      reply = { role: 'assistant', content: 'I couldn’t get an answer. Check that the API and MCP server are running, then send your question again.', time: now(), error: true }
    }
    // The reply goes to the chat that asked, even if another one is open now.
    setChats(all => all.map(c => c.id === id ? { ...c, messages: [...c.messages, reply] } : c))
    setPending(p => p.filter(x => x !== id))
  }
  const remove = (id: string) => {
    setChats(all => all.filter(c => c.id !== id))
    if (id === active) setActive(null)
  }
  return { chats, active, messages, busy, send, remove, open: setActive, newChat: () => setActive(null) }
}

export default function Chat({ chats, active, messages, busy, send, remove, open, newChat }: ReturnType<typeof useChat>) {
  const [showHistory, setShowHistory] = useState(false)
  const [text, setText] = useState('')
  const end = useRef<HTMLDivElement>(null)
  const { data, error } = useData('health')
  const status = error ? 'API offline' : !data ? 'Checking connection' : !data.mcp_reachable ? 'Hospital data server offline' : !data.groq_key_set ? 'Groq key missing' : 'Services ready'
  useEffect(() => { end.current?.scrollIntoView({ behavior: 'smooth', block: 'nearest' }) }, [messages, busy])
  const submit = () => { if (!busy && text.trim()) { send(text); setText('') } }
  return (
    <div className="flex flex-col md:flex-row gap-3 h-[calc(100dvh-7.5rem)]">
    <nav aria-label="Chat history" className={`card p-3! overflow-y-auto md:block md:w-60 shrink-0 ${showHistory ? 'flex-1' : 'hidden'}`}>
      <div className="flex justify-between mb-2"><h3>Chat history</h3><button className="md:hidden text-sm" onClick={() => setShowHistory(false)}>Back to chat</button></div>
      {!chats.length && <p className="muted text-sm">Your conversations will appear here.</p>}
      {chats.map(c => (
        <div key={c.id} className={`flex items-center gap-1 rounded-lg ${c.id === active ? 'bg-blue-700 text-white' : ''}`}>
          <button className="flex-1 min-w-0 truncate text-left p-2 text-sm" aria-current={c.id === active || undefined} onClick={() => { open(c.id); setShowHistory(false) }}>{c.title}</button>
          <button className="p-2" aria-label={`Delete chat: ${c.title}`} onClick={() => remove(c.id)}><Trash2 size={15} /></button>
        </div>
      ))}
    </nav>
    <div className={`card flex-col flex-1 min-w-0 min-h-0 ${showHistory ? 'hidden md:flex' : 'flex'}`}>
      <div className="flex flex-wrap justify-between gap-2 text-sm muted">
        <span role="status">{status}</span>
        <span className="flex gap-3">
          <button className="md:hidden" onClick={() => setShowHistory(true)}>History</button>
          <button className="flex gap-1 items-center" onClick={() => { newChat(); setText(''); setShowHistory(false) }}><Plus size={15} />New chat</button>
        </span>
      </div>
      <div className="flex-1 overflow-y-auto py-4 space-y-3" aria-live="polite">
        {[{ role: 'assistant', content: 'Hello. Ask me about CityCare’s doctors, departments, tests, timings or policies.', time: '' } as Msg, ...messages].map((m, i) => (
          <motion.div key={i} initial={{ opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }} className={`flex gap-2 ${m.role === 'user' ? 'justify-end' : ''}`}>
            {m.role === 'assistant' && <Bot className="shrink-0 text-[var(--blue)]" />}
            <div className={`max-w-[85%] rounded-2xl px-4 py-2 break-words ${m.role === 'user' ? 'bg-blue-700 text-white whitespace-pre-wrap' : 'border border-[var(--line)]'} ${m.error ? 'border-red-500!' : ''}`}>
              <div className="md">{m.role === 'user' ? m.content : <Markdown remarkPlugins={[gfm]}>{m.content}</Markdown>}</div>
              <small className="opacity-70">{m.time}</small>
            </div>
          </motion.div>
        ))}
        {busy && <motion.p animate={{ opacity: [0.3, 1, 0.3] }} transition={{ repeat: Infinity, duration: 1.2 }} className="muted">Looking up hospital information…</motion.p>}
        <div ref={end} />
      </div>
      <div className="flex gap-2 overflow-x-auto pb-2 shrink-0">{prompts.map(p => <button key={p} className="chip whitespace-nowrap" disabled={busy} onClick={() => send(p)}>{p}</button>)}</div>
      <div className="flex gap-2">
        <textarea className="field flex-1 resize-none" rows={2} maxLength={500} value={text} aria-label="Your question" placeholder="Ask a hospital question" onChange={e => setText(e.target.value)}
          onKeyDown={e => { if (e.key === 'Enter' && !e.shiftKey && !e.nativeEvent.isComposing) { e.preventDefault(); submit() } }} />
        <button className="btn self-end" onClick={submit} disabled={busy || !text.trim()} aria-label="Send"><Send size={18} /></button>
      </div>
    </div>
    </div>
  )
}
