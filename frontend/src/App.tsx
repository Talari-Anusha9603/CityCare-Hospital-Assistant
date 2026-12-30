import { useEffect, useState } from 'react'
import { motion } from 'framer-motion'
import { Home, MessageCircle, Building2, Stethoscope, FlaskConical, Hospital, Shield, Info as About, Sun, Moon, Menu, PanelLeft, Phone, CircleUser, Clock } from 'lucide-react'
import Chat, { useChat } from './Chat'
import { Departments, Doctors, Laboratory, Info } from './pages'
import { useData } from './api'

const nav = [['home', 'Home', Home], ['chat', 'AI Chat Assistant', MessageCircle], ['departments', 'Departments', Building2], ['doctors', 'Doctors', Stethoscope], ['laboratory', 'Laboratory', FlaskConical], ['hospital', 'Hospital Information', Hospital], ['insurance', 'Insurance and Policies', Shield], ['about', 'About', About]] as const
const current = () => nav.find(n => n[0] === location.hash.slice(1))?.[0] ?? 'home'

function Dashboard() {
  const deps = useData('departments').data, docs = useData('doctors').data, info = useData('hospital-info').data
  const opd = info?.opd_information.opd_timings
  const quick = [['departments', 'Explore departments', Building2], ['doctors', 'Find a doctor', Stethoscope], ['laboratory', 'Laboratory tests', FlaskConical], ['hospital', 'OPD timings', Clock], ['hospital', 'Hospital information', Hospital]] as const
  return <div className="space-y-4">
    <section className="rounded-3xl p-6 md:p-10 text-white bg-linear-to-br from-[#08173a] via-[#173fa8] to-[#0788a8]">
      <h1 className="text-3xl md:text-5xl max-w-xl">Welcome to CityCare Hospital</h1>
      <p className="my-3">Your intelligent hospital information assistant.</p>
      <a href="#chat" className="btn bg-white! text-blue-900!"><MessageCircle size={18} />Start chatting</a>
      <svg viewBox="0 0 600 80" className="w-full mt-6" aria-hidden><motion.path d="M0 45H180l18-12 16 12h40l14-38 22 68 18-30h50q22-30 44 0H600" fill="none" stroke="#67e8f9" strokeWidth="3" initial={{ pathLength: 0 }} animate={{ pathLength: 1 }} transition={{ duration: 2 }} /></svg>
    </section>
    <div className="grid-cards">{quick.map(([to, text, Icon]) => <motion.a whileHover={{ y: -3 }} href={'#' + to} key={text} className="card flex gap-3"><Icon className="text-[var(--blue)]" />{text}</motion.a>)}</div>
    <div className="card flex flex-wrap gap-8">
      <p><b className="text-2xl block">{deps?.length ?? '–'}</b>Departments listed</p>
      <p><b className="text-2xl block">{docs?.length ?? '–'}</b>Doctors listed</p>
      <p><b className="text-2xl block">{opd ? `${opd.start}–${opd.end}` : '–'}</b>OPD, Monday to Saturday</p>
      <p><b className="text-2xl block">112 / 108</b>Emergency and Karnataka ambulance</p>
    </div>
  </div>
}

export default function App() {
  const [page, setPage] = useState(current), [open, setOpen] = useState(false), [small, setSmall] = useState(false)
  const [dark, setDark] = useState(() => document.documentElement.classList.contains('dark'))
  const chat = useChat()
  useEffect(() => { const f = () => { setPage(current()); setOpen(false) }; addEventListener('hashchange', f); return () => removeEventListener('hashchange', f) }, [])
  useEffect(() => { document.documentElement.classList.toggle('dark', dark); try { localStorage.theme = dark ? 'dark' : 'light' } catch { /* storage blocked */ } }, [dark])
  const title = nav.find(n => n[0] === page)![1]
  return <div className="flex min-h-dvh">
    {open && <button className="fixed inset-0 bg-black/50 z-10 md:hidden" aria-label="Close menu" onClick={() => setOpen(false)} />}
    <aside className={`fixed md:sticky top-0 h-dvh z-20 flex flex-col gap-1 p-3 overflow-y-auto bg-[#08173a] text-white shrink-0 transition-all ${open ? '' : 'max-md:-translate-x-full max-md:invisible'} w-64 ${small ? 'md:w-20' : ''}`}>
      <p className="font-bold text-xl p-2 flex gap-2"><Hospital className="text-cyan-300 shrink-0" /><span className={small ? 'md:hidden' : ''}>CityCare</span></p>
      <p className={`text-xs px-2 mb-3 text-cyan-200 ${small ? 'md:hidden' : ''}`}>Care Today, Healthier Tomorrow.</p>
      <nav>{nav.map(([id, text, Icon]) => <a key={id} href={'#' + id} title={text} aria-label={text} onClick={() => setOpen(false)} aria-current={page === id ? 'page' : undefined} className={`flex gap-3 p-3 rounded-xl ${page === id ? 'bg-blue-700' : 'hover:bg-white/10'}`}><Icon size={20} className="shrink-0" /><span className={small ? 'md:hidden' : ''}>{text}</span></a>)}</nav>
      <div className={`mt-auto text-sm border border-red-400/60 rounded-xl p-3 ${small ? 'md:hidden' : ''}`}>Emergency: <a className="underline" href="tel:112">call 112</a><br />Karnataka ambulance: <a className="underline" href="tel:108">108</a><p className="mt-2 text-blue-200">Nandana Vihar Layout, Bengaluru (fictional)</p></div>
      <button className="hidden md:flex p-3" onClick={() => setSmall(!small)} aria-label="Collapse or expand sidebar"><PanelLeft size={20} /></button>
    </aside>
    <div className="flex-1 min-w-0">
      <header className="sticky top-0 z-[5] flex items-center gap-3 px-4 h-16 bg-[var(--bg)]/80 backdrop-blur border-b border-[var(--line)]">
        <button className="md:hidden" aria-label="Open menu" onClick={() => setOpen(true)}><Menu /></button>
        <h2 className="truncate flex-1">{title}</h2>
        <a href="tel:112" className="chip flex gap-1 items-center"><Phone size={14} />112</a>
        <button aria-label={dark ? 'Use light mode' : 'Use dark mode'} onClick={() => setDark(!dark)}>{dark ? <Sun /> : <Moon />}</button>
        <CircleUser aria-hidden />
      </header>
      <motion.main key={page} initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="p-4 max-w-6xl mx-auto">
        {page === 'home' && <Dashboard />}
        {page === 'chat' && <Chat {...chat} />}
        {page === 'departments' && <Departments />}
        {page === 'doctors' && <Doctors />}
        {page === 'laboratory' && <Laboratory />}
        {page === 'hospital' && <Info keys={['hospital_information', 'opd_information', 'medical_facilities', 'hospital_faqs']} />}
        {page === 'insurance' && <Info keys={['insurance_information', 'hospital_policies']} />}
        {page === 'about' && <p className="card max-w-2xl">CityCare is a fictional demonstration hospital. This platform shares general information from its dataset. It does not diagnose, prescribe, book appointments or verify insurance cover.</p>}
      </motion.main>
    </div>
  </div>
}
