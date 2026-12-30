import { useEffect, useState } from 'react'
export async function request<T = any>(path: string, body?: unknown): Promise<T> {
  const res = await fetch('/api/' + path, body ? { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) } : undefined)
  if (!res.ok) throw new Error(String(res.status))
  return res.json()
}
export function useData(path: string) {
  const [state, set] = useState<{ data?: any; error?: boolean }>({})
  useEffect(() => {
    let live = true
    set({})
    request(path).then(data => live && set({ data }), () => live && set({ error: true }))
    return () => { live = false }
  }, [path])
  return state
}
