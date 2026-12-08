import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { api, ago, STATUS } from '../api.js'

// Cinematic 3D website generator: new-site form + recent sites (docs/SITE_CONTRACT.md §9).
// Routes (added at integration in main.jsx): /site (this page), /site/:id (SitePage).

export const SITE_TYPES = [
  { id: 'auto', label: '自动', hint: '按主题选网站类型' },
  { id: 'showcase', label: '展示', hint: '产品 / 设备 / 车辆展示：主角模型、部件标注、参数、对比' },
  { id: 'story', label: '叙事', hint: '科普 / 历史 / 原理：场景随章节变化，文字为主线' },
  { id: 'place', label: '漫游', hint: '建筑 / 空间 / 地点：相机穿行一个大场景' },
  { id: 'brand', label: '品牌', hint: '品牌 / 作品集首页：抽象几何、粒子，可以没有模型' },
]
const RECENT = 8 // 「最近的网站」 shows this many; the rest are in 作品集 (/works)
export const siteTypeLabel = (id) => SITE_TYPES.find((t) => t.id === id)?.label || id || '—'

export const SITE_CSS = `
.st-block{margin:18px 0}
.st-block h3{font:600 15px var(--serif);margin:0 0 8px}
.st-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:10px}
.st-preset{border:1px solid var(--line2);background:var(--card);border-radius:12px;padding:10px;cursor:pointer;text-align:left;display:flex;flex-direction:column;gap:6px}
.st-preset.on{border-color:var(--accent);box-shadow:0 0 0 2px var(--accent-soft)}
.st-preset b{font-size:13px}
.st-preset small{color:var(--ink3);font-size:11px;line-height:1.4}
.st-sw{display:flex;height:26px;border-radius:7px;overflow:hidden;border:1px solid var(--line)}
.st-sw i{flex:1}
.st-sw.auto{align-items:center;justify-content:center;background:repeating-linear-gradient(135deg,#e9e0d4 0 8px,#f3ece2 8px 16px);font-style:normal;font-size:12px;color:var(--ink2)}
.st-models{display:flex;flex-direction:column;gap:6px}
.st-model{display:grid;grid-template-columns:22px 56px 1fr auto auto;gap:10px;align-items:center;border:1px solid var(--line);background:var(--card);border-radius:10px;padding:6px 10px}
.st-model.on{border-color:var(--accent)}
.st-model img,.st-model .st-noimg{width:56px;height:40px;object-fit:cover;border-radius:6px;background:#e9e0d4}
.st-model .st-meta{font-size:12px;color:var(--ink2)}
.st-lic{font-size:11px;padding:1px 7px;border-radius:99px;border:1px solid var(--line2);white-space:nowrap}
.st-lic.ok{color:var(--ok);border-color:var(--ok)}
.st-lic.local{color:var(--warn);border-color:var(--warn)}
.st-lic.no{color:var(--bad);border-color:var(--bad)}
.st-tabs{display:flex;gap:6px;margin:0 0 10px}
.st-tabs button{border:1px solid var(--line2);background:var(--card);border-radius:99px;padding:3px 13px;cursor:pointer;font-size:13px;color:var(--ink2)}
.st-tabs button.on{background:var(--accent);border-color:var(--accent);color:#fff}
.st-form{display:flex;flex-wrap:wrap;gap:8px;align-items:center}
.st-form input[type=text],.st-form input[type=number],.st-form input:not([type]),.st-form select{border:1px solid var(--line2);background:#fff;border-radius:8px;padding:5px 9px}
.st-form input.wide{flex:1;min-width:280px}
.st-card{border:1px solid var(--line);background:var(--card);border-radius:12px;padding:12px;margin-top:10px;display:grid;grid-template-columns:160px 1fr;gap:14px}
.st-card img{width:160px;border-radius:8px}
.st-brief{width:100%;min-height:64px;border:1px solid var(--line2);border-radius:10px;padding:8px 10px;background:#fff;margin-top:8px}
.btn.st-go{background:var(--accent);border-color:var(--accent);color:#fff}
.btn.st-go:disabled{opacity:.5;cursor:default}
.st-list{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:12px}
.st-item{border:1px solid var(--line);background:var(--card);border-radius:12px;padding:12px;text-decoration:none;display:flex;flex-direction:column;gap:4px}
.st-item b{font:600 15px var(--serif)}
`

const SIZE_AXES = [['', '不缩放'], ['length', '长'], ['height', '高'], ['width', '宽'], ['diameter', '直径']]

export function LicensePill({ m }) {
  if (!m) return null
  const cls = m.allowed === false ? 'no' : m.deploy_ok ? 'ok' : 'local'
  const tip = m.allowed === false ? '不允许导入' : m.deploy_ok ? '可以公开部署' : '只能本地预览，部署时会被拦下'
  return <span className={`st-lic ${cls}`} title={m.reason || tip}>{m.license || '许可证未知'}{m.deploy_ok ? '' : m.allowed === false ? ' · 不可导入' : ' · 仅本地'}</span>
}

