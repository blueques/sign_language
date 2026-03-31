import { useState, useEffect, useRef } from 'react';
import { useLanguage } from '../context/LanguageContext';
import { signAPI } from '../api/sign';
import LoadingSpinner from '../components/common/LoadingSpinner';
import LanguageSelector from '../components/common/LanguageSelector';
// import SignAnimationCanvas from '../components/animation/SignAnimationCanvas'; // Temporarily disabled
import {
  HandMetal, Play, Pause, SkipForward, SkipBack,
  RotateCcw, Zap, Clock, Send,
} from 'lucide-react';
import toast from 'react-hot-toast';

function SignAnimationPlayer({ signs, language, speed = 1 }) {
  const [currentIndex, setCurrentIndex] = useState(0);
  const [isPlaying, setIsPlaying] = useState(true);
  const timerRef = useRef(null);

  const currentSign = signs[currentIndex] || null;
  const progress = signs.length > 0 ? ((currentIndex + 1) / signs.length) * 100 : 0;

  useEffect(() => {
    setCurrentIndex(0);
    setIsPlaying(true);
  }, [signs]);

  useEffect(() => {
    if (isPlaying && signs.length > 0) {
      const duration = (currentSign?.duration_ms || 500) / speed;
      timerRef.current = setTimeout(() => {
        if (currentIndex < signs.length - 1) {
          setCurrentIndex((i) => i + 1);
        } else {
          setIsPlaying(false);
          setCurrentIndex(0);
        }
      }, duration);
    }
    return () => clearTimeout(timerRef.current);
  }, [isPlaying, currentIndex, signs, currentSign, speed]);

  const togglePlay = () => { setIsPlaying(!isPlaying); };
  const next = () => { setIsPlaying(false); setCurrentIndex((i) => Math.min(i + 1, signs.length - 1)); };
  const prev = () => { setIsPlaying(false); setCurrentIndex((i) => Math.max(i - 1, 0)); };
  const restart = () => { setCurrentIndex(0); setIsPlaying(true); };

  if (!signs || signs.length === 0) return null;

  return (
    <div className="space-y-4">
      {/* ===== TEMPORARY PLACEHOLDER ===== */}
      <div className="sign-avatar bg-gray-100 flex items-center justify-center">
        <div className='text-center text-gray-400'>
          <p>3D Avatar Disabled for Debugging</p>
          <p className="text-sm mt-2">If you see this, the issue is with the 3D components.</p>
        </div>
      </div>
      {/* ===== END PLACEHOLDER ===== */}

      <div className="w-full bg-gray-200 rounded-full h-2">
        <div className="h-2 rounded-full bg-primary-600" style={{ width: `${progress}%` }} />
      </div>

      <div className="flex items-center justify-center gap-3">
        <button onClick={prev} className="btn-icon" disabled={currentIndex === 0}><SkipBack className="w-5 h-5" /></button>
        <button onClick={togglePlay} className="w-14 h-14 rounded-full bg-primary-600 text-white flex items-center justify-center">
          {isPlaying ? <Pause className="w-6 h-6" /> : <Play className="w-6 h-6 ml-0.5" />}
        </button>
        <button onClick={next} className="btn-icon" disabled={currentIndex >= signs.length - 1}><SkipForward className="w-5 h-5" /></button>
        <button onClick={restart} className="btn-icon"><RotateCcw className="w-5 h-5" /></button>
      </div>
      
      <div className="text-center text-sm font-medium text-gray-700 h-6">
        {currentSign?.sign ? `Signing: ${currentSign.sign.replace(/_/g, ' ')}` : '...'}
      </div>
    </div>
  );
}

// The rest of the component remains the same
export default function TextToSignPage() {
  const { language } = useLanguage();
  const [text, setText] = useState('Hello');
  const [speed, setSpeed] = useState(1.0);
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    handleConvert();
  }, [language]);

  const handleConvert = async (e) => {
    if (e) e.preventDefault();
    if (!text.trim()) return;
    setLoading(true);
    setResult(null);
    try {
      const data = await signAPI.textToSign(text, language, speed);
      setResult(data);
    } catch (err) {
      toast.error(err.message || 'Conversion failed');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="page-container">
      <div className="max-w-4xl mx-auto">
        <div className="text-center mb-8">
          <div className="w-16 h-16 rounded-2xl bg-gradient-to-br from-purple-500 to-pink-500 flex items-center justify-center mx-auto mb-4"><HandMetal className="w-8 h-8 text-white" /></div>
          <h1 className="page-title">Text to Sign Language</h1>
          <p className="page-subtitle">Type text to see the 3D sign language animation</p>
        </div>
        <div className="grid lg:grid-cols-2 gap-6">
          <div>
            <form onSubmit={handleConvert} className="card">
              <div className="flex items-center justify-between mb-3"><label className="label mb-0">Enter Text</label><LanguageSelector /></div>
              <textarea className="textarea-field h-40" placeholder="Type something..." value={text} onChange={(e) => setText(e.target.value)} />
              <button type="submit" disabled={loading || !text.trim()} className="btn-primary w-full mt-4 flex items-center justify-center gap-2">
                {loading ? <div className="w-5 h-5 border-2 border-white border-t-transparent rounded-full animate-spin" /> : <Send className="w-4 h-4" />}
                {loading ? 'Converting...' : 'Animate'}
              </button>
            </form>
          </div>
          <div>
            {loading && <div className="card h-full flex items-center justify-center"><LoadingSpinner size="lg" text="Generating sign animation..." /></div>}
            {result && result.signs.length > 0 && !loading && <div className="card animate-slide-up"><SignAnimationPlayer signs={result.signs} language={result.language} speed={speed} /></div>}
            {(!result || result.signs.length === 0) && !loading && <div className="card flex flex-col items-center justify-center min-h-[400px] text-gray-400"><HandMetal className="w-16 h-16 mb-4 opacity-30" /><p className="text-lg font-medium">3D Animation will appear here</p></div>}
          </div>
        </div>
      </div>
    </div>
  );
}
