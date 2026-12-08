import React from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import './styles.css'
import Layout from './Layout.jsx'
import SitesPage from './pages/SitesPage.jsx'
import SitePage from './pages/SitePage.jsx'
import SettingsPage from './pages/SettingsPage.jsx'
import WorksPage from './pages/WorksPage.jsx'

createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <BrowserRouter>
      <Routes>
        <Route element={<Layout />}>
          <Route index element={<SitesPage />} />
          {/* The pages link back to /site (their platform URL): keep it working. */}
          <Route path="site" element={<Navigate to="/" replace />} />
          <Route path="site/:id" element={<SitePage />} />
          <Route path="works" element={<WorksPage />} />
          <Route path="settings" element={<SettingsPage />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Route>
      </Routes>
    </BrowserRouter>
  </React.StrictMode>,
)