function SizeFields({ size, setSize }) {
  return (
    <>
      <label className="opt">真实尺寸
        <select value={size.axis} onChange={(e) => setSize({ ...size, axis: e.target.value })}>
          {SIZE_AXES.map(([k, l]) => <option key={k} value={k}>{l}</option>)}
        </select>
      </label>
      {size.axis && <label className="opt"><input type="number" min="0.01" step="0.01" style={{ width: 90 }}
                                                 value={size.value} onChange={(e) => setSize({ ...size, value: e.target.value })} /> 米</label>}
    </>
  )
}
const sizeBody = (s) => (s.axis && +s.value > 0 ? { axis: s.axis, value: +s.value } : null)

function SketchfabImport({ onDone }) {
  const [url, setUrl] = useState('')
  const [info, setInfo] = useState(null)
  const [size, setSize] = useState({ axis: '', value: '' })
  const [busy, setBusy] = useState(false)
  const [err, setErr] = useState(null)
  const look = async () => {
    setBusy(true); setErr(null); setInfo(null)
    try { setInfo(await api(`/sites/assets/sketchfab/info?url=${encodeURIComponent(url.trim())}`)) } catch (e) { setErr(e.message) }
    setBusy(false)
  }
  const go = async () => {
    setBusy(true); setErr(null)
    try {
      const m = await api('/sites/assets/sketchfab', { method: 'POST', body: JSON.stringify({ url: url.trim(), real_size_m: sizeBody(size) }) })
      setInfo(null); setUrl(''); onDone(m)
    } catch (e) { setErr(e.message) }
    setBusy(false)
  }
  return (
    <div>
      <div className="st-form">
        <input className="wide" value={url} onChange={(e) => setUrl(e.target.value)}
               placeholder="Sketchfab 模型链接，例如 https://sketchfab.com/3d-models/...-<uid>" />
        <button className="btn" disabled={busy || url.trim().length < 10} onClick={look}>查看许可证</button>
      </div>
      {info && (
        <div className="st-card">
          {info.thumbnail ? <img src={info.thumbnail} alt="" /> : <div />}
          <div>
            <b>{info.name}</b> <span className="muted">by {info.author}</span>
            <p style={{ margin: '6px 0' }}><LicensePill m={info} />
              {info.faces ? <span className="muted"> · {info.faces.toLocaleString()} 面</span> : null}
              {info.url && <> · <a href={info.url} target="_blank" rel="noreferrer">在 Sketchfab 查看</a></>}</p>
            {info.reason && <p className="muted">{info.reason}</p>}
            {!info.token && <p className="error">还没有配置 Sketchfab API token（设置或环境变量 SKETCHFAB_TOKEN），不能下载。</p>}
            {info.allowed && info.token && (
              <div className="st-form">
                <SizeFields size={size} setSize={setSize} />
                <button className="btn st-go" disabled={busy} onClick={go}>{busy ? '导入中…' : '下载并导入'}</button>
              </div>
            )}
            <p className="muted" style={{ fontSize: 12 }}>导入后会减面压缩（等于改作），署名里会写明「已修改」。</p>
          </div>
        </div>
      )}
      {err && <div className="error">{err}</div>}
    </div>
  )
}

function LibraryImport({ onDone }) {
  const [rows, setRows] = useState(null)
  const [size, setSize] = useState({ axis: '', value: '' })
  const [license, setLicense] = useState('')
  const [busy, setBusy] = useState(null)
  const [err, setErr] = useState(null)
  useEffect(() => { api('/sites/assets/library').then(setRows).catch((e) => setErr(e.message)) }, [])
  const go = async (id) => {
    setBusy(id); setErr(null)
    try { onDone(await api('/sites/assets/library', { method: 'POST', body: JSON.stringify({ asset_id: id, license, real_size_m: sizeBody(size) }) })) } catch (e) { setErr(e.message) }
    setBusy(null)
  }
  return (
    <div>
      <div className="st-form" style={{ marginBottom: 8 }}>
        <SizeFields size={size} setSize={setSize} />
        <label className="opt">许可证 <input value={license} onChange={(e) => setLicense(e.target.value)} placeholder="例如 CC0" /></label>
      </div>
      {rows && rows.length === 0 && <p className="muted">素材库里还没有 3D 模型。</p>}
      <div className="st-models">
        {(rows || []).map((m) => (
          <div key={m.id} className="st-model">
            <span />
            {m.thumb_url ? <img src={m.thumb_url} alt="" /> : <span className="st-noimg" />}
            <span>{m.name}</span><span />
            <button className="btn" disabled={!!busy} onClick={() => go(m.id)}>{busy === m.id ? '导入中…' : '导入'}</button>
          </div>
        ))}
      </div>
      {err && <div className="error">{err}</div>}
    </div>
  )
}

