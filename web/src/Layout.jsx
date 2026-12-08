import { NavLink, Outlet, useLocation } from 'react-router-dom'

const ico = {
  site: 'M12 3l8 4.5v9L12 21l-8-4.5v-9zM12 12l8-4.5M12 12v9M12 12L4 7.5',
  works: 'M4 4h7v7H4zM13 4h7v7h-7zM4 13h7v7H4zM13 13h7v7h-7z',
  settings: 'M12 9a3 3 0 1 0 0 6 3 3 0 0 0 0-6zM12 2v3M12 19v3M2 12h3M19 12h3M5 5l2 2M17 17l2 2M5 19l2-2M17 7l2-2',
}
const I = ({ d }) => (
  <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor"
       strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round"><path d={d} /></svg>
)

export default function Layout() {
  // 3D 网站 (/) stays highlighted while a site detail (/site/:id) is open.
  const path = useLocation().pathname
  const onSites = path === '/' || path.startsWith('/site')
  return (
    <div className="shell">
      <aside className="side">
        <div className="brand">
          <div className="logo">3D</div>
          <div><b>3D 网站生成器</b><small>Cinematic 3D Site</small></div>
        </div>
        <NavLink to="/" className={() => `nav ${onSites ? 'on' : ''}`}><I d={ico.site} /><span>3D 网站</span></NavLink>
        <NavLink to="/works" className={({ isActive }) => `nav ${isActive ? 'on' : ''}`}><I d={ico.works} /><span>作品集</span></NavLink>
        <NavLink to="/settings" className={({ isActive }) => `nav ${isActive ? 'on' : ''}`}><I d={ico.settings} /><span>设置</span></NavLink>
        <div className="side-foot">单用户 · 本地运行</div>
      </aside>
      <main className="main"><Outlet /></main>
    </div>
  )
}
