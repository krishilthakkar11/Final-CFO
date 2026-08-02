'use client';
import { useState, useEffect } from 'react';
import { useRouter } from 'next/navigation';
import { 
  Users, 
  FileText, 
  LogOut, 
  Save, 
  Download, 
  CheckCircle2, 
  AlertCircle, 
  Phone, 
  Mail, 
  Building2, 
  Sparkles 
} from 'lucide-react';

export default function AdminDashboard() {
  const [activeTab, setActiveTab] = useState('submissions'); // 'submissions' | 'content' | 'settings'
  const [contacts, setContacts] = useState([]);
  const [siteContent, setSiteContent] = useState(null);
  const [loading, setLoading] = useState(true);
  const [saveStatus, setSaveStatus] = useState({ loading: false, success: false, error: '' });
  const router = useRouter();

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    setLoading(true);
    try {
      const [subsRes, contentRes] = await Promise.all([
        fetch('/api/admin/submissions'),
        fetch('/api/admin/content'),
      ]);

      if (subsRes.ok) {
        const subsData = await subsRes.json();
        setContacts(subsData.contacts || []);
      }

      if (contentRes.ok) {
        const contentData = await contentRes.json();
        setSiteContent(contentData.content || null);
      }
    } catch (err) {
      console.error('Failed to fetch admin data:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleLogout = async () => {
    await fetch('/api/logout', { method: 'POST' });
    router.push('/admin/login');
  };

  const handleSaveContent = async () => {
    setSaveStatus({ loading: true, success: false, error: '' });
    try {
      const res = await fetch('/api/admin/content', {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ content: siteContent }),
      });

      const result = await res.json();
      if (res.ok && result.success) {
        setSaveStatus({ loading: false, success: true, error: '' });
        setTimeout(() => setSaveStatus({ loading: false, success: false, error: '' }), 3000);
      } else {
        setSaveStatus({ loading: false, success: false, error: result.error || 'Failed to save.' });
      }
    } catch (err) {
      setSaveStatus({ loading: false, success: false, error: 'Connection error while saving.' });
    }
  };

  const exportCSV = () => {
    if (!contacts.length) return;
    const headers = ['ID', 'Name', 'Phone', 'Email', 'Company', 'Service', 'Message', 'SubmittedAt'];
    const rows = contacts.map((c) => [
      c.id,
      `"${c.name}"`,
      `"${c.phone}"`,
      `"${c.email}"`,
      `"${c.companyName}"`,
      `"${c.service}"`,
      `"${(c.message || '').replace(/"/g, '""')}"`,
      c.submittedAt,
    ]);

    const csvContent = 'data:text/csv;charset=utf-8,' + [headers.join(','), ...rows.map((e) => e.join(','))].join('\n');
    const encodedUri = encodeURI(csvContent);
    const link = document.createElement('a');
    link.setAttribute('href', encodedUri);
    link.setAttribute('download', `shree_siya_leads_${Date.now()}.csv`);
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  };

  return (
    <div className="min-h-screen bg-[#071328] text-slate-100 pb-20">
      
      {/* Top Navbar */}
      <header className="bg-[#0D1F3C] border-b border-[#C9A84C]/20 sticky top-0 z-40 px-4 sm:px-8 py-4">
        <div className="max-w-7xl mx-auto flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-full bg-gradient-to-br from-[#E8C96A] to-[#C9A84C] flex items-center justify-center font-serif text-[#0D1F3C] font-bold text-xl shadow">
              S
            </div>
            <div>
              <h1 className="font-serif font-bold text-lg text-white">Shree Siya Admin</h1>
              <p className="text-[10px] text-[#C9A84C] font-medium uppercase tracking-wider">Control Panel</p>
            </div>
          </div>

          <div className="flex items-center gap-4">
            <a
              href="/"
              target="_blank"
              className="text-xs text-slate-300 hover:text-[#C9A84C] hidden sm:inline"
            >
              View Live Website ↗
            </a>
            <button
              onClick={handleLogout}
              className="px-3.5 py-1.5 rounded-lg bg-rose-950/60 text-rose-300 border border-rose-800/40 text-xs font-semibold hover:bg-rose-900/60 flex items-center gap-1.5 transition-colors"
            >
              <LogOut size={14} />
              <span>Logout</span>
            </button>
          </div>
        </div>
      </header>

      {/* Main Container */}
      <div className="max-w-7xl mx-auto px-4 sm:px-8 pt-8">
        
        {/* Navigation Tabs */}
        <div className="flex border-b border-slate-800 space-x-6 mb-8">
          <button
            onClick={() => setActiveTab('submissions')}
            className={`pb-3 text-sm font-semibold flex items-center gap-2 border-b-2 transition-colors ${
              activeTab === 'submissions'
                ? 'border-[#C9A84C] text-[#E8C96A]'
                : 'border-transparent text-slate-400 hover:text-slate-200'
            }`}
          >
            <Users size={18} />
            <span>Consultation Leads ({contacts.length})</span>
          </button>

          <button
            onClick={() => setActiveTab('content')}
            className={`pb-3 text-sm font-semibold flex items-center gap-2 border-b-2 transition-colors ${
              activeTab === 'content'
                ? 'border-[#C9A84C] text-[#E8C96A]'
                : 'border-transparent text-slate-400 hover:text-slate-200'
            }`}
          >
            <FileText size={18} />
            <span>Edit Website Content</span>
          </button>
        </div>

        {loading ? (
          <div className="py-20 text-center text-slate-400">Loading admin data...</div>
        ) : (
          <>
            {/* TAB 1: Contact Submissions */}
            {activeTab === 'submissions' && (
              <div className="space-y-6">
                <div className="flex items-center justify-between">
                  <div>
                    <h2 className="font-serif text-2xl font-bold text-white">Contact Consultation Requests</h2>
                    <p className="text-xs text-slate-400">All inbound leads from the website form</p>
                  </div>
                  <button
                    onClick={exportCSV}
                    disabled={!contacts.length}
                    className="px-4 py-2 rounded-xl bg-[#1A3358] border border-[#C9A84C]/40 text-xs font-bold text-[#E8C96A] hover:bg-[#C9A84C] hover:text-[#0D1F3C] transition-colors flex items-center gap-2 disabled:opacity-40"
                  >
                    <Download size={14} />
                    <span>Export to CSV</span>
                  </button>
                </div>

                {!contacts.length ? (
                  <div className="p-12 rounded-2xl bg-[#0D1F3C] border border-slate-800 text-center text-slate-400">
                    No consultation requests received yet.
                  </div>
                ) : (
                  <div className="bg-[#0D1F3C] border border-slate-800 rounded-2xl overflow-hidden shadow-xl">
                    <div className="overflow-x-auto">
                      <table className="w-full text-left text-xs">
                        <thead className="bg-[#1A3358] text-[#E8C96A] uppercase text-[10px] tracking-wider border-b border-slate-800">
                          <tr>
                            <th className="p-4">Date</th>
                            <th className="p-4">Name</th>
                            <th className="p-4">Phone</th>
                            <th className="p-4">Email</th>
                            <th className="p-4">Company</th>
                            <th className="p-4">Service Required</th>
                            <th className="p-4">Message</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-slate-800/60 text-slate-300">
                          {contacts.map((c) => (
                            <tr key={c.id} className="hover:bg-[#1A3358]/40 transition-colors">
                              <td className="p-4 text-slate-400 whitespace-nowrap">
                                {new Date(c.submittedAt).toLocaleDateString()}<br/>
                                <span className="text-[10px] text-slate-500">{new Date(c.submittedAt).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}</span>
                              </td>
                              <td className="p-4 font-bold text-white whitespace-nowrap">{c.name}</td>
                              <td className="p-4 font-mono text-[#C9A84C] whitespace-nowrap">{c.phone}</td>
                              <td className="p-4 whitespace-nowrap">{c.email}</td>
                              <td className="p-4 whitespace-nowrap">{c.companyName || 'N/A'}</td>
                              <td className="p-4 text-[#E8C96A] font-semibold whitespace-nowrap">{c.service}</td>
                              <td className="p-4 max-w-xs truncate" title={c.message}>{c.message}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </div>
                )}
              </div>
            )}

            {/* TAB 2: Edit Site Content */}
            {activeTab === 'content' && siteContent && (
              <div className="space-y-8 max-w-4xl">
                <div className="flex items-center justify-between">
                  <div>
                    <h2 className="font-serif text-2xl font-bold text-white">Edit Website Content</h2>
                    <p className="text-xs text-slate-400">Update company phone, email, headlines, stats, and founder bio</p>
                  </div>
                  <button
                    onClick={handleSaveContent}
                    disabled={saveStatus.loading}
                    className="px-6 py-2.5 rounded-xl bg-gradient-to-r from-[#E8C96A] to-[#C9A84C] text-[#0D1F3C] text-xs font-bold uppercase tracking-wider hover:scale-105 transition-all flex items-center gap-2"
                  >
                    <Save size={16} />
                    <span>{saveStatus.loading ? 'Saving...' : 'Save All Changes'}</span>
                  </button>
                </div>

                {saveStatus.success && (
                  <div className="p-4 rounded-xl bg-emerald-950 border border-emerald-500/40 text-emerald-300 text-xs flex items-center gap-2">
                    <CheckCircle2 size={16} />
                    <span>Changes saved successfully to site.json!</span>
                  </div>
                )}

                {/* Section 1: Company & Contact Info */}
                <div className="bg-[#0D1F3C] border border-slate-800 rounded-2xl p-6 space-y-4">
                  <h3 className="font-serif font-bold text-lg text-white border-b border-slate-800 pb-2 text-[#E8C96A]">
                    Company & Contact Information
                  </h3>
                  <div className="grid sm:grid-cols-2 gap-4">
                    <div>
                      <label className="block text-xs font-semibold text-slate-400 mb-1">Company Name</label>
                      <input
                        type="text"
                        value={siteContent.company.name}
                        onChange={(e) => setSiteContent({ ...siteContent, company: { ...siteContent.company, name: e.target.value } })}
                        className="w-full px-3 py-2 rounded-lg bg-[#1A3358] border border-slate-700 text-white text-sm"
                      />
                    </div>

                    <div>
                      <label className="block text-xs font-semibold text-slate-400 mb-1">Phone Number</label>
                      <input
                        type="text"
                        value={siteContent.company.phone}
                        onChange={(e) => setSiteContent({ ...siteContent, company: { ...siteContent.company, phone: e.target.value } })}
                        className="w-full px-3 py-2 rounded-lg bg-[#1A3358] border border-slate-700 text-white text-sm"
                      />
                    </div>

                    <div>
                      <label className="block text-xs font-semibold text-slate-400 mb-1">Email Address</label>
                      <input
                        type="email"
                        value={siteContent.company.email}
                        onChange={(e) => setSiteContent({ ...siteContent, company: { ...siteContent.company, email: e.target.value } })}
                        className="w-full px-3 py-2 rounded-lg bg-[#1A3358] border border-slate-700 text-white text-sm"
                      />
                    </div>

                    <div>
                      <label className="block text-xs font-semibold text-slate-400 mb-1">Sub-tagline</label>
                      <input
                        type="text"
                        value={siteContent.company.subTagline}
                        onChange={(e) => setSiteContent({ ...siteContent, company: { ...siteContent.company, subTagline: e.target.value } })}
                        className="w-full px-3 py-2 rounded-lg bg-[#1A3358] border border-slate-700 text-white text-sm"
                      />
                    </div>
                  </div>
                </div>

                {/* Section 2: Key Stats */}
                <div className="bg-[#0D1F3C] border border-slate-800 rounded-2xl p-6 space-y-4">
                  <h3 className="font-serif font-bold text-lg text-white border-b border-slate-800 pb-2 text-[#E8C96A]">
                    Key Business Statistics
                  </h3>
                  <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
                    <div>
                      <label className="block text-xs font-semibold text-slate-400 mb-1">Years Experience</label>
                      <input
                        type="text"
                        value={siteContent.stats.experience}
                        onChange={(e) => setSiteContent({ ...siteContent, stats: { ...siteContent.stats, experience: e.target.value } })}
                        className="w-full px-3 py-2 rounded-lg bg-[#1A3358] border border-slate-700 text-white text-sm font-bold"
                      />
                    </div>

                    <div>
                      <label className="block text-xs font-semibold text-slate-400 mb-1">Clients Served</label>
                      <input
                        type="text"
                        value={siteContent.stats.clients}
                        onChange={(e) => setSiteContent({ ...siteContent, stats: { ...siteContent.stats, clients: e.target.value } })}
                        className="w-full px-3 py-2 rounded-lg bg-[#1A3358] border border-slate-700 text-white text-sm font-bold"
                      />
                    </div>

                    <div>
                      <label className="block text-xs font-semibold text-slate-400 mb-1">Services Offered</label>
                      <input
                        type="text"
                        value={siteContent.stats.services}
                        onChange={(e) => setSiteContent({ ...siteContent, stats: { ...siteContent.stats, services: e.target.value } })}
                        className="w-full px-3 py-2 rounded-lg bg-[#1A3358] border border-slate-700 text-white text-sm font-bold"
                      />
                    </div>

                    <div>
                      <label className="block text-xs font-semibold text-slate-400 mb-1">Confidentiality</label>
                      <input
                        type="text"
                        value={siteContent.stats.confidentiality}
                        onChange={(e) => setSiteContent({ ...siteContent, stats: { ...siteContent.stats, confidentiality: e.target.value } })}
                        className="w-full px-3 py-2 rounded-lg bg-[#1A3358] border border-slate-700 text-white text-sm font-bold"
                      />
                    </div>
                  </div>
                </div>

                {/* Section 3: Founder / Leadership */}
                <div className="bg-[#0D1F3C] border border-slate-800 rounded-2xl p-6 space-y-4">
                  <h3 className="font-serif font-bold text-lg text-white border-b border-slate-800 pb-2 text-[#E8C96A]">
                    Leadership & Team Info
                  </h3>
                  <div className="space-y-4">
                    <div>
                      <label className="block text-xs font-semibold text-slate-400 mb-1">Founder / Leader Title</label>
                      <input
                        type="text"
                        value={siteContent.team.name}
                        onChange={(e) => setSiteContent({ ...siteContent, team: { ...siteContent.team, name: e.target.value } })}
                        className="w-full px-3 py-2 rounded-lg bg-[#1A3358] border border-slate-700 text-white text-sm"
                      />
                    </div>

                    <div>
                      <label className="block text-xs font-semibold text-slate-400 mb-1">Designation</label>
                      <input
                        type="text"
                        value={siteContent.team.designation}
                        onChange={(e) => setSiteContent({ ...siteContent, team: { ...siteContent.team, designation: e.target.value } })}
                        className="w-full px-3 py-2 rounded-lg bg-[#1A3358] border border-slate-700 text-white text-sm"
                      />
                    </div>

                    <div>
                      <label className="block text-xs font-semibold text-slate-400 mb-1">Founder Photo URL</label>
                      <input
                        type="text"
                        value={siteContent.team.photo}
                        onChange={(e) => setSiteContent({ ...siteContent, team: { ...siteContent.team, photo: e.target.value } })}
                        className="w-full px-3 py-2 rounded-lg bg-[#1A3358] border border-slate-700 text-white text-sm font-mono text-xs"
                      />
                    </div>

                    <div>
                      <label className="block text-xs font-semibold text-slate-400 mb-1">Bio Text</label>
                      <textarea
                        rows={3}
                        value={siteContent.team.bio}
                        onChange={(e) => setSiteContent({ ...siteContent, team: { ...siteContent.team, bio: e.target.value } })}
                        className="w-full px-3 py-2 rounded-lg bg-[#1A3358] border border-slate-700 text-white text-sm"
                      />
                    </div>
                  </div>
                </div>

                <div className="pt-4 flex justify-end">
                  <button
                    onClick={handleSaveContent}
                    disabled={saveStatus.loading}
                    className="px-8 py-3 rounded-xl bg-gradient-to-r from-[#E8C96A] to-[#C9A84C] text-[#0D1F3C] text-xs font-bold uppercase tracking-wider hover:scale-105 transition-all flex items-center gap-2"
                  >
                    <Save size={16} />
                    <span>Save All Changes</span>
                  </button>
                </div>
              </div>
            )}
          </>
        )}

      </div>
    </div>
  );
}