function UploadImport({ onDone }) {
  const [file, setFile] = useState(null)
  const [license, setLicense] = useState('')
  const [author, setAuthor] = useState('')
  const [size, setSize] = useState({ axis: '', value: '' })
  const [busy, setBusy] = useState(false)
  const [err, setErr] = useState(null)
  const go = async () => {
    setBusy(true); setErr(null)
    const fd = new FormData()
    fd.append('file', file); fd.append('license', license); fd.append('author', author)
    if (size.axis && +size.value > 0) { fd.append('axis', size.axis); fd.append('value', size.value) }
    try {
      const r = await fetch('/api/sites/assets/upload', { method: 'POST', body: fd })
      const j = await r.json()
      if (!r.ok) throw new Error(typeof j.detail === 'string' ? j.detail : `${r.status}`)
      setFile(null); onDone(j)
    } catch (e) { setErr(e.message) }
    setBusy(false)
  }
  return (
    <div className="st-form">
      <input type="file" accept=".glb,model/gltf-binary" onChange={(e) => setFile(e.target.files[0] || null)} />
      <label className="opt">许可证 <input value={license} onChange={(e) => setLicense(e.target.value)} placeholder="例如 CC Attribution" /></label>
      <label className="opt">作者 <input value={author} onChange={(e) => setAuthor(e.target.value)} /></label>
      <SizeFields size={size} setSize={setSize} />
      <button className="btn" disabled={!file || busy} onClick={go}>{busy ? '上传中…' : '上传 GLB'}</button>
      {err && <div className="error">{err}</div>}
    </div>
  )
}

function ModelPicker({ picked, setPicked }) {
  const [assets, setAssets] = useState(null)
  const [tab, setTab] = useState('sketchfab')
  const [err, setErr] = useState(null)
  const load = () => api('/sites/assets').then(setAssets).catch((e) => setErr(e.message))
  useEffect(() => { load() }, [])
  const toggle = (id) => setPicked((p) => (p.some((x) => x.id === id) ? p.filter((x) => x.id !== id)
    : [...p, { id, role: p.some((x) => x.role === 'hero') ? 'support' : 'hero' }]))
  const setRole = (id, role) => setPicked((p) => p.map((x) => (x.id === id ? { ...x, role } : role === 'hero' && x.role === 'hero' ? { ...x, role: 'support' } : x)))
  const confirmOwner = async (id, confirmed) => {
    try { await api(`/sites/assets/${id}/owner`, { method: 'POST', body: JSON.stringify({ confirmed }) }); load() } catch (e) { setErr(e.message) }
  }
  const added = (m) => { load(); if (m?.id) setPicked((p) => (p.some((x) => x.id === m.id) ? p : [...p, { id: m.id, role: p.some((x) => x.role === 'hero') ? 'support' : 'hero' }])) }
  return (
    <div className="st-block">
      <h3>模型 <span className="muted" style={{ font: '13px var(--sans)' }}>可以不选：只用程序生成的场景</span></h3>
      {assets && assets.length > 0 && (
        <div className="st-models" style={{ marginBottom: 12 }}>
          {assets.map((m) => {
            const sel = picked.find((x) => x.id === m.id)
            return (
              <div key={m.id} className={`st-model ${sel ? 'on' : ''}`}>
                <input type="checkbox" checked={!!sel} onChange={() => toggle(m.id)} aria-label={`选择 ${m.name}`} />
                {m.thumb_url ? <img src={m.thumb_url} alt="" /> : <span className="st-noimg" />}
                <span>
                  <b>{m.name}</b>{m.author && <span className="muted"> · {m.author}</span>}
                  <div className="st-meta">
                    {m.raw?.triangles ? `${m.raw.triangles.toLocaleString()} 三角形` : ''}
                    {m.web?.triangles ? ` → ${m.web.triangles.toLocaleString()}` : ''}
                    {m.real_size_m?.value ? ` · ${m.real_size_m.value} 米` : ''}
                    {m.parts ? ` · ${m.parts} 个部件` : ''}
                  </div>
                  {m.named_parts?.length > 0 && <div className="st-meta" title="视觉标注的部件">{m.named_parts.slice(0, 8).join('、')}</div>}
                  {m.needs_owner && (
                    <label className="st-meta" style={{ display: 'flex', gap: 6, alignItems: 'center' }}>
                      <input type="checkbox" checked={!!m.owner_confirmed} onChange={(e) => confirmOwner(m.id, e.target.checked)} />
                      我拥有这个模型的版权（勾选后才能部署）
                    </label>
                  )}
                </span>
                <LicensePill m={m} />
                <select disabled={!sel} value={sel?.role || 'support'} onChange={(e) => setRole(m.id, e.target.value)}>
                  <option value="hero">主角</option><option value="support">配角</option>
                </select>
              </div>
            )
          })}
        </div>
      )}
      {picked.some((x) => assets?.find((m) => m.id === x.id)?.deploy_ok === false) && (
        <p className="muted">选中的模型里有只能本地预览的许可证：网站可以做和预览，但不能部署。</p>
      )}
      <div className="st-tabs" role="tablist">
        {[['sketchfab', 'Sketchfab 链接'], ['library', '素材库'], ['upload', '上传 GLB']].map(([k, l]) => (
          <button key={k} role="tab" className={tab === k ? 'on' : ''} onClick={() => setTab(k)}>{l}</button>
        ))}
      </div>
      {tab === 'sketchfab' && <SketchfabImport onDone={added} />}
      {tab === 'library' && <LibraryImport onDone={added} />}
      {tab === 'upload' && <UploadImport onDone={added} />}
      {err && <div className="error">{err}</div>}
    </div>
  )
}

