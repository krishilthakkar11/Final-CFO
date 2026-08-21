import { useState, useRef } from 'react';
import { NavLink } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { useDashboard } from '../hooks/useDashboardData';
import * as api from '../services/api';

const navItems = [
  {
    path: '/',
    label: 'Overview',
    icon: (
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
        <rect x="3" y="3" width="7" height="7" rx="1" />
        <rect x="14" y="3" width="7" height="7" rx="1" />
        <rect x="3" y="14" width="7" height="7" rx="1" />
        <rect x="14" y="14" width="7" height="7" rx="1" />
      </svg>
    ),
  },
  {
    path: '/accounts',
    label: 'Accounts',
    icon: (
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
        <path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20" />
        <path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z" />
      </svg>
    ),
  },
  {
    path: '/ratios',
    label: 'Ratios',
    icon: (
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
        <path d="M21.21 15.89A10 10 0 1 1 8 2.83" />
        <path d="M22 12A10 10 0 0 0 12 2v10z" />
      </svg>
    ),
  },
  {
    path: '/reports',
    label: 'Reports',
    icon: (
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
        <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
        <polyline points="14 2 14 8 20 8" />
        <line x1="16" y1="13" x2="8" y2="13" />
        <line x1="16" y1="17" x2="8" y2="17" />
        <line x1="10" y1="9" x2="8" y2="9" />
      </svg>
    ),
  },
  {
    path: '/agent',
    label: 'AI Agent',
    icon: (
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
        <path d="M12 8V4H8" />
        <rect width="16" height="12" x="4" y="8" rx="2" />
        <path d="M2 14h2" />
        <path d="M20 14h2" />
        <path d="M15 13v2" />
        <path d="M9 13v2" />
      </svg>
    ),
  },
  {
    path: '/presentation-studio',
    label: 'PPT Studio',
    icon: (
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
        <path d="M2 3h20" />
        <path d="M21 3v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V3" />
        <path d="m7 21 5-5 5 5" />
      </svg>
    ),
  },
];

