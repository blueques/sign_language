import { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { UserPlus, Eye, EyeOff } from 'lucide-react';
import toast from 'react-hot-toast';

export default function RegisterForm() {
  const { register } = useAuth();
  const navigate = useNavigate();

  const [form, setForm] = useState({
    username: '',
    email: '',
    password: '',
    full_name: '',
    language_preference: 'ASL',
    is_deaf: false,
  });
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (form.password.length < 6) {
      toast.error('Password must be at least 6 characters');
      return;
    }
    setLoading(true);
    try {
      await register(form);
      navigate('/login');
    } catch (err) {
      toast.error(err.message || 'Registration failed');
    } finally {
      setLoading(false);
    }
  };

  const update = (field, value) => setForm((f) => ({ ...f, [field]: value }));

  return (
    <div className="min-h-[80vh] flex items-center justify-center px-4 py-8">
      <div className="w-full max-w-md">
        <div className="text-center mb-8">
          <span className="text-5xl mb-4 block">✨</span>
          <h1 className="text-2xl font-bold text-gray-900">Create Account</h1>
          <p className="text-gray-500 mt-2">Join SignBridge and start communicating</p>
        </div>

        <form onSubmit={handleSubmit} className="card space-y-4">
          <div>
            <label className="label">Full Name</label>
            <input type="text" className="input-field" placeholder="John Doe"
              value={form.full_name} onChange={(e) => update('full_name', e.target.value)} />
          </div>

          <div>
            <label className="label">Username *</label>
            <input type="text" className="input-field" placeholder="johndoe" required
              value={form.username} onChange={(e) => update('username', e.target.value)} />
          </div>

          <div>
            <label className="label">Email *</label>
            <input type="email" className="input-field" placeholder="john@example.com" required
              value={form.email} onChange={(e) => update('email', e.target.value)} />
          </div>

          <div>
            <label className="label">Password *</label>
            <div className="relative">
              <input type={showPassword ? 'text' : 'password'} className="input-field pr-10"
                placeholder="Minimum 6 characters" required minLength={6}
                value={form.password} onChange={(e) => update('password', e.target.value)} />
              <button type="button" onClick={() => setShowPassword(!showPassword)}
                className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-400">
                {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
              </button>
            </div>
          </div>

          <div>
            <label className="label">Preferred Sign Language</label>
            <select className="input-field" value={form.language_preference}
              onChange={(e) => update('language_preference', e.target.value)}>
              <option value="ASL">🇺🇸 ASL — American Sign Language</option>
              <option value="KSL">🇰🇪 KSL — Kenyan Sign Language</option>
            </select>
          </div>

          <label className="flex items-center gap-3 cursor-pointer">
            <input type="checkbox" checked={form.is_deaf}
              onChange={(e) => update('is_deaf', e.target.checked)}
              className="w-4 h-4 rounded border-gray-300 text-primary-600 focus:ring-primary-500" />
            <span className="text-sm text-gray-700">I am deaf or hard-of-hearing</span>
          </label>

          <button type="submit" disabled={loading} className="btn-primary w-full flex items-center justify-center gap-2">
            {loading ? (
              <div className="w-5 h-5 border-2 border-white border-t-transparent rounded-full animate-spin" />
            ) : (
              <UserPlus className="w-4 h-4" />
            )}
            {loading ? 'Creating account...' : 'Create Account'}
          </button>

          <p className="text-center text-sm text-gray-500">
            Already have an account?{' '}
            <Link to="/login" className="text-primary-600 font-medium hover:text-primary-700">Sign in</Link>
          </p>
        </form>
      </div>
    </div>
  );
}