// DESIGN.md as a style source (docs/DESIGN_MD_CONTRACT.md §2.2, §2.4).
export const DMD_LICENSE = {
  awesome: 'MIT 仓库，只借鉴写法，不复制品牌标识',
  vibefather: 'CC BY-NC 4.0，个人非商用免费',
  paste: '用户提供',
}
// Where to browse each source in a new window; the filter box below accepts a copied name or link.
const DMD_SITES = {
  awesome: [
    { url: 'https://getdesign.md', label: 'getdesign.md（每个品牌的预览）' },
    { url: 'https://github.com/VoltAgent/awesome-design-md', label: 'GitHub 仓库（按分类的完整列表）' },
  ],
  vibefather: [{ url: 'https://vibefather.ai/templates', label: 'vibefather.ai/templates（在线演示和提示词）' }],
}
const DMD_HINT = {
  awesome: '在新窗口里挑好后，把品牌名（如 claude）或它的 getdesign.md / GitHub 链接粘贴到下面的筛选框。',
  vibefather: '在新窗口里挑好后，把模板标题，或模板页链接（vibefather.ai/templates/…）粘贴到下面的关键词框。',
}
// the page to open for one picked item
const dmdItemUrl = (src, ref, item) => (src === 'awesome' ? `https://getdesign.md/${ref}/design-md`
  : item?.url || `https://vibefather.ai/templates/${ref}`)
// a pasted link -> its brand / slug (the server does the same: design_md.ref_from_text)
export const dmdRefFromText = (src, q) => {
  const re = src === 'awesome'
    ? /(?:getdesign\.md\/|awesome-design-md\/(?:tree|blob)\/[^/]+\/design-md\/)([a-z0-9][a-z0-9._-]{0,63})/
    : /vibefather\.ai\/(?:api\/v1\/)?templates\/([a-z0-9][a-z0-9._-]{0,63})/
  const m = (q || '').trim().match(re)
  return m ? m[1] : (q || '').trim()
}
const DMD_MAX = 80000
const DMD_CSS = `
.dm-list{display:flex;flex-wrap:wrap;gap:6px;max-height:180px;overflow:auto;margin-top:8px}
.dm-list button{border:1px solid var(--line2);background:var(--card);border-radius:99px;padding:3px 11px;cursor:pointer;font-size:12px;color:var(--ink2)}
.dm-list button.on{border-color:var(--accent);color:var(--accent);box-shadow:0 0 0 2px var(--accent-soft)}
.dm-sites{display:flex;flex-wrap:wrap;gap:4px 14px;align-items:baseline;font-size:13px;margin:0 0 10px}
.dm-sites a{color:var(--accent)}
.dm-sites small{flex-basis:100%;font-size:12px}
.dm-copy{border:1px solid var(--line2);background:var(--card);border-radius:6px;padding:0 6px;margin-left:4px;font-size:11px;cursor:pointer}
.dm-filters{display:flex;flex-wrap:wrap;gap:8px 14px;align-items:center}
.dm-filters label{display:flex;gap:6px;align-items:center;font-size:13px;color:var(--ink2)}
.dm-filters select{border:1px solid var(--line2);border-radius:8px;padding:4px 8px;background:#fff;max-width:280px}
.dm-filters input{flex:1;min-width:220px}
.dm-rows{max-height:320px;overflow:auto;margin-top:8px;border:1px solid var(--line);border-radius:10px;padding:4px 8px;background:var(--card)}
.dm-cat{font-size:12px;color:var(--ink3);margin:8px 0 2px;font-weight:600}
.dm-rows button{display:flex;gap:10px;align-items:baseline;width:100%;text-align:left;border:0;border-radius:8px;background:none;padding:5px 8px;cursor:pointer}
.dm-rows button:hover{background:var(--accent-soft)}
.dm-rows button.on{background:var(--accent-soft);box-shadow:inset 0 0 0 1px var(--accent)}
.dm-rows b{font-size:13px;min-width:120px}
.dm-rows small{color:var(--ink3);font-size:12px}
.dm-cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));gap:10px;margin-top:8px;max-height:560px;overflow:auto}
.dm-card{border:1px solid var(--line2);background:var(--card);border-radius:12px;padding:0;cursor:pointer;text-align:left;overflow:hidden;display:flex;flex-direction:column}
.dm-card.on{border-color:var(--accent);box-shadow:0 0 0 2px var(--accent-soft)}
.dm-card img,.dm-card .st-noimg{width:100%;aspect-ratio:16/10;object-fit:cover;background:#e9e0d4;display:block}
.dm-card span{padding:8px 10px;display:flex;flex-direction:column;gap:4px}
.dm-card b{font-size:13px}
.dm-card small{color:var(--ink3);font-size:11px;line-height:1.4}
.dm-model{font-family:var(--mono);font-size:11px;color:var(--ink2)}
.dm-text{width:100%;min-height:140px;border:1px solid var(--line2);border-radius:10px;padding:8px 10px;background:#fff;font-family:var(--mono);font-size:12px;margin-top:8px}
.dm-pre{max-height:360px;overflow:auto;white-space:pre-wrap;font-size:12px;background:#fff;border:1px solid var(--line);border-radius:10px;padding:10px}
`

