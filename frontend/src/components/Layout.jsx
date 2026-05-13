import React from 'react';
import { NavLink, useNavigate } from 'react-router-dom';
import { MessageSquare, Upload, FileText, Film, LogOut } from 'lucide-react';
import useAuthStore from '../stores/authStore';

export default function Layout({ children }) {
  const { user, logout } = useAuthStore();
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  return (
    <div className="app-layout">
      <nav className="sidebar">
        <div className="sidebar-logo">
          <div className="logo-icon">D</div>
          <h1>DocuAI</h1>
        </div>

        <NavLink to="/chat" className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}>
          <MessageSquare size={18} /> Chat
        </NavLink>
        <NavLink to="/upload" className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}>
          <Upload size={18} /> Upload
        </NavLink>
        <NavLink to="/documents" className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}>
          <FileText size={18} /> Documents
        </NavLink>
        <NavLink to="/media" className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}>
          <Film size={18} /> Media
        </NavLink>

        <div style={{ flex: 1 }} />

        {user && (
          <div style={{ padding: '12px 16px', fontSize: '0.85rem', color: 'var(--text-muted)' }}>
            {user.name}
          </div>
        )}
        <button className="nav-item" onClick={handleLogout} style={{ border: 'none', background: 'none', width: '100%', textAlign: 'left' }}>
          <LogOut size={18} /> Logout
        </button>
      </nav>

      <main className="main-content">
        {children}
      </main>
    </div>
  );
}
