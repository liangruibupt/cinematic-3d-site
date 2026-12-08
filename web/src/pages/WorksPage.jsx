import { useEffect, useMemo, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { api, ago, isLive, STATUS, usePoll } from '../api.js'
import { SITE_TYPES, siteTypeLabel } from './SitesPage.jsx'

// 作品集: every site, with filters and search. Filters live in the URL (?q=&status=...)
// so a filtered view can be bookmarked or shared.

const STATUS_GROUPS = [
  { id: '', label: '全部' },
  { id: 'done', label: '已完成', test: (s) => s.status === 'done' },
  { id: 'live', label: '制作中', test: (s) => isLive(s) },
  { id: 'failed', label: '失败', test: (s) => s.status === 'failed' || s.status === 'cancelled' },
]
const DESIGN = [
  { id: '', label: '全部' },
  { id: 'none', label: '不用 DESIGN.md', test: (s) => !s.design_md },
  { id: 'awesome', label: 'awesome-design-md', test: (s) => s.design_md?.source === 'awesome' },
  { id: 'vibefather', label: 'VibeFather', test: (s) => s.design_md?.source === 'vibefather' },
  { id: 'paste', label: '粘贴', test: (s) => s.design_md?.source === 'paste' },
]
const SORTS = [
  { id: 'new', label: '最新在前', fn: (a, b) => (b.created || 0) - (a.created || 0) },
  { id: 'old', label: '最早在前', fn: (a, b) => (a.created || 0) - (b.created || 0) },
  { id: 'title', label: '按标题', fn: (a, b) => (a.title || a.topic || '').localeCompare(b.title || b.topic || '', 'zh') },
]
const KEYS = ['q', 'status', 'type', 'preset', 'design', 'deployed', 'recorded', 'sort']

const CSS = `
.wk-filters{display:flex;flex-wrap:wrap;gap:8px 14px;align-items:center;margin:0 0 14px}
.wk-filters label{display:flex;gap:6px;align-items:center;font-size:13px;color:var(--ink2)}
.wk-filters select{border:1px solid var(--line2);border-radius:8px;padding:4px 8px;background:#fff}
.wk-filters input[type=search]{flex:1;min-width:240px;border:1px solid var(--line2);border-radius:10px;padding:7px 11px;background:#fff;font-size:14px}
.wk-filters .chk{gap:4px}
.wk-count{font-size:13px;color:var(--ink3);margin:0 0 10px;display:flex;gap:12px;align-items:center}
.wk-count button{border:0;background:none;color:var(--accent);cursor:pointer;font-size:13px;padding:0}
.wk-card .thumb img{object-fit:cover}
.wk-card .tags{display:flex;flex-wrap:wrap;gap:4px;margin-top:6px}
.wk-card .tag{font-size:11px;padding:1px 7px;border-radius:99px;background:#efe7dc;color:var(--ink2)}
.wk-card .sub2{font-size:12px;color:var(--ink3);margin-top:2px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
`

export default function WorksPage() {
  const [sites, error] = usePoll(() => api('/sites'), 5000, (xs) => (xs || []).some(isLive), [])
  const [presets, setPresets] = useState([])
  useEffect(() => { api('/sites/presets').then(setPresets).catch(() => setPresets([])) }, [])
  const [params, setParams] = useSearchParams()
  const f = Object.fromEntries(KEYS.map((k) => [k, params.get(k) || '']))
  const [q, setQ] = useState(f.q)
  useEffect(() => {
    const t = setTimeout(() => set('q', q.trim()), 250)
    return () => clearTimeout(t)
  }, [q]) // eslint-disable-line react-hooks/exhaustive-deps
  function set(k, v) {
    const next = new URLSearchParams(params)
    if (v) next.set(k, v); else next.delete(k)
    setParams(next, { replace: true })
  }
  const presetName = (id) => presets.find((p) => p.id === id)?.name || id
  const shown = useMemo(() => {
    const words = f.q.toLowerCase().split(/\s+/).filter(Boolean)
    const st = STATUS_GROUPS.find((x) => x.id === f.status)
    const dm = DESIGN.find((x) => x.id === f.design)
    const sort = SORTS.find((x) => x.id === f.sort) || SORTS[0]
    return (sites || []).filter((s) => {
      if (st?.test && !st.test(s)) return false
      if (dm?.test && !dm.test(s)) return false
      if (f.type && (s.site_type_resolved || s.site_type) !== f.type) return false
      if (f.preset && (s.preset_id || s.style_preset) !== f.preset) return false
      if (f.deployed && s.deploy?.status !== 'done') return false
      if (f.recorded && !s.recorded) return false
      if (!words.length) return true
      const hay = [s.title, s.topic, s.design_md?.title, s.design_md?.ref, presetName(s.preset_id),
        siteTypeLabel(s.site_type_resolved || s.site_type)].join(' ').toLowerCase()
      return words.every((w) => hay.includes(w))
    }).sort(sort.fn)
  }, [sites, presets, params]) // eslint-disable-line react-hooks/exhaustive-deps
  const active = KEYS.some((k) => k !== 'sort' && f[k])
  return (
    <div className="page">
      <style>{CSS}</style>
      <h1 className="h1-sm">作品集</h1>
      <p className="sub">所有生成的 3D 网站，可以按状态、类型、风格和设计规范筛选，或者搜索标题和主题。</p>
      <div className="wk-filters">
        <input type="search" value={q} onChange={(e) => setQ(e.target.value)}
               placeholder="搜索标题、主题、DESIGN.md 品牌或模板…" aria-label="搜索作品" />
        <label>状态
          <select value={f.status} onChange={(e) => set('status', e.target.value)}>
            {STATUS_GROUPS.map((x) => <option key={x.id} value={x.id}>{x.label}</option>)}
          </select>
        </label>
        <label>网站类型
          <select value={f.type} onChange={(e) => set('type', e.target.value)}>
            <option value="">全部</option>
            {SITE_TYPES.filter((t) => t.id !== 'auto').map((t) => <option key={t.id} value={t.id}>{t.label}</option>)}
          </select>
        </label>
        <label>风格
          <select value={f.preset} onChange={(e) => set('preset', e.target.value)}>
            <option value="">全部</option>
            {presets.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
          </select>
        </label>
        <label>设计规范
          <select value={f.design} onChange={(e) => set('design', e.target.value)}>
            {DESIGN.map((x) => <option key={x.id} value={x.id}>{x.label}</option>)}
          </select>
        </label>
        <label className="chk"><input type="checkbox" checked={!!f.deployed}
               onChange={(e) => set('deployed', e.target.checked ? '1' : '')} />已部署</label>
        <label className="chk"><input type="checkbox" checked={!!f.recorded}
               onChange={(e) => set('recorded', e.target.checked ? '1' : '')} />有录屏</label>
        <label>排序
          <select value={f.sort || 'new'} onChange={(e) => set('sort', e.target.value === 'new' ? '' : e.target.value)}>
            {SORTS.map((x) => <option key={x.id} value={x.id}>{x.label}</option>)}
          </select>
        </label>
      </div>
      {error && <div className="error">{error}</div>}
      {sites && <div className="wk-count">
        <span>{active ? `筛选出 ${shown.length} / ${sites.length} 个` : `共 ${sites.length} 个`}</span>
        {active && <button onClick={() => { setQ(''); setParams(new URLSearchParams(), { replace: true }) }}>清除筛选</button>}
      </div>}
      {sites && sites.length === 0 && <div className="empty">还没有网站。到「3D 网站」新建一个。</div>}
      {sites && sites.length > 0 && shown.length === 0 && <div className="empty">没有符合条件的网站。</div>}
      <div className="grid">{shown.map((s) => <SiteCard key={s.id} s={s} presetName={presetName} />)}</div>
    </div>
  )
}

function SiteCard({ s, presetName }) {
  const evalPass = s.eval ? s.eval.passed : undefined
  const evalNote = s.eval?.failed?.length ? `（${s.eval.failed.join('、')}）` : ''
  return (
    <Link to={`/site/${s.id}`} className="card wk-card">
      <div className="thumb">
        {s.thumb_url
          ? <img src={s.thumb_url} alt="" loading="lazy" />
          : <div className={`placeholder ${s.status}`}><small>{STATUS[s.status] || s.status}</small></div>}
      </div>
      <div className="card-body">
        <div className="title">{s.title || s.topic}</div>
        {s.title && s.topic && s.title !== s.topic && <div className="sub2">{s.topic}</div>}
        <div className="meta">
          <span className={`pill ${s.status}`}>{STATUS[s.status] || s.status}</span>
          <span>{siteTypeLabel(s.site_type_resolved || s.site_type)} · {s.sections} 节</span>
          <span>{ago(s.created)}</span>
        </div>
        <div className="tags">
          {(s.preset_id || (s.style_preset && s.style_preset !== 'auto')) &&
            <span className="tag">{presetName(s.preset_id || s.style_preset)}</span>}
          {s.design_md && <span className="tag">DESIGN.md · {s.design_md.title || s.design_md.ref || '粘贴'}</span>}
          {evalPass === true && <span className="tag">评估通过{evalNote}</span>}
          {evalPass === false && <span className="tag">评估未通过{evalNote}</span>}
          {s.deploy?.status === 'done' && <span className="tag">已部署</span>}
          {s.recorded && <span className="tag">有录屏</span>}
          {s.local_only && <span className="tag">仅本地</span>}
        </div>
      </div>
    </Link>
  )
}
