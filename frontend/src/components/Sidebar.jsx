import { NavLink } from 'react-router-dom';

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
];

export default function Sidebar() {
  return (
    <aside className="w-[72px] bg-white border-r border-[#e3e8ee] flex flex-col items-center py-4 fixed top-0 left-0 bottom-0 z-[100] shadow-[1px_0_4px_rgba(0,0,0,0.02)]">
      <div className="w-9 h-9 bg-primary rounded-md flex items-center justify-center text-white font-semibold text-base mb-8 shadow-[0_2px_4px_rgba(0,0,0,0.05)] select-none">
        CL
      </div>

      <nav className="flex flex-col items-center gap-2 w-full">
        {navItems.map((item) => (
          <NavLink
            key={item.path}
            to={item.path}
            end={item.path === '/'}
            className={({ isActive }) =>
              `w-14 h-14 flex flex-col items-center justify-center gap-0.5 rounded-md text-[9px] font-bold uppercase tracking-[0.5px] cursor-pointer transition-all duration-150 ease-in-out border-none decoration-transparent ${
                isActive
                  ? 'text-white bg-primary shadow-[0_4px_10px_rgba(13,148,136,0.25)]'
                  : 'text-slate-500 bg-transparent hover:text-slate-800 hover:bg-slate-100'
              }`
            }
          >
            <span className="w-5 h-5">{item.icon}</span>
            <span>{item.label}</span>
          </NavLink>
        ))}
      </nav>

      <div className="mt-auto flex flex-col items-center">
        <button
          className="w-14 h-14 flex flex-col items-center justify-center gap-0.5 rounded-md text-slate-500 text-[9px] font-bold uppercase tracking-[0.5px] cursor-pointer transition-all duration-150 ease-in-out border-none bg-transparent hover:text-slate-800 hover:bg-slate-100"
          title="Sync with Tally"
        >
          <svg className="w-5 h-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
            <polyline points="23 4 23 10 17 10" />
            <polyline points="1 20 1 14 7 14" />
            <path d="M3.51 9a9 9 0 0 1 14.85-3.36L23 10M1 14l4.64 4.36A9 9 0 0 0 20.49 15" />
          </svg>
          <span>Sync</span>
        </button>
      </div>
    </aside>
  );
}
