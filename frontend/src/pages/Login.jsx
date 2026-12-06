import { useState } from 'react';
import { Shield, LogIn, Mail, Lock, Loader2, AlertCircle } from 'lucide-react';
import { useAuth } from '../context/AuthContext';

const Login = ({ onBack, onSuccess }) => {
  const { login } = useAuth();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  const handleLogin = async (e) => {
    e.preventDefault();
    setError('');
    if (!email || !password) {
      setError('Please enter email and password');
      return;
    }
    setBusy(true);
    try {
      const u = await login(email, password);
      if (onSuccess) onSuccess(u);
    } catch (err) {
      setError(err.response?.data?.detail || 'Login failed');
    } finally {
      setBusy(false);
    }
  };

  const fillDemo = (role) => {
    const demo = {
      ADMIN:     'admin@legallens.gov.in',
      OFFICER:   'officer@legallens.gov.in',
      INSPECTOR: 'inspector@legallens.gov.in',
      ANALYST:   'analyst@legallens.gov.in',
    };
    setEmail(demo[role]);
    setPassword(role.toLowerCase() + '123');
  };

  return (
    <div className="min-h-[70vh] flex items-center justify-center">
      <div className="w-full max-w-md">
        <div className="card">
          <div className="text-center mb-6">
            <div className="flex items-center justify-center mb-4">
              <div className="h-14 w-14 rounded-2xl bg-gradient-to-br from-primary-blue to-teal flex items-center justify-center shadow-lg">
                <Shield className="h-7 w-7 text-white" />
              </div>
            </div>
            <h2 className="text-2xl font-bold text-primary-navy">Sign In</h2>
            <p className="text-gray-600 text-sm mt-1">
              Access the LegalLens compliance platform
            </p>
          </div>

          <form onSubmit={handleLogin} className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Email</label>
              <div className="relative">
                <Mail className="absolute left-3 top-3 h-4 w-4 text-gray-400" />
                <input type="email" className="input-field pl-10"
                  placeholder="officer@legallens.gov.in"
                  value={email} onChange={(e) => setEmail(e.target.value)} autoComplete="username" />
              </div>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Password</label>
              <div className="relative">
                <Lock className="absolute left-3 top-3 h-4 w-4 text-gray-400" />
                <input type="password" className="input-field pl-10"
                  placeholder="••••••••"
                  value={password} onChange={(e) => setPassword(e.target.value)} autoComplete="current-password" />
              </div>
            </div>

            {error && (
              <div className="p-2 bg-red-50 border border-red-200 rounded text-sm text-red-600 flex items-center gap-2">
                <AlertCircle className="h-4 w-4" /> {error}
              </div>
            )}

            <button type="submit" disabled={busy}
              className="btn-primary w-full flex items-center justify-center">
              {busy ? <><Loader2 className="h-4 w-4 mr-2 animate-spin" />Signing in...</>
                    : <><LogIn className="h-4 w-4 mr-2" />Sign In</>}
            </button>
          </form>

          {/* Demo accounts */}
          <div className="mt-6 pt-5 border-t border-gray-100">
            <p className="text-xs text-gray-500 mb-2 text-center">Demo accounts — click to fill</p>
            <div className="grid grid-cols-2 gap-2">
              {['ADMIN', 'OFFICER', 'INSPECTOR', 'ANALYST'].map((r) => (
                <button key={r} type="button" onClick={() => fillDemo(r)}
                  className="text-xs px-2 py-1.5 rounded-lg border border-gray-200 hover:bg-gray-50 transition-colors">
                  {r}
                </button>
              ))}
            </div>
          </div>

          <button type="button" onClick={onBack}
            className="w-full text-sm text-gray-500 hover:text-primary-blue mt-4">
            ← Back to Dashboard
          </button>
        </div>
      </div>
    </div>
  );
};

export default Login;