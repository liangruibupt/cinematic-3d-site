import { useEffect, useState } from 'react'
import { api } from '../api.js'

// 设置: Sketchfab token and the web-search gateway URL (docs/SPLIT_CONTRACT.md §2).
// Backend: server/app/settings/api.py (/api/settings/sketchfab, /api/settings/websearch).

const CSS = `
.set-grid2 { display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap: 16px; }
.set-row { display: flex; align-items: center; gap: 10px; margin: 8px 0; font-size: 13px; }
.set-row input { flex: 1; min-width: 0; }
`

function useLoad(path, deps = []) {
  const [data, setData] = useState(null)
  const [error, setError] = useState(null)
  const [busy, setBusy] = useState(false)
  const load = async (q = '') => {
    setBusy(true)
    try { setData(await api(path + q)); setError(null) } catch (e) { setError(e.message) }
    setBusy(false)
  }
  useEffect(() => { load() }, deps) // eslint-disable-line react-hooks/exhaustive-deps
  return { data, error, busy, load, setData }
}

function Sketchfab() {
  const { data, error, setData } = useLoad('/settings/sketchfab')
  const [tok, setTok] = useState('')
  const [err, setErr] = useState(null)
  const save = async (value) => {
    try {
      setData(await api('/settings/sketchfab', { method: 'PUT', body: JSON.stringify({ token: value }) }))
      setTok(''); setErr(null)
    } catch (e) { setErr(e.message) }
  }
  const SRC = { settings: '设置', env: '环境变量 SKETCHFAB_TOKEN', dotenv: '~/.env' }
  return (
    <div className="panel" id="sketchfab">
      <h3>Sketchfab</h3>
      {(error || err) && <div className="error">{error || err}</div>}
      {data && <>
        <p className="muted">3D 网站导入 Sketchfab 模型用的 API token（sketchfab.com → Settings → Password &amp; API）。
          {data.configured ? `当前：${data.masked}（来自${SRC[data.source] || data.source}）` : '还没有配置。'}</p>
        <div className="set-row">
          <input type="password" autoComplete="off" placeholder="粘贴新的 token" value={tok}
                 onChange={(e) => setTok(e.target.value)} />
          <button className="btn" disabled={!tok.trim()} onClick={() => save(tok)}>保存</button>
          {data.source === 'settings' && <button className="btn" onClick={() => save('')}>清除</button>}
        </div>
      </>}
    </div>
  )
}

function WebSearch() {
  const { data, error, setData } = useLoad('/settings/websearch')
  const [url, setUrl] = useState(null)
  const [err, setErr] = useState(null)
  const [saved, setSaved] = useState(false)
  const val = url ?? data?.websearch_url ?? ''
  const save = async (value) => {
    try {
      setData(await api('/settings/websearch', { method: 'PUT', body: JSON.stringify({ websearch_url: value }) }))
      setUrl(null); setErr(null); setSaved(true)
    } catch (e) { setErr(e.message); setSaved(false) }
  }
  return (
    <div className="panel" id="websearch">
      <h3>联网检索</h3>
      {(error || err) && <div className="error">{error || err}</div>}
      {data && <>
        <p className="muted">研究阶段联网检索用的 AgentCore Gateway 地址。留空时使用
          infra/websearch/setup_gateway.py 写入的 data/websearch.json。</p>
        <div className="set-row">
          <input type="text" autoComplete="off" placeholder="https://…" value={val}
                 onChange={(e) => { setUrl(e.target.value); setSaved(false) }} />
          <button className="btn" disabled={url === null} onClick={() => save(val.trim())}>保存</button>
          {data.websearch_url && <button className="btn" onClick={() => save('')}>清除</button>}
        </div>
        {saved && <p className="muted">已保存。</p>}
      </>}
    </div>
  )
}

export default function SettingsPage() {
  return (
    <div className="page">
      <style>{CSS}</style>
      <h1 className="h1-sm">设置</h1>
      <p className="sub">模型导入和联网检索。AWS 凭证来自这台机器，不在这里配置。</p>
      <div className="set-grid2"><Sketchfab /><WebSearch /></div>
    </div>
  )
}