function useDebounced(value, ms) {
  const [v, setV] = useState(value)
  useEffect(() => { const t = setTimeout(() => setV(value), ms); return () => clearTimeout(t) }, [value, ms])
  return v
}

function useRows(path) {
  const [rows, setRows] = useState(null)
  const [err, setErr] = useState(null)
  useEffect(() => {
    let alive = true
    setErr(null); setRows(null)
    api(path).then((r) => { if (alive) setRows(r) }).catch((e) => { if (alive) { setErr(e.message); setRows([]) } })
    return () => { alive = false }
  }, [path])
  return [rows, err]
}

// Browse first, search optional: you do not need to remember a brand or template name.
function DmdSearch({ source, design, setDesign }) {
  return source === 'awesome'
    ? <AwesomeBrowse design={design} setDesign={setDesign} />
    : <VibeBrowse design={design} setDesign={setDesign} />
}

function AwesomeBrowse({ design, setDesign }) {
  const [cat, setCat] = useState('')
  const [q, setQ] = useState('')
  const dq = useDebounced(dmdRefFromText('awesome', q), 300)
  const [cats] = useRows('/sites/design-md/awesome/categories')
  const [all, err] = useRows('/sites/design-md/awesome')
  const rows = (all || []).filter((r) => (!cat || r.category === cat) && (!dq
    || [r.ref, r.title, r.desc].some((s) => (s || '').toLowerCase().includes(dq.toLowerCase()))))
  const pick = (r) => r && setDesign({ source: 'awesome', ref: r.ref, item: r })
  // a pasted name or link that names exactly one brand selects it
  const exact = dq && (all || []).find((r) => r.ref === dq.toLowerCase())
  useEffect(() => { if (exact && design.ref !== exact.ref) pick(exact) }, [exact?.ref]) // eslint-disable-line react-hooks/exhaustive-deps
  const groups = (cats || []).filter((c) => !cat || c.name === cat)
  return (
    <div>
      <div className="st-form dm-filters">
        <label>分类
          <select value={cat} onChange={(e) => setCat(e.target.value)}>
            <option value="">全部（{(all || []).length}）</option>
            {(cats || []).map((c) => <option key={c.name} value={c.name}>{c.name}（{c.count}）</option>)}
          </select>
        </label>
        <label>品牌
          <select value={rows.some((r) => r.ref === design.ref) ? design.ref : ''}
                  onChange={(e) => pick(rows.find((r) => r.ref === e.target.value))}>
            <option value="">选择一个品牌…</option>
            {groups.map((g) => (
              <optgroup key={g.name} label={g.name}>
                {rows.filter((r) => r.category === g.name).map((r) => <option key={r.ref} value={r.ref}>{r.title}</option>)}
              </optgroup>
            ))}
          </select>
        </label>
        <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="按名称或描述筛选（可选），例如 dark、serif、editorial" />
        {all === null && <span className="muted">加载中…</span>}
      </div>
      {all && rows.length === 0 && !err && <p className="muted">没有匹配的品牌。</p>}
      <div className="dm-rows">
        {groups.map((g) => {
          const items = rows.filter((r) => r.category === g.name)
          return items.length > 0 && <div key={g.name}>
            <div className="dm-cat">{g.name}</div>
            {items.map((r) => (
              <button key={r.ref} className={design.ref === r.ref ? 'on' : ''} onClick={() => pick(r)}>
                <b>{r.title}</b>{r.desc && <small>{r.desc}</small>}
              </button>
            ))}
          </div>
        })}
      </div>
      {err && <div className="error">{err}</div>}
    </div>
  )
}

