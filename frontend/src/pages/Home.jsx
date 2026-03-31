import { Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import {
  Mic, HandMetal, Video, Volume2, Users, History,
  ArrowRight, Zap, Globe, Shield, Sparkles,
} from 'lucide-react';

const features = [
  {
    icon: Mic, title: 'Speech → Text', path: '/speech-to-text',
    desc: 'Convert spoken words to text in real-time using AI speech recognition',
    color: 'from-blue-500 to-cyan-500',
  },
  {
    icon: HandMetal, title: 'Text → Sign Language', path: '/text-to-sign',
    desc: 'Transform text into ASL or KSL sign language animations',
    color: 'from-purple-500 to-pink-500',
  },
  {
    icon: Video, title: 'Sign → Text', path: '/sign-to-text',
    desc: 'Record sign language video and get instant text translation',
    color: 'from-orange-500 to-red-500',
  },
  {
    icon: Volume2, title: 'Text → Speech', path: '/text-to-speech',
    desc: 'Convert written text to natural-sounding speech audio',
    color: 'from-green-500 to-emerald-500',
  },
  {
    icon: Users, title: 'Live Collaboration', path: '/live',
    desc: 'Join real-time meetings with automatic translation between modalities',
    color: 'from-indigo-500 to-violet-500',
  },
  {
    icon: History, title: 'Translation History', path: '/history',
    desc: 'View past translations and track your communication patterns',
    color: 'from-amber-500 to-orange-500',
  },
];

const stats = [
  { icon: Zap, label: 'Real-time', value: 'Processing' },
  { icon: Globe, label: 'Languages', value: 'ASL & KSL' },
  { icon: Shield, label: 'CNN + LSTM', value: 'AI Models' },
  { icon: Sparkles, label: 'MediaPipe', value: 'Landmarks' },
];

export default function Home() {
  const { isAuthenticated } = useAuth();

  return (
    <div>
      {/* Hero */}
      <section className="relative overflow-hidden bg-gradient-to-br from-primary-600 via-primary-700 to-indigo-800 text-white">
        <div className="absolute inset-0 opacity-10">
          <div className="absolute top-20 left-10 text-8xl animate-bounce-slow">🤟</div>
          <div className="absolute top-40 right-20 text-6xl animate-pulse-slow">👋</div>
          <div className="absolute bottom-20 left-1/3 text-7xl animate-bounce-slow" style={{animationDelay:'1s'}}>✋</div>
        </div>

        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-20 sm:py-28 relative z-10">
          <div className="text-center max-w-3xl mx-auto">
            <h1 className="text-4xl sm:text-5xl lg:text-6xl font-extrabold tracking-tight mb-6 animate-fade-in">
              Breaking Communication
              <span className="block text-cyan-300">Barriers with AI</span>
            </h1>
            <p className="text-lg sm:text-xl text-blue-100 mb-10 animate-fade-in">
              Real-time conversion between speech, text, and sign language.
              Powered by CNN, LSTM, and NLP — supporting ASL and KSL.
            </p>
            <div className="flex flex-col sm:flex-row items-center justify-center gap-4 animate-slide-up">
              {isAuthenticated ? (
                <Link to="/text-to-sign" className="bg-white text-primary-700 px-8 py-3.5 rounded-xl font-semibold text-lg hover:bg-blue-50 transition-all shadow-lg hover:shadow-xl flex items-center gap-2">
                  Start Translating <ArrowRight className="w-5 h-5" />
                </Link>
              ) : (
                <>
                  <Link to="/register" className="bg-white text-primary-700 px-8 py-3.5 rounded-xl font-semibold text-lg hover:bg-blue-50 transition-all shadow-lg hover:shadow-xl flex items-center gap-2">
                    Get Started Free <ArrowRight className="w-5 h-5" />
                  </Link>
                  <Link to="/text-to-sign" className="border-2 border-white/40 text-white px-8 py-3.5 rounded-xl font-semibold text-lg hover:bg-white/10 transition-all">
                    Try Demo
                  </Link>
                </>
              )}
            </div>
          </div>
        </div>

        <div className="absolute bottom-0 inset-x-0 h-16 bg-gradient-to-t from-gray-50 to-transparent" />
      </section>

      {/* Stats */}
      <section className="max-w-5xl mx-auto px-4 -mt-8 relative z-20">
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          {stats.map(({ icon: Icon, label, value }) => (
            <div key={label} className="card text-center py-5">
              <Icon className="w-6 h-6 mx-auto mb-2 text-primary-600" />
              <div className="text-lg font-bold text-gray-900">{value}</div>
              <div className="text-xs text-gray-500">{label}</div>
            </div>
          ))}
        </div>
      </section>

      {/* Features */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-20">
        <div className="text-center mb-14">
          <h2 className="text-3xl font-bold text-gray-900 mb-4">
            Everything You Need to Communicate
          </h2>
          <p className="text-gray-500 max-w-2xl mx-auto">
            Six powerful tools to bridge the gap between spoken language, written text,
            and sign language — all powered by cutting-edge AI.
          </p>
        </div>

        <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
          {features.map(({ icon: Icon, title, desc, path, color }) => (
            <Link
              key={path}
              to={path}
              className="card group hover:scale-[1.02] hover:shadow-lg transition-all duration-300"
            >
              <div className={`w-12 h-12 rounded-xl bg-gradient-to-br ${color} flex items-center justify-center mb-4 group-hover:scale-110 transition-transform`}>
                <Icon className="w-6 h-6 text-white" />
              </div>
              <h3 className="text-lg font-semibold text-gray-900 mb-2 group-hover:text-primary-600 transition-colors">
                {title}
              </h3>
              <p className="text-sm text-gray-500">{desc}</p>
              <div className="mt-4 flex items-center gap-1 text-sm text-primary-600 font-medium opacity-0 group-hover:opacity-100 transition-opacity">
                Try now <ArrowRight className="w-4 h-4" />
              </div>
            </Link>
          ))}
        </div>
      </section>
    </div>
  );
}
