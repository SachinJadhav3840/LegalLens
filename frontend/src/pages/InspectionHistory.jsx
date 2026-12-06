import { useEffect, useState } from 'react';
import { ArrowLeft, FileText, Search, Loader2, Trash2, RefreshCw, Download, FilePlus } from 'lucide-react';
import { listInspections, deleteInspection, clearAllInspections, generateReport, getReportDownloadUrl } from '../services/api';

const InspectionHistory = ({ onBack }) => {
  const [search, setSearch] = useState('');
  const [inspections, setInspections] = useState([]);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState({});

  const load = () => {
    setLoading(true);
    listInspections()
      .then((data) => setInspections(data.inspections || []))
      .catch(() => setInspections([]))
      .finally(() => setLoading(false));
  };

  useEffect(() => { load(); }, []);

  const handleDelete = async (id, name) => {
    if (!window.confirm(`Delete inspection "${name || id.slice(0, 8)}"?`)) return;
    try {
      await deleteInspection(id);
      setInspections((prev) => prev.filter((i) => i.id !== id));
    } catch (err) {
      alert(err.response?.data?.detail || 'Delete failed');
    }
  };

  const handleClearAll = async () => {
    if (inspections.length === 0) return;
    if (!window.confirm(`Delete ALL ${inspections.length} inspections?`)) return;
    try {
      await clearAllInspections();
      setInspections([]);
    } catch (err) {
      alert(err.response?.data?.detail || 'Clear failed');
    }
  };

  const handleReport = async (inspection) => {
    setBusy((b) => ({ ...b, [inspection.id]: true }));
    try {
      const res = await generateReport(inspection.id);
      window.open(getReportDownloadUrl(res.report_id), '_blank');
    } catch (err) {
      alert(err.response?.data?.detail || 'Report generation failed');
    } finally {
      setBusy((b) => ({ ...b, [inspection.id]: false }));
    }
  };

  const filtered = inspections.filter((i) =>
    (i.product_name || '').toLowerCase().includes(search.toLowerCase()) ||
    (i.id || '').toLowerCase().includes(search.toLowerCase())
  );

  const StatusPill = ({ status }) => (
    <span
      className={`px-2 py-0.5 rounded-full text-[10px] sm:text-xs font-medium ${
        status === 'PASS'
          ? 'bg-green-100 text-green-700'
          : status === 'VIOLATION'
          ? 'bg-red-100 text-red-700'
          : 'bg-yellow-100 text-yellow-700'
      }`}
    >
      {status}
    </span>
  );

  return (
    <div className="max-w-7xl mx-auto">
      <div className="flex items-start sm:items-center justify-between mb-4 sm:mb-6 flex-wrap gap-3">
        <div className="flex items-center">
          <button
            onClick={onBack}
            className="mr-3 sm:mr-4 h-9 w-9 sm:h-10 sm:w-10 rounded-xl bg-white/70 backdrop-blur border border-white shadow-sm flex items-center justify-center hover:-translate-x-0.5 hover:shadow-md transition-all"
          >
            <ArrowLeft className="h-4 w-4 sm:h-5 sm:w-5 text-primary-navy" />
          </button>
          <h2 className="text-lg sm:text-2xl font-bold text-primary-navy">Inspection History</h2>
        </div>
        <div className="flex gap-2">
          <button
            onClick={load}
            className="px-2.5 sm:px-3 py-2 border border-gray-300 rounded-lg hover:bg-gray-50 flex items-center text-xs sm:text-sm"
          >
            <RefreshCw className="h-3.5 w-3.5 sm:h-4 sm:w-4 sm:mr-1" />
            <span className="hidden sm:inline">Refresh</span>
          </button>
          {inspections.length > 0 && (
            <button
              onClick={handleClearAll}
              className="px-2.5 sm:px-3 py-2 bg-red-600 text-white rounded-lg hover:bg-red-700 flex items-center text-xs sm:text-sm"
            >
              <Trash2 className="h-3.5 w-3.5 sm:h-4 sm:w-4 sm:mr-1" />
              <span className="hidden sm:inline">Clear All</span>
            </button>
          )}
        </div>
      </div>

      <div className="card mb-4 sm:mb-6 p-3 sm:p-6">
        <div className="relative">
          <Search className="absolute left-3 top-3 h-4 w-4 sm:h-5 sm:w-5 text-gray-400" />
          <input
            type="text"
            placeholder="Search by product or inspection ID..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="input-field pl-9 sm:pl-10 text-sm sm:text-base"
          />
        </div>
      </div>

      {/* ---------- Loading ---------- */}
      {loading ? (
        <div className="card text-center py-12 sm:py-16">
          <Loader2 className="h-8 w-8 sm:h-10 sm:w-10 mx-auto animate-spin text-primary-blue" />
          <p className="text-gray-600 mt-3 text-sm">Loading inspections...</p>
        </div>
      ) : filtered.length === 0 ? (
        <div className="card text-center py-12 sm:py-16">
          <FileText className="h-12 w-12 sm:h-16 sm:w-16 mx-auto text-gray-300 mb-4" />
          <h3 className="text-base sm:text-lg font-semibold text-gray-600 mb-2">No Inspections Yet</h3>
          <p className="text-sm text-gray-500">Start a new inspection to see it here.</p>
        </div>
      ) : (
        <>
          {/* ---------- Mobile: card list ---------- */}
          <div className="lg:hidden space-y-3">
            {filtered.map((i) => (
              <div key={i.id} className="card p-4">
                <div className="flex items-start justify-between mb-2 gap-2">
                  <div className="min-w-0">
                    <p className="font-semibold text-primary-navy text-sm truncate">
                      {i.product_name || 'Untitled'}
                    </p>
                    <p className="text-[10px] text-gray-400 font-mono truncate">
                      {i.id.slice(0, 12)}…
                    </p>
                  </div>
                  <StatusPill status={i.overall_status} />
                </div>

                <div className="grid grid-cols-2 gap-2 text-xs text-gray-600 mt-3">
                  <div>
                    <span className="text-gray-400">Category: </span>
                    {i.product_category || '—'}
                  </div>
                  <div>
                    <span className="text-gray-400">Score: </span>
                    {i.compliance_score}%
                  </div>
                  <div className="col-span-2">
                    <span className="text-gray-400">Date: </span>
                    {new Date(i.created_at).toLocaleString()}
                  </div>
                </div>

                <div className="flex gap-2 mt-3 pt-3 border-t border-gray-100">
                  <button
                    onClick={() => handleReport(i)}
                    disabled={busy[i.id]}
                    className="flex-1 flex items-center justify-center gap-1.5 py-2 rounded-lg bg-primary-blue text-white text-xs font-medium disabled:opacity-50"
                  >
                    {busy[i.id] ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <FilePlus className="h-3.5 w-3.5" />}
                    Report
                  </button>
                  <button
                    onClick={() => handleDelete(i.id, i.product_name)}
                    className="flex-1 flex items-center justify-center gap-1.5 py-2 rounded-lg border border-red-200 text-red-600 text-xs font-medium hover:bg-red-50"
                  >
                    <Trash2 className="h-3.5 w-3.5" /> Delete
                  </button>
                </div>
              </div>
            ))}
          </div>

          {/* ---------- Desktop: table ---------- */}
          <div className="hidden lg:block card overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="border-b">
                  <th className="text-left py-3 px-4 text-sm text-gray-600">ID</th>
                  <th className="text-left py-3 px-4 text-sm text-gray-600">Product</th>
                  <th className="text-left py-3 px-4 text-sm text-gray-600">Category</th>
                  <th className="text-left py-3 px-4 text-sm text-gray-600">Date</th>
                  <th className="text-left py-3 px-4 text-sm text-gray-600">Status</th>
                  <th className="text-left py-3 px-4 text-sm text-gray-600">Score</th>
                  <th className="text-left py-3 px-4 text-sm text-gray-600">Actions</th>
                </tr>
              </thead>
              <tbody>
                {filtered.map((i) => (
                  <tr key={i.id} className="border-b hover:bg-gray-50">
                    <td className="py-3 px-4 font-mono text-xs">{i.id.slice(0, 8)}…</td>
                    <td className="py-3 px-4">{i.product_name || '—'}</td>
                    <td className="py-3 px-4">{i.product_category || '—'}</td>
                    <td className="py-3 px-4 text-sm text-gray-600">
                      {new Date(i.created_at).toLocaleString()}
                    </td>
                    <td className="py-3 px-4"><StatusPill status={i.overall_status} /></td>
                    <td className="py-3 px-4 text-sm">{i.compliance_score}%</td>
                    <td className="py-3 px-4">
                      <div className="flex items-center gap-2">
                        <button
                          onClick={() => handleReport(i)}
                          disabled={busy[i.id]}
                          className="text-primary-blue hover:text-blue-800 p-1 disabled:opacity-50"
                          title="Generate & Download PDF"
                        >
                          {busy[i.id] ? (
                            <Loader2 className="h-4 w-4 animate-spin" />
                          ) : i.reports?.pdf_path ? (
                            <Download className="h-4 w-4" />
                          ) : (
                            <FilePlus className="h-4 w-4" />
                          )}
                        </button>
                        <button
                          onClick={() => handleDelete(i.id, i.product_name)}
                          className="text-red-600 hover:text-red-800 p-1"
                          title="Delete"
                        >
                          <Trash2 className="h-4 w-4" />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </div>
  );
};

export default InspectionHistory;