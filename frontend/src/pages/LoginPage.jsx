import React, { useState } from 'react';
import { useAuth } from '../context/AuthContext';
import {
  ShieldCheck,
  Lock,
  User,
  ArrowRight,
  UserCheck,
  AlertCircle
} from 'lucide-react';

const DEMO_PERSONAS = [
  { label: 'Administrator', username: 'admin', pass: 'admin12345', role: 'ADMINISTRATOR', desc: 'Full organizational & policy control' },
  { label: 'Doctor (MD)', username: 'dr_smith', pass: 'doctor12345', role: 'DOCTOR', desc: 'Clinical care with raw patient identifiers' },
  { label: 'Researcher (PhD)', username: 'researcher_lee', pass: 'research12345', role: 'RESEARCHER', desc: 'Cohort research with mandatory PII masking' },
  { label: 'Patient Alice', username: 'patient_alice', pass: 'patient12345', role: 'PATIENT', desc: 'Isolated self-access matching personal MRN' },
];

export default function LoginPage() {
  const { login, register } = useAuth();
  const [isRegister, setIsRegister] = useState(false);
  const [username, setUsername] = useState('researcher_lee');
  const [password, setPassword] = useState('research12345');
  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [role, setRole] = useState('RESEARCHER');
  const [department, setDepartment] = useState('General');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError(null);

    try {
      if (isRegister) {
        await register({
          username,
          password,
          full_name: fullName,
          email,
          role,
          department,
          clearance_level: 'STANDARD'
        });
        await login(username, password);
      } else {
        await login(username, password);
      }
    } catch (err) {
      setError(err.response?.data?.detail || 'Authentication failed. Please check credentials.');
    } finally {
      setLoading(false);
    }
  };

  const handleSelectPersona = (p) => {
    setUsername(p.username);
    setPassword(p.pass);
  };

  return (
    <div className="min-h-screen bg-gradient-to-tr from-slate-900 via-slate-800 to-healthcare-950 flex items-center justify-center p-6">
      <div className="max-w-4xl w-full grid grid-cols-1 lg:grid-cols-2 bg-white rounded-3xl shadow-2xl overflow-hidden border border-slate-700/30">
        {/* Left Side: Brand & Quick Demo Switchers */}
        <div className="p-8 bg-gradient-to-br from-healthcare-700 to-teal-700 text-white flex flex-col justify-between space-y-6">
          <div>
            <div className="flex items-center gap-2.5 mb-3">
              <div className="w-10 h-10 rounded-xl bg-white/20 backdrop-blur-md flex items-center justify-center text-white shadow-inner">
                <ShieldCheck className="w-6 h-6" />
              </div>
              <div>
                <h1 className="text-xl font-bold tracking-tight">SecureGraphRAG</h1>
                <p className="text-xs text-teal-100">Healthcare Knowledge Retrieval</p>
              </div>
            </div>

            <p className="text-xs text-white/90 leading-relaxed mt-4">
              A privacy-preserving healthcare retrieval framework combining knowledge graphs, multi-hop reasoning, and fine-grained attribute-based access control.
            </p>
          </div>

          {/* Quick Demo Personas (One-Click Testing) */}
          <div className="space-y-2.5">
            <span className="text-[11px] font-bold uppercase tracking-wider text-teal-200 flex items-center gap-1.5">
              <UserCheck className="w-3.5 h-3.5" /> 1-Click Evaluation Personas:
            </span>
            <div className="space-y-2">
              {DEMO_PERSONAS.map((p) => (
                <button
                  key={p.username}
                  type="button"
                  onClick={() => handleSelectPersona(p)}
                  className={`w-full text-left p-2.5 rounded-xl border text-xs transition-all ${
                    username === p.username
                      ? 'bg-white text-healthcare-900 border-white font-bold shadow-md'
                      : 'bg-white/10 hover:bg-white/20 border-white/15 text-white'
                  }`}
                >
                  <div className="flex items-center justify-between">
                    <span className="font-semibold">{p.label}</span>
                    <span className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-black/20 text-white/80">
                      {p.role}
                    </span>
                  </div>
                  <p className="text-[10px] text-white/70 mt-0.5">{p.desc}</p>
                </button>
              ))}
            </div>
          </div>

          <p className="text-[10px] text-white/60">Final-Year B.Tech Major Project • Academic Research Prototype</p>
        </div>

        {/* Right Side: Form */}
        <div className="p-8 flex flex-col justify-center space-y-6">
          <div>
            <h2 className="text-xl font-bold text-slate-900">
              {isRegister ? 'Register Healthcare Account' : 'Sign in to SecureGraphRAG'}
            </h2>
            <p className="text-xs text-slate-500 mt-1">
              {isRegister ? 'Create an authorized personnel account' : 'Select a persona on the left or enter credentials'}
            </p>
          </div>

          <form onSubmit={handleSubmit} className="space-y-3.5 text-xs">
            {isRegister && (
              <>
                <div>
                  <label className="block text-slate-700 font-semibold mb-1">Full Name</label>
                  <input
                    type="text"
                    required
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    className="w-full px-3.5 py-2.5 bg-slate-50 border border-slate-200 rounded-xl outline-none font-medium"
                  />
                </div>
                <div>
                  <label className="block text-slate-700 font-semibold mb-1">Email</label>
                  <input
                    type="email"
                    required
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    className="w-full px-3.5 py-2.5 bg-slate-50 border border-slate-200 rounded-xl outline-none font-medium"
                  />
                </div>
              </>
            )}

            <div>
              <label className="block text-slate-700 font-semibold mb-1">Username</label>
              <input
                type="text"
                required
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                className="w-full px-3.5 py-2.5 bg-slate-50 border border-slate-200 rounded-xl outline-none font-medium text-slate-800"
              />
            </div>

            <div>
              <label className="block text-slate-700 font-semibold mb-1">Password</label>
              <input
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="w-full px-3.5 py-2.5 bg-slate-50 border border-slate-200 rounded-xl outline-none font-medium text-slate-800"
              />
            </div>

            {isRegister && (
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-700 font-semibold mb-1">Role</label>
                  <select
                    value={role}
                    onChange={(e) => setRole(e.target.value)}
                    className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-xl font-semibold outline-none"
                  >
                    <option value="RESEARCHER">RESEARCHER</option>
                    <option value="DOCTOR">DOCTOR</option>
                    <option value="PATIENT">PATIENT</option>
                    <option value="ADMINISTRATOR">ADMINISTRATOR</option>
                  </select>
                </div>
                <div>
                  <label className="block text-slate-700 font-semibold mb-1">Department</label>
                  <input
                    type="text"
                    value={department}
                    onChange={(e) => setDepartment(e.target.value)}
                    className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-xl outline-none font-medium"
                  />
                </div>
              </div>
            )}

            {error && (
              <div className="p-2.5 bg-rose-50 border border-rose-200 rounded-xl text-rose-700 flex items-center gap-2">
                <AlertCircle className="w-4 h-4 shrink-0" />
                <span className="text-[11px] font-semibold">{error}</span>
              </div>
            )}

            <button
              type="submit"
              disabled={loading}
              className="w-full py-3 bg-healthcare-600 hover:bg-healthcare-700 text-white rounded-xl font-bold text-xs transition-colors shadow-md shadow-healthcare-600/20 flex items-center justify-center gap-2"
            >
              {loading ? (
                <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin"></div>
              ) : (
                <>
                  <span>{isRegister ? 'Create Account' : 'Authenticate & Enter Platform'}</span>
                  <ArrowRight className="w-4 h-4" />
                </>
              )}
            </button>
          </form>

          <div className="text-center pt-2">
            <button
              type="button"
              onClick={() => setIsRegister(!isRegister)}
              className="text-xs text-healthcare-600 font-semibold hover:underline"
            >
              {isRegister ? 'Already have an account? Sign in' : "Need an account? Register here"}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