function VibeBrowse({ design, setDesign }) {
  const [type, setType] = useState('')
  const [style, setStyle] = useState('')
  const [model, setModel] = useState('')
  const [q, setQ] = useState('')
  const dq = useDebounced(dmdRefFromText('vibefather', q), 300)
  const [facets] = useRows('/sites/design-md/vibefather/facets')
  const p = new URLSearchParams({ q: dq, limit: '50', type, style })
  const [rows, err] = useRows(`/sites/design-md/vibefather?${p}`)
  const models = [...new Set((rows || []).map((r) => r.model).filter(Boolean))].sort()
  const shown = (rows || []).filter((r) => !model || r.model === model)
  const pick = (r) => setDesign({ source: 'vibefather', ref: r.ref, item: r })
  // a pasted template link or slug that matches a result selects it
  const exact = dq && (rows || []).find((r) => r.ref === dq)
  useEffect(() => { if (exact && design.ref !== exact.ref) pick(exact) }, [exact?.ref]) // eslint-disable-line react-hooks/exhaustive-deps
  return (
    <div>
      <div className="st-form dm-filters">
        <label>类型
          <select value={type} onChange={(e) => setType(e.target.value)}>
            <option value="">全部</option>
            {(facets?.types || []).map((f) => <option key={f.slug} value={f.slug}>{f.label}</option>)}
          </select>
        </label>
        <label>风格
          <select value={style} onChange={(e) => setStyle(e.target.value)}>
            <option value="">全部</option>
            {(facets?.styles || []).map((f) => <option key={f.slug} value={f.slug}>{f.label}</option>)}
          </select>
        </label>
        <label>生成模型
          <select value={models.includes(model) ? model : ''} onChange={(e) => setModel(e.target.value)}>
            <option value="">全部</option>
            {models.map((m) => <option key={m} value={m}>{m}</option>)}
          </select>
        </label>
        <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="关键词（可选），例如 3d、garden" />
        {rows === null && <span className="muted">加载中…</span>}
      </div>
      {rows && <p className="muted" style={{ fontSize: 12, margin: '6px 0 0' }}>
        显示 {shown.length} 个模板{rows.length >= 50 ? '（每次最多 50 个，用类型、风格或关键词缩小范围）' : ''}</p>}
      {rows && shown.length === 0 && !err && <p className="muted">没有匹配的模板。</p>}
      <div className="dm-cards">
        {shown.map((r) => (
          <button key={r.ref} className={`dm-card ${design.ref === r.ref ? 'on' : ''}`} onClick={() => pick(r)}>
            {r.preview ? <img src={r.preview} alt="" loading="lazy" /> : <i className="st-noimg" />}
            <span><b>{r.title || r.ref}</b>{r.tagline && <small>{r.tagline}</small>}
              {r.model && <em className="dm-model">{r.model}</em>}</span>
          </button>
        ))}
      </div>
      {err && <div className="error">{err}</div>}
    </div>
  )
}

function DmdPreview({ source, ref_ }) {
  const [open, setOpen] = useState(false)
  const [data, setData] = useState(null)
  const [err, setErr] = useState(null)
  useEffect(() => { setData(null); setErr(null) }, [source, ref_])
  useEffect(() => {
    if (!open || data) return
    let alive = true
    api(`/sites/design-md/preview?source=${encodeURIComponent(source)}&ref=${encodeURIComponent(ref_)}`)
      .then((d) => { if (alive) setData(d) }).catch((e) => { if (alive) setErr(e.message) })
    return () => { alive = false }
  }, [open, data, source, ref_])
  return (
    <details open={open} onToggle={(e) => setOpen(e.currentTarget.open)} style={{ marginTop: 8 }}>
      <summary>预览{data?.meta?.chars ? ` · ${data.meta.chars.toLocaleString()} 字符` : ''}</summary>
      {err && <div className="error">{err}</div>}
      {open && !data && !err && <p className="muted">加载中…</p>}
      {data && <>
        {data.meta?.url && <p className="muted" style={{ fontSize: 12 }}><a href={data.meta.url} target="_blank" rel="noreferrer">{data.meta.title || ref_}</a>{data.meta.note ? ` · ${data.meta.note}` : ''}</p>}
        <pre className="dm-pre">{(data.text || '').slice(0, 4000)}{(data.text || '').length > 4000 ? '\n…' : ''}</pre>
      </>}
    </details>
  )
}