export default function Sidebar() {
  const { user, isAdmin, logout, updateUserAvatar } = useAuth();
  const { buildContextUrl } = useDashboard();
  const fileInputRef = useRef(null);
  
  const avatar = user?.avatar_url || localStorage.getItem('user_avatar') || null;
  const [showMenu, setShowMenu] = useState(false);
  const [isViewing, setIsViewing] = useState(false);

  const handleAvatarClick = () => {
    setShowMenu((prev) => !prev);
  };

  const handleUploadClick = () => {
    setShowMenu(false);
    if (fileInputRef.current) {
      fileInputRef.current.click();
    }
  };

  const handleViewClick = () => {
    setShowMenu(false);
    setIsViewing(true);
  };

  const handleRemovePhoto = async () => {
    setShowMenu(false);
    localStorage.removeItem('user_avatar');
    if (updateUserAvatar) updateUserAvatar(null);
    try {
      await api.updateProfilePicture(null);
    } catch (err) {
      console.error('Failed to remove avatar from server:', err);
    }
  };

  const handleFileChange = (e) => {
    const file = e.target.files?.[0];
    if (file) {
      if (file.size > 5 * 1024 * 1024) {
        alert('Please select an image smaller than 5MB.');
        return;
      }
      const reader = new FileReader();
      reader.onload = async (event) => {
        const base64Data = event.target.result;
        localStorage.setItem('user_avatar', base64Data);
        if (updateUserAvatar) updateUserAvatar(base64Data);
        try {
          await api.updateProfilePicture(base64Data);
        } catch (err) {
          console.error('Failed to upload avatar to server:', err);
        }
      };
      reader.readAsDataURL(file);
    }
  };

  return (
    <aside className="w-[88px] bg-[#0d253d] text-white border-r border-[#08192a] flex flex-col items-center py-4 fixed top-0 left-0 bottom-0 z-[100] shadow-[2px_0_10px_rgba(0,0,0,0.15)]">
      {/* Hidden File Input for Profile Picture Upload */}
      <input
        type="file"
        ref={fileInputRef}
        onChange={handleFileChange}
        accept="image/*"
        className="hidden"
      />

      {/* Avatar Container with Menu & View Support */}
      <div className="relative mb-1 flex flex-col items-center">
        {/* Bigger Circular Profile Avatar */}
        <div
          onClick={handleAvatarClick}
          title="Click for profile photo options"
          className="relative w-12 h-12 rounded-full cursor-pointer group flex items-center justify-center select-none shadow-md border-2 border-white/40 hover:border-white transition-all duration-200"
        >
          {avatar ? (
            <img
              src={avatar}
              alt="Profile Avatar"
              className="w-full h-full rounded-full object-cover"
            />
          ) : (
            <div className="w-full h-full rounded-full bg-white/20 backdrop-blur-xs flex items-center justify-center text-white font-bold text-sm tracking-wider">
              {user?.username ? user.username.substring(0, 2).toUpperCase() : 'CL'}
            </div>
          )}
          {/* Camera Hover Overlay */}
          <div className="absolute inset-0 rounded-full bg-black/50 opacity-0 group-hover:opacity-100 flex items-center justify-center transition-opacity duration-150">
            <svg className="w-4.5 h-4.5 text-white" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
              <path d="M23 19a2 2 0 0 1-2 2H3a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h4l2-3h6l2 3h4a2 2 0 0 1 2 2z" />
              <circle cx="12" cy="13" r="4" />
            </svg>
          </div>
        </div>

        {/* User Name & Role Badge Below Avatar */}
        <div className="flex flex-col items-center text-center mt-1.5 mb-4 w-full px-1 select-none">
          <span className="text-[11px] font-bold text-white truncate w-full max-w-[76px]" title={user?.username}>
            {user?.username || 'User'}
          </span>
          <span className="text-[8px] font-extrabold uppercase tracking-wider text-sky-200 bg-white/10 border border-white/20 px-1 py-0.2 rounded mt-0.5 leading-none">
            {user?.role || 'User'}
          </span>
        </div>

        {/* Floating Options Dropdown Menu */}
        {showMenu && (
          <>
            <div className="fixed inset-0 z-[110]" onClick={() => setShowMenu(false)} />
            <div className="absolute top-14 left-14 z-[120] bg-white border border-slate-200 rounded-lg shadow-xl py-1 w-36 text-xs text-slate-700 font-medium animate-fadeIn">
              <button
                onClick={handleViewClick}
                className="w-full text-left px-3 py-1.5 hover:bg-slate-100 flex items-center gap-2 cursor-pointer"
              >
                <svg className="w-3.5 h-3.5 text-slate-500" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                  <path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z" />
                  <circle cx="12" cy="12" r="3" />
                </svg>
                View Photo
              </button>
              <button
                onClick={handleUploadClick}
                className="w-full text-left px-3 py-1.5 hover:bg-slate-100 flex items-center gap-2 cursor-pointer"
              >
                <svg className="w-3.5 h-3.5 text-slate-500" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                  <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
                  <polyline points="17 8 12 3 7 8" />
                  <line x1="12" y1="3" x2="12" y2="15" />
                </svg>
                Change Photo
              </button>
              {avatar && (
                <button
                  onClick={handleRemovePhoto}
                  className="w-full text-left px-3 py-1.5 hover:bg-rose-50 text-rose-600 flex items-center gap-2 cursor-pointer border-t border-slate-100 mt-0.5 pt-1.5"
                >
                  <svg className="w-3.5 h-3.5 text-rose-500" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                    <polyline points="3 6 5 6 21 6" />
                    <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2" />
                  </svg>
                  Remove Photo
                </button>
              )}
            </div>
          </>
        )}
      </div>

      {/* Enlarged Photo View Lightbox Modal */}
      {isViewing && (
        <div
          className="fixed inset-0 z-[200] bg-slate-900/80 backdrop-blur-md flex items-center justify-center p-4"
          onClick={() => setIsViewing(false)}
        >
          <div className="relative bg-white p-3 rounded-2xl shadow-2xl flex flex-col items-center animate-scaleIn max-w-sm" onClick={(e) => e.stopPropagation()}>
            <button
              onClick={() => setIsViewing(false)}
              className="absolute -top-3 -right-3 bg-slate-800 text-white w-7 h-7 rounded-full flex items-center justify-center text-xs font-bold shadow-md hover:bg-slate-900 cursor-pointer"
            >
              ✕
            </button>
            <div className="w-64 h-64 rounded-full overflow-hidden border-4 border-[#0d253d] shadow-lg relative flex items-center justify-center bg-slate-100">
              {avatar ? (
                <img
                  src={avatar}
                  alt="Enlarged Profile Avatar"
                  className="w-full h-full object-cover transition-transform duration-500 hover:scale-105"
                />
              ) : (
                <div className="w-full h-full bg-[#0d253d] flex items-center justify-center text-white font-bold text-4xl">
                  {user?.username ? user.username.substring(0, 2).toUpperCase() : 'CL'}
                </div>
              )}
            </div>
            <span className="mt-3 text-sm font-bold text-slate-800">{user?.username}</span>
            <span className="text-xs text-[#0d253d] font-semibold uppercase">{user?.role}</span>
          </div>
        </div>
      )}

      <nav className="flex flex-col items-center gap-3 w-full px-2">
        {navItems.map((item) => (
          <NavLink
            key={item.path}
            to={buildContextUrl(item.path)}
            end={item.path === '/'}
            className={({ isActive }) =>
              `w-16 h-16 flex flex-col items-center justify-center gap-1 rounded-xl text-[9px] font-bold uppercase tracking-[0.5px] cursor-pointer transition-all duration-150 ease-in-out border-none decoration-transparent ${
                isActive
                  ? 'text-sky-200 bg-sky-900/35 border border-sky-400/20 font-extrabold backdrop-blur-xs'
                  : 'text-slate-300 bg-transparent hover:text-white hover:bg-white/10'
              }`
            }
          >
            <span className="w-5 h-5">{item.icon}</span>
            <span>{item.label}</span>
          </NavLink>
        ))}

        {isAdmin && (
          <NavLink
            to="/admin"
            className={({ isActive }) =>
              `w-16 h-16 flex flex-col items-center justify-center gap-1 rounded-xl text-[9px] font-bold uppercase tracking-[0.5px] cursor-pointer transition-all duration-150 ease-in-out border-none decoration-transparent ${
                isActive
                  ? 'text-sky-200 bg-sky-900/35 border border-sky-400/20 font-extrabold backdrop-blur-xs'
                  : 'text-slate-300 bg-transparent hover:text-white hover:bg-white/10'
              }`
            }
          >
            <span className="w-5 h-5">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" />
              </svg>
            </span>
            <span>Admin</span>
          </NavLink>
        )}
      </nav>

      <div className="mt-auto flex flex-col items-center w-full px-2">
        <button
          onClick={logout}
          className="w-16 h-16 flex flex-col items-center justify-center gap-1 rounded-xl text-slate-300 hover:text-rose-300 hover:bg-white/10 text-[9px] font-bold uppercase tracking-[0.5px] cursor-pointer transition-all duration-150 ease-in-out border-none bg-transparent"
          title="Sign Out"
        >
          <svg className="w-5 h-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
            <path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4" />
            <polyline points="16 17 21 12 16 7" />
            <line x1="21" y1="12" x2="9" y2="12" />
          </svg>
          <span>Logout</span>
        </button>
      </div>
    </aside>
  );
}
