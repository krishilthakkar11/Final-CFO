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
  AlertCircle 
} from 'lucide-react';

export default function AdminDashboard() {
  const [activeTab, setActiveTab] = useState('submissions'); // 'submissions' | 'content'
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
    <div className="min-h-screen bg-slate-50 text-slate-800 pb-20">
      
      {/* Top Navbar */}
      <header className="bg-white border-b border-slate-200 sticky top-0 z-40 px-4 sm:px-8 py-4 shadow-sm">
        <div className="max-w-7xl mx-auto flex items-center justify-between">
          <div className="flex items-center gap-3">
            <img src="/logo.png" alt="Shree Siya Logo" className="h-9 w-auto object-contain" />
            <div>
              <h1 className="font-serif font-bold text-lg text-[#0D1F3C]">Shree Siya Admin</h1>
              <p className="text-[10px] text-[#A68735] font-bold uppercase tracking-wider">Control Panel</p>
            </div>
          </div>

          <div className="flex items-center gap-4">
            <a
              href="/"
              target="_blank"
              className="text-xs font-semibold text-slate-600 hover:text-[#0D1F3C] hidden sm:inline"
            >
              View Live Website ↗
            </a>
            <button
              onClick={handleLogout}
              className="px-3.5 py-1.5 rounded-lg bg-rose-50 text-rose-700 border border-rose-200 text-xs font-bold hover:bg-rose-100 flex items-center gap-1.5 transition-colors"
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
        <div className="flex border-b border-slate-200 space-x-6 mb-8">
          <button
            onClick={() => setActiveTab('submissions')}
            className={`pb-3 text-sm font-bold flex items-center gap-2 border-b-2 transition-colors ${
              activeTab === 'submissions'
                ? 'border-[#C9A84C] text-[#0D1F3C]'
                : 'border-transparent text-slate-500 hover:text-slate-800'
            }`}
          >
            <Users size={18} />
            <span>Consultation Leads ({contacts.length})</span>
          </button>

          <button
            onClick={() => setActiveTab('content')}
            className={`pb-3 text-sm font-bold flex items-center gap-2 border-b-2 transition-colors ${
              activeTab === 'content'
                ? 'border-[#C9A84C] text-[#0D1F3C]'
                : 'border-transparent text-slate-500 hover:text-slate-800'
            }`}
          >
            <FileText size={18} />
            <span>Edit Website Content</span>
          </button>
        </div>

        {loading ? (
          <div className="py-20 text-center text-slate-500 font-medium">Loading admin data...</div>
        ) : (
          <>
            {/* TAB 1: Contact Submissions */}
            {activeTab === 'submissions' && (
              <div className="space-y-6">
                <div className="flex items-center justify-between">
                  <div>
                    <h2 className="font-serif text-2xl font-bold text-[#0D1F3C]">Contact Consultation Requests</h2>
                    <p className="text-xs text-slate-500 font-medium">All inbound leads submitted from the website</p>
                  </div>
                  <button
                    onClick={exportCSV}
                    disabled={!contacts.length}
                    className="px-4 py-2 rounded-xl bg-[#0D1F3C] text-white border border-[#0D1F3C] text-xs font-bold hover:bg-[#1A3358] transition-colors flex items-center gap-2 disabled:opacity-40 shadow-sm"
                  >
                    <Download size={14} />
                    <span>Export to CSV</span>
                  </button>
                </div>

                {!contacts.length ? (
                  <div className="p-12 rounded-2xl bg-white border border-slate-200 text-center text-slate-500 font-medium shadow-sm">
                    No consultation requests received yet.
                  </div>
                ) : (
                  <div className="bg-white border border-slate-200 rounded-2xl overflow-hidden shadow-md">
                    <div className="overflow-x-auto">
                      <table className="w-full text-left text-xs">
                        <thead className="bg-slate-50 text-[#0D1F3C] font-bold uppercase text-[10px] tracking-wider border-b border-slate-200">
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
                        <tbody className="divide-y divide-slate-100 text-slate-700">
                          {contacts.map((c) => (
                            <tr key={c.id} className="hover:bg-slate-50 transition-colors">
                              <td className="p-4 text-slate-500 whitespace-nowrap font-medium">
                                {new Date(c.submittedAt).toLocaleDateString()}<br/>
                                <span className="text-[10px] text-slate-400">{new Date(c.submittedAt).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}</span>
                              </td>
                              <td className="p-4 font-bold text-[#0D1F3C] whitespace-nowrap">{c.name}</td>
                              <td className="p-4 font-mono font-bold text-[#A68735] whitespace-nowrap">{c.phone}</td>
                              <td className="p-4 whitespace-nowrap font-medium">{c.email}</td>
                              <td className="p-4 whitespace-nowrap font-medium">{c.companyName || 'N/A'}</td>
                              <td className="p-4 text-[#0D1F3C] font-bold whitespace-nowrap">{c.service}</td>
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
                    <h2 className="font-serif text-2xl font-bold text-[#0D1F3C]">Edit Website Content</h2>
                    <p className="text-xs text-slate-500 font-medium">Update company phone, email, headlines, stats, and founder bio</p>
                  </div>
                  <button
                    onClick={handleSaveContent}
                    disabled={saveStatus.loading}
                    className="px-6 py-2.5 rounded-xl bg-gradient-to-r from-[#E8C96A] to-[#C9A84C] text-[#0D1F3C] text-xs font-bold uppercase tracking-wider hover:scale-105 transition-all flex items-center gap-2 shadow-md"
                  >
                    <Save size={16} />
                    <span>{saveStatus.loading ? 'Saving...' : 'Save All Changes'}</span>
                  </button>
                </div>

                {saveStatus.success && (
                  <div className="p-4 rounded-xl bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs font-bold flex items-center gap-2">
                    <CheckCircle2 size={16} />
                    <span>Changes saved successfully to site.json!</span>
                  </div>
                )}

                {/* Section 1: Company & Contact Info */}
                <div className="bg-white border border-slate-200 rounded-2xl p-6 space-y-4 shadow-sm">
                  <h3 className="font-serif font-bold text-lg text-[#0D1F3C] border-b border-slate-100 pb-2">
                    Company & Contact Information
                  </h3>
                  <div className="grid sm:grid-cols-2 gap-4">
                    <div>
                      <label className="block text-xs font-bold text-slate-600 mb-1">Company Name</label>
                      <input
                        type="text"
                        value={siteContent.company.name}
                        onChange={(e) => setSiteContent({ ...siteContent, company: { ...siteContent.company, name: e.target.value } })}
                        className="w-full px-3 py-2 rounded-lg bg-slate-50 border border-slate-200 text-slate-900 text-sm font-medium"
                      />
                    </div>

                    <div>
                      <label className="block text-xs font-bold text-slate-600 mb-1">Phone Number</label>
                      <input
                        type="text"
                        value={siteContent.company.phone}
                        onChange={(e) => setSiteContent({ ...siteContent, company: { ...siteContent.company, phone: e.target.value } })}
                        className="w-full px-3 py-2 rounded-lg bg-slate-50 border border-slate-200 text-slate-900 text-sm font-medium"
                      />
                    </div>

                    <div>
                      <label className="block text-xs font-bold text-slate-600 mb-1">Email Address</label>
                      <input
                        type="email"
                        value={siteContent.company.email}
                        onChange={(e) => setSiteContent({ ...siteContent, company: { ...siteContent.company, email: e.target.value } })}
                        className="w-full px-3 py-2 rounded-lg bg-slate-50 border border-slate-200 text-slate-900 text-sm font-medium"
                      />
                    </div>

                    <div>
                      <label className="block text-xs font-bold text-slate-600 mb-1">Sub-tagline</label>
                      <input
                        type="text"
                        value={siteContent.company.subTagline}
                        onChange={(e) => setSiteContent({ ...siteContent, company: { ...siteContent.company, subTagline: e.target.value } })}
                        className="w-full px-3 py-2 rounded-lg bg-slate-50 border border-slate-200 text-slate-900 text-sm font-medium"
                      />
                    </div>
                  </div>
                </div>

                {/* Section 2: Key Stats */}
                <div className="bg-white border border-slate-200 rounded-2xl p-6 space-y-4 shadow-sm">
                  <h3 className="font-serif font-bold text-lg text-[#0D1F3C] border-b border-slate-100 pb-2">
                    Key Business Statistics
                  </h3>
                  <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
                    <div>
                      <label className="block text-xs font-bold text-slate-600 mb-1">Years Experience</label>
                      <input
                        type="text"
                        value={siteContent.stats.experience}
                        onChange={(e) => setSiteContent({ ...siteContent, stats: { ...siteContent.stats, experience: e.target.value } })}
                        className="w-full px-3 py-2 rounded-lg bg-slate-50 border border-slate-200 text-slate-900 text-sm font-bold"
                      />
                    </div>

                    <div>
                      <label className="block text-xs font-bold text-slate-600 mb-1">Clients Served</label>
                      <input
                        type="text"
                        value={siteContent.stats.clients}
                        onChange={(e) => setSiteContent({ ...siteContent, stats: { ...siteContent.stats, clients: e.target.value } })}
                        className="w-full px-3 py-2 rounded-lg bg-slate-50 border border-slate-200 text-slate-900 text-sm font-bold"
                      />
                    </div>

                    <div>
                      <label className="block text-xs font-bold text-slate-600 mb-1">Services Offered</label>
                      <input
                        type="text"
                        value={siteContent.stats.services}
                        onChange={(e) => setSiteContent({ ...siteContent, stats: { ...siteContent.stats, services: e.target.value } })}
                        className="w-full px-3 py-2 rounded-lg bg-slate-50 border border-slate-200 text-slate-900 text-sm font-bold"
                      />
                    </div>

                    <div>
                      <label className="block text-xs font-bold text-slate-600 mb-1">Confidentiality</label>
                      <input
                        type="text"
                        value={siteContent.stats.confidentiality}
                        onChange={(e) => setSiteContent({ ...siteContent, stats: { ...siteContent.stats, confidentiality: e.target.value } })}
                        className="w-full px-3 py-2 rounded-lg bg-slate-50 border border-slate-200 text-slate-900 text-sm font-bold"
                      />
                    </div>
                  </div>
                </div>

                {/* Section 3: Founder / Leadership */}
                <div className="bg-white border border-slate-200 rounded-2xl p-6 space-y-4 shadow-sm">
                  <h3 className="font-serif font-bold text-lg text-[#0D1F3C] border-b border-slate-100 pb-2">
                    Leadership & Team Info
                  </h3>
                  <div className="space-y-4">
                    <div>
                      <label className="block text-xs font-bold text-slate-600 mb-1">Founder / Leader Title</label>
                      <input
                        type="text"
                        value={siteContent.team.name}
                        onChange={(e) => setSiteContent({ ...siteContent, team: { ...siteContent.team, name: e.target.value } })}
                        className="w-full px-3 py-2 rounded-lg bg-slate-50 border border-slate-200 text-slate-900 text-sm font-medium"
                      />
                    </div>

                    <div>
                      <label className="block text-xs font-bold text-slate-600 mb-1">Designation</label>
                      <input
                        type="text"
                        value={siteContent.team.designation}
                        onChange={(e) => setSiteContent({ ...siteContent, team: { ...siteContent.team, designation: e.target.value } })}
                        className="w-full px-3 py-2 rounded-lg bg-slate-50 border border-slate-200 text-slate-900 text-sm font-medium"
                      />
                    </div>

                    <div>
                      <label className="block text-xs font-bold text-slate-600 mb-1">Founder Photo URL</label>
                      <input
                        type="text"
                        value={siteContent.team.photo}
                        onChange={(e) => setSiteContent({ ...siteContent, team: { ...siteContent.team, photo: e.target.value } })}
                        className="w-full px-3 py-2 rounded-lg bg-slate-50 border border-slate-200 text-slate-900 text-sm font-mono text-xs"
                      />
                    </div>

                    <div>
                      <label className="block text-xs font-bold text-slate-600 mb-1">Bio Text</label>
                      <textarea
                        rows={3}
                        value={siteContent.team.bio}
                        onChange={(e) => setSiteContent({ ...siteContent, team: { ...siteContent.team, bio: e.target.value } })}
                        className="w-full px-3 py-2 rounded-lg bg-slate-50 border border-slate-200 text-slate-900 text-sm font-medium"
                      />
                    </div>
                  </div>
                </div>

                <div className="pt-4 flex justify-end">
                  <button
                    onClick={handleSaveContent}
                    disabled={saveStatus.loading}
                    className="px-8 py-3 rounded-xl bg-gradient-to-r from-[#E8C96A] to-[#C9A84C] text-[#0D1F3C] text-xs font-bold uppercase tracking-wider hover:scale-105 transition-all flex items-center gap-2 shadow-md"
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