function DesignMdPicker({ design, setDesign }) {
  const src = design.source
  const choose = (s) => setDesign({ source: s, ref: '', text: s === 'paste' ? (design.text || '') : '' })
  const picked = src === 'paste' ? (design.text || '').trim().length > 0 : src !== 'none' && !!design.ref
  return (
    <div className="st-block">
      <style>{DMD_CSS}</style>
      <h3>设计规范（DESIGN.md，可选）</h3>
      <p className="muted" style={{ margin: '0 0 8px' }}>DESIGN.md 决定页面长什么样（配色、字体、间距、组件），风格预置仍决定 3D 场景的光线和氛围。</p>
      <div className="st-tabs" role="tablist" aria-label="DESIGN.md 来源">
        {[['none', '不用'], ['awesome', 'awesome-design-md'], ['vibefather', 'VibeFather'], ['paste', '粘贴']].map(([k, l]) => (
          <button key={k} role="tab" aria-selected={src === k} className={src === k ? 'on' : ''} onClick={() => choose(k)}>{l}</button>
        ))}
      </div>
      {DMD_SITES[src] && <div className="dm-sites">
        <span>到网站上挑：</span>
        {DMD_SITES[src].map((s) => (
          <a key={s.url} href={s.url} target="_blank" rel="noopener noreferrer">{s.label} ↗</a>
        ))}
        <small className="muted">{DMD_HINT[src]}</small>
      </div>}
      {(src === 'awesome' || src === 'vibefather') && <DmdSearch key={src} source={src} design={design} setDesign={setDesign} />}
      {src === 'paste' && <>
        <textarea className="dm-text" value={design.text || ''} maxLength={DMD_MAX}
                  onChange={(e) => setDesign({ source: 'paste', ref: '', text: e.target.value })}
                  placeholder="把 DESIGN.md 的 Markdown 全文粘贴到这里" />
        <div className="muted" style={{ fontSize: 12 }}>{(design.text || '').length.toLocaleString()} / {DMD_MAX.toLocaleString()} 字符</div>
      </>}
      {picked && <p className="muted" style={{ fontSize: 12, margin: '8px 0 0' }}>
        已选：<b>{src === 'paste' ? '粘贴的 DESIGN.md' : design.item?.title || design.ref}</b>
        {src !== 'paste' && <> （<code>{design.ref}</code>
          <button type="button" className="dm-copy" onClick={() => navigator.clipboard?.writeText(design.ref)}
                  title="复制名称">复制</button>
          · <a href={dmdItemUrl(src, design.ref, design.item)} target="_blank" rel="noopener noreferrer">在新窗口查看 ↗</a>）</>}
        {design.item?.model ? ` · 模板由 ${design.item.model} 生成` : ''} · 许可：{DMD_LICENSE[src]}
      </p>}
      {picked && src !== 'paste' && <DmdPreview source={src} ref_={design.ref} />}
    </div>
  )
}

const designMdBody = (d) => (d.source === 'paste' ? ((d.text || '').trim() ? { source: 'paste', text: d.text } : null)
  : d.source !== 'none' && d.ref ? { source: d.source, ref: d.ref } : null)

export function PresetSwatch({ palette }) {
  const keys = ['bg', 'ink', 'accent', 'accent2', 'dim']
  return <span className="st-sw">{keys.filter((k) => palette?.[k]).map((k) => <i key={k} style={{ background: palette[k] }} />)}</span>
}

