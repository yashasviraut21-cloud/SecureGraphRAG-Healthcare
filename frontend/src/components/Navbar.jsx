import React from 'react';
import { useAuth } from '../context/AuthContext';
import { ShieldCheck, UserCheck, LogOut, Activity, User } from 'lucide-react';

const ROLE_COLORS = {
  ADMINISTRATOR: 'bg-purple-100 text-purple-800 border-purple-200',
  DOCTOR: 'bg-emerald-100 text-emerald-800 border-emerald-200',
  RESEARCHER: 'bg-blue-100 text-blue-800 border-blue-200',
  PATIENT: 'bg-amber-100 text-amber-800 border-amber-200',
};

const DEMO_USERS = [
  { label: 'Admin', username: 'admin', pass: 'admin12345', role: 'ADMINISTRATOR' },
  { label: 'Dr. Smith', username: 'dr_smith', pass: 'doctor12345', role: 'DOCTOR' },
  { label: 'Researcher Lee', username: 'researcher_lee', pass: 'research12345', role: 'RESEARCHER' },
  { label: 'Patient Alice', username: 'patient_alice', pass: 'patient12345', role: 'PATIENT' },
];

export default function Navbar() {
  const { user, logout, quickSwitchUser } = useAuth();

  return (
    <header className="h-16 bg-white border-b border-slate-200 px-6 flex items-center justify-between sticky top-0 z-40 shadow-sm">
      {/* Brand */}
      <div className="flex items-center gap-3">
        <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-healthcare-600 to-teal-500 flex items-center justify-center text-white shadow-md shadow-healthcare-500/20">
          <ShieldCheck className="w-6 h-6" />
        </div>
        <div>
          <div className="flex items-center gap-2">
            <span className="font-bold text-lg text-slate-900 tracking-tight">SecureGraphRAG</span>
            <span className="text-[10px] uppercase font-semibold px-2 py-0.5 rounded-full bg-healthcare-50 text-healthcare-700 border border-healthcare-200">
              Healthcare AI
            </span>
          </div>
          <p className="text-xs text-slate-500 hidden sm:block">Adaptive & Privacy-Preserving Retrieval Framework</p>
        </div>
      </div>

      {/* Quick Role Switcher (Crucial for B.Tech Demonstration & Testing) */}
      <div className="hidden lg:flex items-center gap-1.5 bg-slate-100 p-1 rounded-lg border border-slate-200 text-xs">
        <span className="text-slate-500 px-2 font-medium flex items-center gap-1">
          <UserCheck className="w-3.5 h-3.5" /> Demo Persona:
        </span>
        {DEMO_USERS.map((demo) => (
          <button
            key={demo.username}
            onClick={() => quickSwitchUser(demo.username, demo.pass)}
            className={`px-2.5 py-1 rounded-md font-medium transition-all ${
              user?.username === demo.username
                ? 'bg-white text-healthcare-700 shadow-sm font-semibold'
                : 'text-slate-600 hover:text-slate-900 hover:bg-slate-200/60'
            }`}
          >
            {demo.label}
          </button>
        ))}
      </div>

      {/* User Status & Logout */}
      <div className="flex items-center gap-3">
        {user ? (
          <div className="flex items-center gap-3">
            <div className="text-right hidden sm:block">
              <p className="text-sm font-semibold text-slate-800 leading-none">{user.full_name || user.username}</p>
              <div className="flex items-center gap-1.5 justify-end mt-1">
                <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full border ${ROLE_COLORS[user.role] || 'bg-slate-100 text-slate-800'}`}>
                  {user.role}
                </span>
                <span className="text-[11px] text-slate-400">({user.department})</span>
              </div>
            </div>

            <button
              onClick={logout}
              title="Sign Out"
              className="p-2 text-slate-400 hover:text-rose-600 hover:bg-rose-50 rounded-lg transition-colors border border-transparent hover:border-rose-100"
            >
              <LogOut className="w-5 h-5" />
            </button>
          </div>
        ) : (
          <div className="text-xs text-slate-500">Not authenticated</div>
        )}
      </div>
    </header>
  );
}
