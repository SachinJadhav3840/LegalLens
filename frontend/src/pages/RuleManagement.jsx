import { useEffect, useState } from 'react';
import { ArrowLeft, Settings, Plus, Trash2, X, Loader2, AlertCircle } from 'lucide-react';
import { listRules, createRule, deleteRule } from '../services/api';

const EMPTY_RULE = {
  rule_id: '',
  rule_name: '',
  field: '',
  legal_reference: '',
  severity: 'MEDIUM',
  category: 'mandatory',
  required: true,
  validation: { type: 'presence' },
  also_accepts: '',
  effective_from: '',
};

const RuleManagement = ({ onBack }) => {
  const [rules, setRules] = useState([]);
  const [version, setVersion] = useState('');
  const [loading, setLoading] = useState(true);
  const [showModal, setShowModal] = useState(false);
  const [form, setForm] = useState(EMPTY_RULE);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');

  const load = () => {
    setLoading(true);
    listRules()
      .then((data) => {
        setRules(data.rules || []);
        setVersion(data.version || '');
      })
      .catch(() => setRules([]))
      .finally(() => setLoading(false));
  };

  useEffect(() => { load(); }, []);

  const handleAdd = () => {
    setForm(EMPTY_RULE);
    setError('');
    setShowModal(true);
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    if (!form.rule_id || !form.rule_name || !form.field || !form.legal_reference) {
      setError('Rule ID, Rule Name, Field, and Legal Reference are required');
      return;
    }
    setSaving(true);
    try {
      const payload = {
        rule_id: form.rule_id.trim(),
        rule_name: form.rule_name.trim(),
        field: form.field.trim(),
        legal_reference: form.legal_reference.trim(),
        severity: form.severity,
        category: form.category,
        required: form.required,
        validation: form.validation,
      };
      if (form.also_accepts && form.also_accepts.trim()) {
        payload.also_accepts = form.also_accepts.split(',').map((s) => s.trim()).filter(Boolean);
      }
      if (form.effective_from && form.effective_from.trim()) {
        payload.effective_from = form.effective_from.trim();
      }
      await createRule(payload);
      setShowModal(false);
      load();
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to add rule');
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async (ruleId) => {
    if (!window.confirm(`Delete rule "${ruleId}"?`)) return;
    try {
      await deleteRule(ruleId);
      load();
    } catch (err) {
      alert(err.response?.data?.detail || 'Delete failed');
    }
  };

  const getSeverityColor = (s) => {
    if (s === 'HIGH') return 'bg-red-100 text-red-700';
    if (s === 'MEDIUM') return 'bg-yellow-100 text-yellow-700';
    return 'bg-blue-100 text-blue-700';
  };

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
          <h2 className="text-lg sm:text-2xl font-bold text-primary-navy">Rule Management</h2>
        </div>
        <button onClick={handleAdd} className="btn-primary flex items-center text-xs sm:text-sm">
          <Plus className="h-3.5 w-3.5 sm:h-4 sm:w-4 mr-1.5" /> Add Rule
        </button>
      </div>

      <div className="card mb-4 sm:mb-6 p-3 sm:p-6">
        <div className="flex items-center text-xs sm:text-sm text-gray-600">
          <Settings className="h-3.5 w-3.5 sm:h-4 sm:w-4 mr-2 shrink-0" />
          <span>Legal rules are versioned. Current version: <strong>{version || '—'}</strong></span>
        </div>
      </div>

      {loading ? (
        <div className="card text-center py-12">
          <Loader2 className="h-8 w-8 sm:h-10 sm:w-10 mx-auto animate-spin text-primary-blue" />
          <p className="text-gray-600 mt-3 text-sm">Loading rules...</p>
        </div>
      ) : rules.length === 0 ? (
        <div className="card text-center py-12 sm:py-16">
          <Settings className="h-12 w-12 sm:h-16 sm:w-16 mx-auto text-gray-300 mb-4" />
          <h3 className="text-base sm:text-lg font-semibold text-gray-600 mb-2">No Rules Yet</h3>
          <button onClick={handleAdd} className="btn-primary mt-4 text-sm">Add Rule</button>
        </div>
      ) : (
        <>
          {/* Mobile card list */}
          <div className="lg:hidden space-y-3">
            {rules.map((rule) => (
              <div key={rule.rule_id} className="card p-4">
                <div className="flex items-start justify-between gap-2 mb-2">
                  <div className="min-w-0">
                    <p className="font-semibold text-primary-navy text-sm">{rule.rule_name}</p>
                    <p className="text-[10px] text-gray-400 font-mono truncate">{rule.rule_id}</p>
                  </div>
                  <span className={`shrink-0 px-2 py-0.5 rounded-full text-[10px] font-medium ${getSeverityColor(rule.severity)}`}>
                    {rule.severity}
                  </span>
                </div>
                <div className="grid grid-cols-2 gap-2 text-[11px] text-gray-600 mt-2">
                  <div><span className="text-gray-400">Category: </span>{rule.category}</div>
                  <div><span className="text-gray-400">Legal: </span>{rule.legal_reference}</div>
                </div>
                <button
                  onClick={() => handleDelete(rule.rule_id)}
                  className="mt-3 w-full flex items-center justify-center gap-1.5 py-2 rounded-lg border border-red-200 text-red-600 text-xs font-medium hover:bg-red-50"
                >
                  <Trash2 className="h-3.5 w-3.5" /> Delete Rule
                </button>
              </div>
            ))}
          </div>

          {/* Desktop table */}
          <div className="hidden lg:block card overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="border-b">
                  <th className="text-left py-3 px-4 text-sm text-gray-600">Rule ID</th>
                  <th className="text-left py-3 px-4 text-sm text-gray-600">Name</th>
                  <th className="text-left py-3 px-4 text-sm text-gray-600">Category</th>
                  <th className="text-left py-3 px-4 text-sm text-gray-600">Legal Reference</th>
                  <th className="text-left py-3 px-4 text-sm text-gray-600">Severity</th>
                  <th className="text-left py-3 px-4 text-sm text-gray-600">Actions</th>
                </tr>
              </thead>
              <tbody>
                {rules.map((rule) => (
                  <tr key={rule.rule_id} className="border-b hover:bg-gray-50">
                    <td className="py-3 px-4 font-mono text-sm">{rule.rule_id}</td>
                    <td className="py-3 px-4">{rule.rule_name}</td>
                    <td className="py-3 px-4 text-sm">{rule.category}</td>
                    <td className="py-3 px-4 text-sm text-gray-600">{rule.legal_reference}</td>
                    <td className="py-3 px-4">
                      <span className={`px-2 py-1 rounded-full text-xs font-medium ${getSeverityColor(rule.severity)}`}>
                        {rule.severity}
                      </span>
                    </td>
                    <td className="py-3 px-4">
                      <button onClick={() => handleDelete(rule.rule_id)}
                        className="text-red-600 hover:text-red-800 p-1" title="Delete rule">
                        <Trash2 className="h-4 w-4" />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}

      {/* ---------- Add Rule Modal ---------- */}
      {showModal && (
        <div className="fixed inset-0 bg-black/50 flex items-end sm:items-center justify-center z-50 p-0 sm:p-4">
          <div className="bg-white rounded-t-2xl sm:rounded-2xl shadow-xl w-full sm:max-w-2xl max-h-[92vh] overflow-y-auto">
            <div className="flex items-center justify-between p-4 border-b sticky top-0 bg-white z-10">
              <h3 className="text-base sm:text-lg font-semibold text-primary-navy">Add New Rule</h3>
              <button onClick={() => setShowModal(false)} className="p-1 hover:bg-gray-100 rounded">
                <X className="h-5 w-5" />
              </button>
            </div>

            <form onSubmit={handleSubmit} className="p-4 sm:p-6 space-y-4">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 sm:gap-4">
                <div>
                  <label className="block text-xs sm:text-sm font-medium text-gray-700 mb-1">Rule ID *</label>
                  <input className="input-field text-sm" placeholder="LMPC-MRP-002"
                    value={form.rule_id}
                    onChange={(e) => setForm({ ...form, rule_id: e.target.value })} />
                </div>
                <div>
                  <label className="block text-xs sm:text-sm font-medium text-gray-700 mb-1">Rule Name *</label>
                  <input className="input-field text-sm" placeholder="MRP Declaration Check"
                    value={form.rule_name}
                    onChange={(e) => setForm({ ...form, rule_name: e.target.value })} />
                </div>
                <div>
                  <label className="block text-xs sm:text-sm font-medium text-gray-700 mb-1">Field *</label>
                  <input className="input-field text-sm" placeholder="mrp"
                    value={form.field}
                    onChange={(e) => setForm({ ...form, field: e.target.value })} />
                </div>
                <div>
                  <label className="block text-xs sm:text-sm font-medium text-gray-700 mb-1">Legal Reference *</label>
                  <input className="input-field text-sm" placeholder="Rule 6(1)(e)"
                    value={form.legal_reference}
                    onChange={(e) => setForm({ ...form, legal_reference: e.target.value })} />
                </div>
                <div>
                  <label className="block text-xs sm:text-sm font-medium text-gray-700 mb-1">Severity</label>
                  <select className="input-field text-sm" value={form.severity}
                    onChange={(e) => setForm({ ...form, severity: e.target.value })}>
                    <option>HIGH</option>
                    <option>MEDIUM</option>
                    <option>LOW</option>
                  </select>
                </div>
                <div>
                  <label className="block text-xs sm:text-sm font-medium text-gray-700 mb-1">Category</label>
                  <select className="input-field text-sm" value={form.category}
                    onChange={(e) => setForm({ ...form, category: e.target.value })}>
                    <option value="mandatory">mandatory</option>
                    <option value="conditional">conditional</option>
                    <option value="format">format</option>
                    <option value="ecommerce_only">ecommerce_only</option>
                  </select>
                </div>
                <div>
                  <label className="block text-xs sm:text-sm font-medium text-gray-700 mb-1">Validation Type</label>
                  <select className="input-field text-sm" value={form.validation.type}
                    onChange={(e) => setForm({ ...form, validation: { type: e.target.value } })}>
                    <option value="presence">presence</option>
                    <option value="quantity_format">quantity_format</option>
                    <option value="mrp_with_tax_statement">mrp_with_tax_statement</option>
                    <option value="consumer_care_contact">consumer_care_contact</option>
                    <option value="usp_format">usp_format</option>
                    <option value="font_size_review">font_size_review</option>
                  </select>
                </div>
                <div>
                  <label className="block text-xs sm:text-sm font-medium text-gray-700 mb-1">Required?</label>
                  <select className="input-field text-sm" value={form.required ? 'yes' : 'no'}
                    onChange={(e) => setForm({ ...form, required: e.target.value === 'yes' })}>
                    <option value="yes">Yes</option>
                    <option value="no">No</option>
                  </select>
                </div>
                <div className="sm:col-span-2">
                  <label className="block text-xs sm:text-sm font-medium text-gray-700 mb-1">
                    Also Accepts (comma-separated fields, optional)
                  </label>
                  <input className="input-field text-sm" placeholder="packer, importer"
                    value={form.also_accepts}
                    onChange={(e) => setForm({ ...form, also_accepts: e.target.value })} />
                </div>
                <div className="sm:col-span-2">
                  <label className="block text-xs sm:text-sm font-medium text-gray-700 mb-1">
                    Effective From (YYYY-MM-DD, optional)
                  </label>
                  <input className="input-field text-sm" placeholder="2026-07-01"
                    value={form.effective_from}
                    onChange={(e) => setForm({ ...form, effective_from: e.target.value })} />
                </div>
              </div>

              {error && (
                <div className="p-3 bg-red-50 border border-red-200 rounded-lg text-xs sm:text-sm text-red-700 flex items-center gap-2">
                  <AlertCircle className="h-4 w-4 shrink-0" /> {error}
                </div>
              )}

              <div className="flex justify-end gap-3 pt-4 border-t sticky bottom-0 bg-white">
                <button type="button" onClick={() => setShowModal(false)}
                  className="px-4 py-2 border border-gray-300 rounded-lg hover:bg-gray-50 text-sm">
                  Cancel
                </button>
                <button type="submit" disabled={saving} className="btn-primary flex items-center text-sm">
                  {saving ? <><Loader2 className="h-4 w-4 mr-2 animate-spin" />Saving...</> : 'Add Rule'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};

export default RuleManagement;