export default function SitesPage() {
  const nav = useNavigate()
  const [topic, setTopic] = useState('')
  const [brief, setBrief] = useState('')
  const [siteType, setSiteType] = useState('auto')
  const [preset, setPreset] = useState('auto')
  const [presets, setPresets] = useState([])
  const [sections, setSections] = useState(6)
  const [sampleReview, setSampleReview] = useState(false)
  const [record, setRecord] = useState(false)
  const [picked, setPicked] = useState([])
  const [design, setDesign] = useState({ source: 'none', ref: '', text: '' })
  const [sites, setSites] = useState(null)
  const [busy, setBusy] = useState(false)
  const [err, setErr] = useState(null)
  useEffect(() => {
    api('/sites/presets').then(setPresets).catch(() => {})
    api('/sites').then(setSites).catch(() => setSites([]))
  }, [])
  const start = async () => {
    if (topic.trim().length < 2) { setErr('先写一个主题'); return }
    if (design.source !== 'none' && !designMdBody(design)) { setErr(design.source === 'paste' ? '粘贴的 DESIGN.md 是空的' : '先选一个 DESIGN.md，或选「不用」'); return }
    setBusy(true); setErr(null)
    try {
      const body = { topic: topic.trim(), brief: brief.trim(), site_type: siteType, style_preset: preset,
        sections, sample_review: sampleReview, record, assets: picked }
      const dm = designMdBody(design)
      if (dm) body.design_md = dm
      const j = await api('/sites', { method: 'POST', body: JSON.stringify(body) })
      nav(`/site/${j.id}`)
    } catch (e) { setErr(e.message); setBusy(false) }
  }
  const cur = presets.find((p) => p.id === preset)
  return (
    <div className="page">
      <style>{SITE_CSS}</style>
      <div className="kicker">CINEMATIC 3D WEBSITE</div>
      <h1>把主题，做成一个<span className="accent">滚动的 3D 网站</span>。</h1>
      <p className="sub">写主题和要求，选模型（可以不选）。Opus 5.5 检索事实、规划每一节的镜头和文案，sub-agent 并行写各节，滚动时相机在场景和模型之间运动。产出是纯静态网站，可以预览、录屏，确认后一键部署。</p>

      <div className="composer">
        <textarea value={topic} onChange={(e) => setTopic(e.target.value)} placeholder="网站讲什么？写一个主题" />
        <textarea className="st-brief" value={brief} onChange={(e) => setBrief(e.target.value)}
                  placeholder="补充要求（可选）：受众、重点、必须出现的内容、语气" />
        <div className="row">
          <label className="opt" title={SITE_TYPES.find((t) => t.id === siteType)?.hint}>网站类型
            <select value={siteType} onChange={(e) => setSiteType(e.target.value)}>
              {SITE_TYPES.map((t) => <option key={t.id} value={t.id}>{t.label}{t.id === 'auto' ? '（按主题选）' : ''}</option>)}
            </select>
          </label>
          <label className="opt">节数
            <select value={sections} onChange={(e) => setSections(+e.target.value)}>
              {[4, 5, 6, 7, 8, 9, 10].map((n) => <option key={n} value={n}>{n} 节</option>)}
            </select>
          </label>
          <label className="toggle" title="样板节做好后先停下，你看过样张，点「通过」或写意见重做，再并行写其余各节">
            <input type="checkbox" checked={sampleReview} onChange={(e) => setSampleReview(e.target.checked)} /><span />样张需人工确认
          </label>
          <label className="toggle" title="完成后按滚动顺序录一段 1920×1080 MP4，可以导入素材库给讲解视频用">
            <input type="checkbox" checked={record} onChange={(e) => setRecord(e.target.checked)} /><span />完成后录屏
          </label>
          <button className="primary" disabled={busy} onClick={start}>{busy ? '提交中…' : '开始制作'} <span aria-hidden>→</span></button>
        </div>
      </div>
      {err && <div className="error">{err}</div>}

      <div className="st-block">
        <h3>风格 <span className="muted" style={{ font: '13px var(--sans)' }}>{preset === 'auto' ? '自动：按主题和网站类型定' : cur?.name}</span></h3>
        <div className="st-grid" role="radiogroup" aria-label="风格预置">
          <button role="radio" aria-checked={preset === 'auto'} className={`st-preset ${preset === 'auto' ? 'on' : ''}`} onClick={() => setPreset('auto')}>
            <span className="st-sw auto"><em>自动</em></span><b>自动</b><small>按主题挑配色、光线和版式</small>
          </button>
          {presets.map((p) => (
            <button key={p.id} role="radio" aria-checked={preset === p.id} className={`st-preset ${preset === p.id ? 'on' : ''}`}
                    onClick={() => setPreset(p.id)} title={(p.best_for || []).length ? `适合：${p.best_for.join('、')}` : ''}>
              <PresetSwatch palette={p.palette} /><b>{p.name}</b><small>{p.summary}</small>
            </button>
          ))}
        </div>
      </div>

      <DesignMdPicker design={design} setDesign={setDesign} />

      <ModelPicker picked={picked} setPicked={setPicked} />

      <div className="section-head"><h2>最近的网站</h2>
        {sites && sites.length > 0 && <Link to="/works" className="more">
          {sites.length > RECENT ? `作品集（全部 ${sites.length} 个）→` : '作品集 →'}</Link>}
      </div>
      {sites && sites.length === 0 && <div className="empty">还没有网站。</div>}
      <div className="st-list">
        {[...(sites || [])].sort((a, b) => (b.created || 0) - (a.created || 0)).slice(0, RECENT).map((s) => (
          <Link key={s.id} to={`/site/${s.id}`} className="st-item">
            <b>{s.title || s.topic}</b>
            <span className="muted">{siteTypeLabel(s.site_type_resolved || s.site_type)} · {s.sections} 节 · {ago(s.created)}</span>
            <span><span className={`pill ${s.status}`}>{STATUS[s.status] || s.status}</span>
              {s.deploy?.status === 'done' && <span className="pill done" style={{ marginLeft: 6 }}>已部署</span>}
              {s.local_only && <span className="pill" style={{ marginLeft: 6 }}>仅本地</span>}</span>
          </Link>
        ))}
      </div>
    </div>
  )
}
