import { useState, type ReactNode } from 'react'
import { useData } from './api'

const Load = ({ path, children }: { path: string; children: (d: any) => ReactNode }) => {
  const { data, error } = useData(path)
  if (error) return <p className="card">This information didn’t load. Start the API on port 8001, then reload.</p>
  return data ? <>{children(data)}</> : <p className="muted">Loading…</p>
}
const label = (k: string) => (k[0].toUpperCase() + k.slice(1)).replace(/_/g, ' ')
const money = (p: any) => `₹${p.amount}`
const has = (x: unknown, q: string) => JSON.stringify(x).toLowerCase().includes(q.toLowerCase())
const Search = ({ q, set, what }: { q: string; set: (v: string) => void; what: string }) => <input className="field flex-1" placeholder={`Search ${what}`} aria-label={`Search ${what}`} value={q} onChange={e => set(e.target.value)} />

function Value({ v }: { v: any }): ReactNode {
  if (typeof v === 'boolean') return v ? 'Yes' : 'No'
  if (v === null || typeof v !== 'object') return String(v)
  if (Array.isArray(v)) return <ul className="list-disc pl-5">{v.map((x, i) => <li key={i}><Value v={x} /></li>)}</ul>
  if ('amount' in v) return money(v)
  return <dl className="space-y-1">{Object.entries(v).filter(([k]) => !k.endsWith('_id')).map(([k, x]) => <div key={k}><dt className="inline font-medium">{label(k)}: </dt><dd className={typeof x === 'object' ? 'pl-3' : 'inline'}><Value v={x} /></dd></div>)}</dl>
}

export function Departments() {
  const [q, set] = useState('')
  return <Load path="departments">{list => <Load path="doctors">{docs => <>
    <div className="flex mb-4"><Search q={q} set={set} what="departments or services" /></div>
    <div className="grid-cards">{list.filter((d: any) => has(d, q)).map((d: any) => <article className="card" key={d.name}>
      <h3 className="text-lg">{d.name}</h3><p className="muted my-2">{d.description}</p>
      <details><summary className="cursor-pointer text-[var(--blue)]">View details</summary>
        <Value v={{ services: d.services, available_days: d.available_days.join(', '), doctors: docs.filter((x: any) => x.department_name === d.name).map((x: any) => x.name) }} />
      </details></article>)}</div>
    {!list.some((d: any) => has(d, q)) && <p>No departments match. Try a shorter search.</p>}
  </>}</Load>}</Load>
}

export function Doctors() {
  const [q, set] = useState(''), [dep, setDep] = useState(''), [sort, setSort] = useState('')
  return <Load path="doctors">{docs => {
    const shown = docs.filter((d: any) => has(d.name, q) && (!dep || d.department_name === dep))
    if (sort) shown.sort((a: any, b: any) => (a.consultation_fee.amount - b.consultation_fee.amount) * Number(sort))
    return <>
      <div className="flex flex-wrap gap-2 mb-4"><Search q={q} set={set} what="by doctor name" />
        <select className="field" aria-label="Department" value={dep} onChange={e => setDep(e.target.value)}><option value="">All departments</option>{[...new Set<string>(docs.map((d: any) => d.department_name))].map(n => <option key={n}>{n}</option>)}</select>
        <select className="field" aria-label="Sort by fee" value={sort} onChange={e => setSort(e.target.value)}><option value="">Sort by fee</option><option value="1">Lowest first</option><option value="-1">Highest first</option></select></div>
      <div className="grid-cards">{shown.map((d: any) => <article className="card" key={d.name}>
        <div className="w-12 h-12 rounded-full bg-blue-700 text-white grid place-items-center mb-3" aria-hidden>{d.name.replace('Dr. ', '').split(' ').map((w: string) => w[0]).slice(0, 2)}</div>
        <h3>{d.name}</h3><p className="muted">{d.department_name}</p><p className="my-2">{d.qualification}</p><p>Consultation fee {money(d.consultation_fee)}</p>
        <details className="mt-2"><summary className="cursor-pointer text-[var(--blue)]">View profile</summary>
          <Value v={{ specialization: d.specialization, days: d.available_days.join(', '), hours: `${d.consultation_timings.start}–${d.consultation_timings.end}` }} />
          <p className="muted text-sm">Weekly schedule, not live appointment availability.</p></details></article>)}</div>
      {!shown.length && <p>No doctors match. Clear the search or choose another department.</p>}
    </>
  }}</Load>
}

export function Laboratory() {
  const [q, set] = useState('')
  return <Load path="laboratory">{lab => <>
    <p className="card mb-4">Preparation notes are general sample information. Confirm them with your treating doctor or the laboratory.</p>
    <div className="flex mb-4"><Search q={q} set={set} what="tests" /></div>
    <div className="grid-cards">{lab.available_tests.filter((t: any) => has([t.name, t.category], q)).map((t: any) => <article className="card" key={t.name}>
      <h3>{t.name}</h3><p className="muted">{t.category}</p><p className="my-2">{money(t.price)}. Report: {t.report_availability}</p>
      {t.preparation && <details><summary className="cursor-pointer text-[var(--blue)]">Preparation</summary><Value v={[...t.preparation.preparation_instructions, ...t.preparation.important_precautions]} /></details>}
    </article>)}</div>
    <div className="card mt-4"><h2 className="mb-2">Laboratory location and timings</h2><Value v={{ location: lab.location, timings: lab.timings }} /></div>
  </>}</Load>
}

export function Info({ keys }: { keys: string[] }) {
  return <Load path="hospital-info">{d => <div className="space-y-4">{keys.map(k => <section className="card break-words" key={k}>
    <h2 className="text-xl mb-3">{k === 'hospital_faqs' ? 'Frequently asked questions' : label(k)}</h2>
    {k === 'hospital_faqs' ? d[k].map((f: any) => <details key={f.faq_id} className="py-2 border-t border-[var(--line)]"><summary className="cursor-pointer">{f.question}</summary><p className="muted">{f.answer}</p></details>) : <Value v={d[k]} />}
  </section>)}</div>}</Load>
}
