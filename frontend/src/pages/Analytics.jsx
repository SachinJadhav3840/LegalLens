import { useEffect, useState } from 'react';
import { ArrowLeft, BarChart3, TrendingUp, AlertTriangle, CheckCircle, Loader2 } from 'lucide-react';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, PieChart, Pie, Cell, Legend } from 'recharts';
import { getDashboardSummary } from '../services/api';

const COLORS = ['#1565C0', '#00A6A6', '#F59E0B', '#DC2626', '#7C3AED', '#059669'];

const Analytics = ({ onBack }) => {
  const [summary, setSummary] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getDashboardSummary()
      .then((data) => setSummary(data))
      .catch(() => setSummary(null))
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return (
      <div className="max-w-7xl mx-auto">
        <div className="flex items-center mb-4 sm:mb-6">
          <button onClick={onBack}
            className="mr-3 sm:mr-4 h-9 w-9 sm:h-10 sm:w-10 rounded-xl bg-white/70 backdrop-blur border border-white shadow-sm flex items-center justify-center">
            <ArrowLeft className="h-4 w-4 sm:h-5 sm:w-5 text-primary-navy" />
          </button>
          <h2 className="text-lg sm:text-2xl font-bold text-primary-navy">Analytics Dashboard</h2>
        </div>
        <div className="card text-center py-16">
          <Loader2 className="h-10 w-10 mx-auto animate-spin text-primary-blue" />
          <p className="text-gray-600 mt-3 text-sm">Loading analytics...</p>
        </div>
      </div>
    );
  }

  const hasData = summary && summary.total > 0;

  const violationData = hasData
    ? Object.entries(summary.violations_by_type || {}).map(([name, count]) => ({ name, count }))
    : [];

  const categoryData = hasData
    ? Object.entries(summary.by_category || {}).map(([name, value], i) => ({
        name, value, color: COLORS[i % COLORS.length],
      }))
    : [];

  const cards = [
    { label: 'Total Inspections', value: summary?.total ?? 0, icon: BarChart3, color: 'text-primary-blue', bg: 'bg-blue-100' },
    { label: 'Compliance Rate', value: `${summary?.compliance_rate ?? 0}%`, icon: CheckCircle, color: 'text-success', bg: 'bg-green-100' },
    { label: 'Total Violations', value: summary?.violations ?? 0, icon: AlertTriangle, color: 'text-danger', bg: 'bg-red-100' },
    { label: 'Pending Reviews', value: summary?.pending ?? 0, icon: TrendingUp, color: 'text-purple-600', bg: 'bg-purple-100' },
  ];

  return (
    <div className="max-w-7xl mx-auto">
      <div className="flex items-center mb-4 sm:mb-6">
        <button onClick={onBack}
          className="mr-3 sm:mr-4 h-9 w-9 sm:h-10 sm:w-10 rounded-xl bg-white/70 backdrop-blur border border-white shadow-sm flex items-center justify-center hover:-translate-x-0.5 hover:shadow-md transition-all">
          <ArrowLeft className="h-4 w-4 sm:h-5 sm:w-5 text-primary-navy" />
        </button>
        <h2 className="text-lg sm:text-2xl font-bold text-primary-navy">Analytics Dashboard</h2>
      </div>

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3 sm:gap-5 mb-6 sm:mb-8">
        {cards.map((s, i) => (
          <div key={i} className="card p-4 sm:p-6">
            <div className={`h-10 w-10 sm:h-12 sm:w-12 ${s.bg} rounded-lg flex items-center justify-center mb-3`}>
              <s.icon className={`h-5 w-5 sm:h-6 sm:w-6 ${s.color}`} />
            </div>
            <div className="text-xl sm:text-3xl font-bold text-primary-navy">{s.value}</div>
            <div className="text-gray-600 text-xs sm:text-sm">{s.label}</div>
          </div>
        ))}
      </div>

      {!hasData ? (
        <div className="card text-center py-12 sm:py-16 px-4">
          <BarChart3 className="h-12 w-12 sm:h-16 sm:w-16 mx-auto text-gray-300 mb-4" />
          <h3 className="text-base sm:text-lg font-semibold text-gray-600 mb-2">No Analytics Data Yet</h3>
          <p className="text-sm text-gray-500">
            Upload a product image in "New Inspection" to start generating analytics.
          </p>
        </div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4 sm:gap-6">
          <div className="card p-4 sm:p-6">
            <h3 className="text-base sm:text-lg font-semibold text-primary-navy mb-4">Violations by Type</h3>
            {violationData.length === 0 ? (
              <p className="text-center text-gray-500 py-12 text-sm">No violations recorded yet.</p>
            ) : (
              <div className="w-full" style={{ height: 280 }}>
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={violationData} margin={{ bottom: 40, left: -10 }}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="name" angle={-25} textAnchor="end" height={70} fontSize={10} interval={0} />
                    <YAxis fontSize={11} />
                    <Tooltip />
                    <Bar dataKey="count" fill="#1565C0" radius={[6, 6, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            )}
          </div>

          <div className="card p-4 sm:p-6">
            <h3 className="text-base sm:text-lg font-semibold text-primary-navy mb-4">By Product Category</h3>
            {categoryData.length === 0 ? (
              <p className="text-center text-gray-500 py-12 text-sm">No categories recorded yet.</p>
            ) : (
              <div className="w-full" style={{ height: 280 }}>
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie data={categoryData} dataKey="value" nameKey="name" cx="50%" cy="50%" outerRadius={90} label={{ fontSize: 11 }}>
                      {categoryData.map((entry, index) => (
                        <Cell key={index} fill={entry.color} />
                      ))}
                    </Pie>
                    <Tooltip />
                    <Legend wrapperStyle={{ fontSize: 11 }} />
                  </PieChart>
                </ResponsiveContainer>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
};

export default Analytics;