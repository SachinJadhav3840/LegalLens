import { useState, useEffect } from 'react';
import {
  Shield, Upload, FileText, BarChart3, Settings, ClipboardList,
} from 'lucide-react';
import NewInspection from './pages/NewInspection';
import InspectionHistory from './pages/InspectionHistory';
import Analytics from './pages/Analytics';
import RuleManagement from './pages/RuleManagement';
import Footer from './components/Footer';
import AnimatedCounter from './components/AnimatedCounter';
import { healthCheck, getDashboardSummary } from './services/api';
import './index.css';

function App() {
  const [apiStatus, setApiStatus] = useState('Checking...');
  const [currentPage, setCurrentPage] = useState('dashboard');
  const [stats, setStats] = useState({ total: 0, compliant: 0, violations: 0, pending: 0 });

  useEffect(() => {
    healthCheck()
      .then(() => setApiStatus('Connected'))
      .catch(() => setApiStatus('Offline'));
  }, []);

  useEffect(() => {
    getDashboardSummary()
      .then((data) =>
        setStats({
          total: data.total || 0,
          compliant: data.compliant || 0,
          violations: data.violations || 0,
          pending: data.pending || 0,
        })
      )
      .catch(() => {});
  }, [currentPage]);

  const goto = (page) => {
    setCurrentPage(page);
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  const renderPage = () => {
    switch (currentPage) {
      case 'new-inspection':
        return <NewInspection onBack={() => goto('dashboard')} />;
      case 'history':
        return <InspectionHistory onBack={() => goto('dashboard')} />;
      case 'analytics':
        return <Analytics onBack={() => goto('dashboard')} />;
      case 'rules':
        return <RuleManagement onBack={() => goto('dashboard')} />;
      default:
        return <Dashboard stats={stats} goto={goto} />;
    }
  };

  return (
    <div className="min-h-screen flex flex-col relative">
      <div className="app-bg" aria-hidden="true" />

      {/* ================= HEADER ================= */}
      <header className="sticky top-0 z-40 backdrop-blur-xl bg-primary-navy/90 border-b border-white/10 shadow-lg">
        <div className="max-w-7xl mx-auto px-3 sm:px-4 py-2.5 sm:py-3 flex items-center justify-between gap-2">
          <button
            onClick={() => goto('dashboard')}
            className="flex items-center gap-2 sm:gap-3 group min-w-0"
          >
            <div className="relative shrink-0">
              <div className="absolute inset-0 rounded-xl bg-gradient-to-br from-primary-blue to-teal blur-md opacity-60 group-hover:opacity-90 transition-opacity" />
              <div className="relative h-9 w-9 sm:h-10 sm:w-10 rounded-xl bg-gradient-to-br from-primary-blue to-teal flex items-center justify-center">
                <Shield className="h-4 w-4 sm:h-5 sm:w-5 text-white animate-float" />
              </div>
            </div>
            <div className="text-left min-w-0">
              <h1 className="text-base sm:text-xl font-bold text-white leading-tight tracking-tight truncate">
                LegalLens
              </h1>
              <p className="text-[9px] sm:text-[10px] uppercase tracking-widest text-teal/90 truncate">
                AI Compliance
              </p>
            </div>
          </button>

          <div className="flex items-center gap-2">
            <div className="flex items-center gap-1.5 px-2 sm:px-3 py-1 sm:py-1.5 rounded-full bg-white/5 border border-white/10 text-[10px] sm:text-xs text-white/80">
              <span
                className={`h-1.5 w-1.5 sm:h-2 sm:w-2 rounded-full ${
                  apiStatus === 'Connected' ? 'bg-green-400 animate-pulse-slow' : 'bg-red-400'
                }`}
              />
              <span className="hidden xs:inline sm:inline">API</span>
              <span className="hidden md:inline">{apiStatus}</span>
            </div>
          </div>
        </div>
      </header>

      {/* ================= MAIN ================= */}
      <main className="flex-1 max-w-7xl mx-auto px-3 sm:px-4 py-4 sm:py-8 w-full">
        <div key={currentPage} className="animate-slide-up">
          {renderPage()}
        </div>
      </main>

      <Footer />
    </div>
  );
}

/* ============================================================
   DASHBOARD
   ============================================================ */
const Dashboard = ({ stats, goto }) => {
  const cards = [
    { label: 'Total Inspections', value: stats.total,      color: 'from-primary-blue to-blue-500', Icon: BarChart3 },
    { label: 'Compliant',         value: stats.compliant,  color: 'from-emerald-500 to-green-400', Icon: ClipboardList },
    { label: 'Violations',        value: stats.violations, color: 'from-red-500 to-rose-400',      Icon: Shield },
    { label: 'Pending Review',    value: stats.pending,    color: 'from-amber-500 to-yellow-400',  Icon: FileText },
  ];

  const features = [
    { key: 'new-inspection', title: 'New Inspection',     desc: 'Upload product images for AI compliance analysis', Icon: Upload,        gradient: 'from-primary-blue to-teal' },
    { key: 'history',        title: 'Inspection History', desc: 'Browse past inspections and their results',       Icon: ClipboardList, gradient: 'from-emerald-500 to-teal' },
    { key: 'analytics',      title: 'Analytics',          desc: 'View violation trends and compliance statistics', Icon: BarChart3,     gradient: 'from-purple-500 to-pink-400' },
    { key: 'rules',          title: 'Rule Management',    desc: 'Configure and version legal metrology rules',     Icon: Settings,      gradient: 'from-amber-500 to-orange-400' },
  ];

  return (
    <>
      <section className="text-center mb-8 sm:mb-14 animate-fade-in px-2">
        <div className="inline-flex items-center gap-2 px-3 sm:px-4 py-1.5 rounded-full bg-white/70 backdrop-blur border border-white shadow-sm mb-4 sm:mb-5">
          <span className="h-1.5 w-1.5 rounded-full bg-teal animate-pulse-slow" />
          <span className="text-[10px] sm:text-xs font-medium text-primary-navy tracking-wide uppercase">
            Legal Metrology Act, 2009
          </span>
        </div>
        <h2 className="text-2xl sm:text-4xl md:text-5xl font-extrabold text-primary-navy tracking-tight leading-tight">
          Legal Metrology{' '}
          <span className="bg-gradient-to-r from-primary-blue to-teal bg-clip-text text-transparent">
            Compliance
          </span>
        </h2>
        <p className="text-sm sm:text-base md:text-lg text-gray-600 max-w-2xl mx-auto mt-3 sm:mt-4 px-2">
          AI-powered automated compliance checking for packaged commodities.
        </p>
      </section>

      <section className="grid grid-cols-2 lg:grid-cols-4 gap-3 sm:gap-5 mb-8 sm:mb-14">
        {cards.map((c, i) => (
          <div
            key={i}
            className="card animate-slide-up relative overflow-hidden group p-4 sm:p-6"
            style={{ animationDelay: `${i * 100}ms` }}
          >
            <div
              className={`absolute -top-10 -right-10 h-20 w-20 sm:h-24 sm:w-24 rounded-full bg-gradient-to-br ${c.color} opacity-10 group-hover:opacity-20 transition-opacity`}
            />
            <div
              className={`h-9 w-9 sm:h-11 sm:w-11 rounded-xl bg-gradient-to-br ${c.color} flex items-center justify-center mb-3 sm:mb-4 shadow-md`}
            >
              <c.Icon className="h-4 w-4 sm:h-5 sm:w-5 text-white" />
            </div>
            <div className="text-2xl sm:text-3xl font-extrabold text-primary-navy tracking-tight">
              <AnimatedCounter value={c.value} />
            </div>
            <div className="text-xs sm:text-sm text-gray-500 mt-1">{c.label}</div>
          </div>
        ))}
      </section>

      <section className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 sm:gap-5">
        {features.map((f, i) => (
          <button
            key={f.key}
            onClick={() => goto(f.key)}
            className="card text-left animate-slide-up group relative overflow-hidden p-4 sm:p-6"
            style={{ animationDelay: `${i * 100}ms` }}
          >
            <div
              className={`absolute inset-x-0 top-0 h-1 bg-gradient-to-r ${f.gradient} scale-x-0 group-hover:scale-x-100 origin-left transition-transform duration-500`}
            />
            <div
              className={`h-11 w-11 sm:h-14 sm:w-14 rounded-2xl bg-gradient-to-br ${f.gradient} flex items-center justify-center mb-3 sm:mb-5 shadow-lg group-hover:scale-110 transition-transform duration-300`}
            >
              <f.Icon className="h-5 w-5 sm:h-6 sm:w-6 text-white" />
            </div>
            <h3 className="text-base sm:text-lg font-bold text-primary-navy mb-1">{f.title}</h3>
            <p className="text-xs sm:text-sm text-gray-500 leading-relaxed">{f.desc}</p>
            <div className="mt-3 text-[11px] sm:text-xs font-semibold text-primary-blue inline-flex items-center gap-1 opacity-0 group-hover:opacity-100 transition-opacity">
              Open →
            </div>
          </button>
        ))}
      </section>
    </>
  );
};

export default App;