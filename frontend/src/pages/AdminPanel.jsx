import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { fetchUsers, createUser, deleteUser, fetchCompanies, fetchUserCompanies, updateUserCompanies } from '../services/api';
import { useAuth } from '../context/AuthContext';

export default function AdminPanel() {
  const [users, setUsers] = useState([]);
  const [companies, setCompanies] = useState([]);
  const [selectedUser, setSelectedUser] = useState(null);
  const [userCompanies, setUserCompanies] = useState([]);
  const [username, setUsername] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [role, setRole] = useState('viewer');
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const [loading, setLoading] = useState(false);
  const { user: currentUser } = useAuth();
  const navigate = useNavigate();

  // Load users and companies on load
  useEffect(() => {
    async function loadData() {
      try {
        const u = await fetchUsers();
        setUsers(u);
        const c = await fetchCompanies();
        setCompanies(c);
      } catch (err) {
        setError('Failed to fetch admin dashboard details');
      }
    }
    loadData();
  }, []);

  // Fetch associated companies when a user is selected
  useEffect(() => {
    async function loadUserCompanies() {
      if (!selectedUser) return;
      try {
        const linked = await fetchUserCompanies(selectedUser.user_id);
        setUserCompanies(linked.map(c => c.company_id));
      } catch (err) {
        setError('Failed to fetch user permissions');
      }
    }
    loadUserCompanies();
  }, [selectedUser]);

  const handleCreateUser = async (e) => {
    e.preventDefault();
    if (!username.trim() || !email.trim() || !password.trim()) {
      setError('All fields are required');
      return;
    }
    setError('');
    setSuccess('');
    setLoading(true);

    try {
      const newUser = await createUser({
        username: username.trim(),
        email: email.trim(),
        password: password.trim(),
        role,
      });
      setUsers([...users, newUser]);
      setUsername('');
      setEmail('');
      setPassword('');
      setSuccess(`User ${newUser.username} created successfully!`);
    } catch (err) {
      setError(err.message || 'Failed to create user');
    } finally {
      setLoading(false);
    }
  };

  const handleSoftDeleteUser = async (userId) => {
    if (userId === currentUser?.user_id) {
      setError("You cannot delete your own admin account.");
      return;
    }
    if (!window.confirm('Are you sure you want to deactivate this user?')) return;
    setError('');
    setSuccess('');

    try {
      await deleteUser(userId);
      setUsers(users.map(u => u.user_id === userId ? { ...u, is_active: false } : u));
      if (selectedUser?.user_id === userId) {
        setSelectedUser(null);
      }
      setSuccess('User account deactivated successfully.');
    } catch (err) {
      setError('Failed to delete user');
    }
  };

  const handleCheckboxChange = (companyId) => {
    if (userCompanies.includes(companyId)) {
      setUserCompanies(userCompanies.filter(id => id !== companyId));
    } else {
      setUserCompanies([...userCompanies, companyId]);
    }
  };

  const handleSavePermissions = async () => {
    if (!selectedUser) return;
    setError('');
    setSuccess('');
    setLoading(true);

    try {
      await updateUserCompanies(selectedUser.user_id, userCompanies);
      setSuccess(`Permissions updated successfully for ${selectedUser.username}!`);
    } catch (err) {
      setError('Failed to update company permissions');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#f8fafc] text-slate-800 flex flex-col font-sans select-none relative overflow-hidden">
      {/* Background glow elements */}
      <div className="absolute top-[-20%] right-[-20%] w-[50%] h-[50%] rounded-full bg-[#0d253d]/5 blur-[120px] pointer-events-none" />
      <div className="absolute bottom-[-20%] left-[-20%] w-[50%] h-[50%] rounded-full bg-indigo-500/5 blur-[120px] pointer-events-none" />

      {/* Header bar */}
      <div className="flex items-center justify-between px-8 py-5 border-b border-slate-200 bg-white shadow-sm z-10">
        <div className="flex items-center gap-4">
          <button
            onClick={() => navigate('/')}
            className="p-2 rounded-lg bg-white border border-slate-200 hover:bg-slate-50 transition-all cursor-pointer flex items-center justify-center text-slate-500 hover:text-slate-800"
          >
            <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="2">
              <path strokeLinecap="round" strokeLinejoin="round" d="M10 19l-7-7m0 0l7-7m-7 7h18" />
            </svg>
          </button>
          <div>
            <h1 className="text-xl font-bold text-slate-800 tracking-[-0.5px]">Admin Security Console</h1>
            <p className="text-xs text-slate-500">Manage user accounts and client company permissions</p>
          </div>
        </div>
        <div className="text-sm font-medium text-slate-600 bg-slate-50 px-4 py-2 border border-slate-200 rounded-xl flex items-center gap-2">
          <span>Logged in as:</span>
          <span className="text-[#0d253d] font-bold">{currentUser?.username}</span>
          {currentUser?.is_super_admin && (
            <span className="text-[9px] bg-rose-100 text-rose-700 px-1.5 py-0.5 rounded font-bold uppercase tracking-wide">
              Main Admin
            </span>
          )}
        </div>
      </div>

      {/* Content wrapper */}
      <div className="flex-1 p-8 grid grid-cols-1 lg:grid-cols-3 gap-8 z-10 max-w-[1400px] w-full mx-auto overflow-y-auto">
        
        {/* Column 1: Users List & Management */}
        <div className="flex flex-col gap-8 lg:col-span-2">
          {/* Status alerts */}
          {error && (
            <div className="p-4 rounded-xl bg-rose-50 border border-rose-200 text-rose-600 text-xs font-medium">
              {error}
            </div>
          )}
          {success && (
            <div className="p-4 rounded-xl bg-emerald-50 border border-emerald-200 text-emerald-600 text-xs font-medium">
              {success}
            </div>
          )}

          {/* Registered Users */}
          <div className="p-6 rounded-2xl bg-white border border-slate-200 shadow-sm">
            <h2 className="text-lg font-bold mb-4 tracking-[-0.3px]">Registered Users</h2>
            <div className="overflow-x-auto">
              <table className="w-full text-left border-collapse">
                <thead>
                  <tr className="border-b border-slate-200 text-xs font-bold text-slate-500 uppercase tracking-[0.5px]">
                    <th className="py-3 px-4">Username</th>
                    <th className="py-3 px-4">Email</th>
                    <th className="py-3 px-4">Role</th>
                    <th className="py-3 px-4">Status</th>
                    <th className="py-3 px-4 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {users.map((u) => (
                    <tr
                      key={u.user_id}
                      onClick={() => u.role !== 'admin' && u.is_active && setSelectedUser(u)}
                      className={`border-b border-slate-100 hover:bg-slate-50/50 transition-all cursor-pointer text-sm ${
                        selectedUser?.user_id === u.user_id ? 'bg-slate-50 border-l-2 border-l-[#0d253d]' : ''
                      }`}
                    >
                      <td className="py-3.5 px-4 font-semibold">{u.username}</td>
                      <td className="py-3.5 px-4 text-slate-600">{u.email}</td>
                      <td className="py-3.5 px-4">
                        <span className={`px-2 py-0.5 rounded text-[10px] font-bold uppercase tracking-[0.3px] ${
                          u.role === 'admin' ? 'bg-[#0d253d]/10 text-[#0d253d] border border-[#0d253d]/20' : 'bg-blue-500/10 text-blue-600 border border-blue-500/20'
                        }`}>
                          {u.role}
                        </span>
                      </td>
                      <td className="py-3.5 px-4">
                        <span className={`text-xs ${u.is_active ? 'text-emerald-600' : 'text-slate-400 line-through'}`}>
                          {u.is_active ? 'Active' : 'Inactive'}
                        </span>
                      </td>
                      <td className="py-3.5 px-4 text-right" onClick={(e) => e.stopPropagation()}>
                        {u.is_active && u.user_id !== currentUser?.user_id && (u.role !== 'admin' || currentUser?.is_super_admin) && (
                          <button
                            onClick={() => handleSoftDeleteUser(u.user_id)}
                            className="text-rose-600 hover:text-rose-500 hover:underline text-xs cursor-pointer font-medium"
                          >
                            Deactivate
                          </button>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {/* Create User Form */}
          <div className="p-6 rounded-2xl bg-white border border-slate-200 shadow-sm">
            <h2 className="text-lg font-bold mb-4 tracking-[-0.3px]">Create User Account</h2>
            <form onSubmit={handleCreateUser} className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="flex flex-col gap-1.5">
                <label className="text-[11px] font-bold text-slate-500 tracking-[0.3px] uppercase">Username</label>
                <input
                  type="text"
                  value={username}
                  onChange={(e) => setUsername(e.target.value)}
                  disabled={loading}
                  placeholder="test_viewer"
                  className="bg-white border border-slate-200 focus:border-[#0d253d] focus:ring-1 focus:ring-[#0d253d]/10 outline-none rounded-xl px-4 py-2.5 text-sm text-slate-800 placeholder-slate-400 transition-all font-sans"
                />
              </div>

              <div className="flex flex-col gap-1.5">
                <label className="text-[11px] font-bold text-slate-500 tracking-[0.3px] uppercase">Email Address</label>
                <input
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  disabled={loading}
                  placeholder="viewer@client.com"
                  className="bg-white border border-slate-200 focus:border-[#0d253d] focus:ring-1 focus:ring-[#0d253d]/10 outline-none rounded-xl px-4 py-2.5 text-sm text-slate-800 placeholder-slate-400 transition-all font-sans"
                />
              </div>

              <div className="flex flex-col gap-1.5">
                <label className="text-[11px] font-bold text-slate-500 tracking-[0.3px] uppercase">Password</label>
                <input
                  type="password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  disabled={loading}
                  placeholder="Password password"
                  className="bg-white border border-slate-200 focus:border-[#0d253d] focus:ring-1 focus:ring-[#0d253d]/10 outline-none rounded-xl px-4 py-2.5 text-sm text-slate-800 placeholder-slate-400 transition-all font-sans"
                />
              </div>

              <div className="flex flex-col gap-1.5">
                <label className="text-[11px] font-bold text-slate-500 tracking-[0.3px] uppercase">Role</label>
                <select
                  value={role}
                  onChange={(e) => setRole(e.target.value)}
                  disabled={loading}
                  className="bg-white border border-slate-200 focus:border-[#0d253d] outline-none rounded-xl px-4 py-2.5 text-sm text-slate-800 placeholder-slate-400 transition-all font-sans"
                >
                  <option value="viewer">Viewer (Viewer-only, limited companies)</option>
                  <option value="admin">Administrator (CA/Owner, full permissions)</option>
                </select>
              </div>

              <div className="md:col-span-2 flex justify-end mt-2">
                <button
                  type="submit"
                  disabled={loading}
                  className="px-6 py-2.5 bg-[#0d253d] hover:bg-[#08192a] active:bg-[#05111c] text-white font-semibold text-sm rounded-xl transition-all shadow-md shadow-slate-900/10 cursor-pointer"
                >
                  Create Account
                </button>
              </div>
            </form>
          </div>
        </div>

        {/* Column 2: Scope Permissions Manager */}
        <div className="flex flex-col">
          <div className="p-6 rounded-2xl bg-white border border-slate-200 shadow-sm flex-1 flex flex-col h-full">
            <h2 className="text-lg font-bold mb-1 tracking-[-0.3px]">Company Permissions</h2>
            
            {selectedUser ? (
              <>
                <p className="text-xs text-slate-500 mb-6">
                  Select which companies <span className="text-slate-800 font-semibold">@{selectedUser.username}</span> can access
                </p>
                
                <div className="flex-1 overflow-y-auto pr-2 flex flex-col gap-3">
                  {companies.map((c) => (
                    <label
                      key={c.company_id}
                      className="flex items-center gap-3 p-3.5 rounded-xl border border-slate-200 bg-slate-50/50 hover:bg-slate-50 hover:border-slate-300 cursor-pointer select-none transition-all"
                    >
                      <input
                        type="checkbox"
                        checked={userCompanies.includes(c.company_id)}
                        onChange={() => handleCheckboxChange(c.company_id)}
                        className="w-4 h-4 rounded text-[#0d253d] focus:ring-[#0d253d] bg-white border-slate-300 focus:ring-offset-0 focus:ring-0 transition-all cursor-pointer accent-[#0d253d]"
                      />
                      <span className="text-sm font-semibold text-slate-700">{c.name}</span>
                    </label>
                  ))}
                </div>

                <button
                  onClick={handleSavePermissions}
                  disabled={loading}
                  className="w-full mt-6 py-3 bg-[#0d253d] hover:bg-[#08192a] active:bg-[#05111c] text-white font-semibold text-sm rounded-xl transition-all shadow-md shadow-slate-900/10 cursor-pointer flex items-center justify-center gap-2"
                >
                  {loading ? 'Saving...' : 'Save Permissions'}
                </button>
              </>
            ) : (
              <div className="flex-1 flex flex-col items-center justify-center p-8 text-center text-slate-400 border border-dashed border-slate-200 rounded-xl my-4">
                <svg className="w-10 h-10 mb-3 text-slate-300" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="1.5">
                  <path strokeLinecap="round" strokeLinejoin="round" d="M15.75 6a3.75 3.75 0 11-7.5 0 3.75 3.75 0 017.5 0zM4.501 20.118a7.5 7.5 0 0114.998 0A17.933 17.933 0 0112 21.75c-2.676 0-5.216-.584-7.499-1.632z" />
                </svg>
                <p className="text-sm font-medium">Select a standard user from the table to manage their company access permissions.</p>
              </div>
            )}
          </div>
        </div>

      </div>
    </div>
  );
}
