import { useState, useRef } from 'react';
import { ttsAPI } from '../api/tts';
import LoadingSpinner from '../components/common/LoadingSpinner';
import {
  Volume2, Play, Pause, Download, RotateCcw,
  Clock, Send, Square,
} from 'lucide-react';
import toast from 'react-hot-toast';

export default function TextToSpeechPage() {
  const [text, setText] = useState('');
  const [lang, setLang] = useState('en');
  const [speed, setSpeed] = useState(1.0);
  const [voice, setVoice] = useState('default');
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [isPlaying, setIsPlaying] = useState(false);
  const audioRef = useRef(null);

  const handleConvert = async () => {
    if (!text.trim()) {
      toast.error('Please enter some text');
      return;
    }
    setLoading(true);
    setResult(null);
    try {
      const data = await ttsAPI.textToSpeech(text, lang, speed, voice);
      setResult(data);
      toast.success('Audio generated!');
    } catch (err) {
      toast.error(err.message || 'Text-to-speech failed');
    } finally {
      setLoading(false);
    }
  };

  const togglePlay = () => {
    if (!audioRef.current) return;
    if (isPlaying) {
      audioRef.current.pause();
      setIsPlaying(false);
    } else {
      audioRef.current.play();
      setIsPlaying(true);
    }
  };

  const stopAudio = () => {
    if (audioRef.current) {
      audioRef.current.pause();
      audioRef.current.currentTime = 0;
      setIsPlaying(false);
    }
  };

  const downloadAudio = () => {
    if (result?.audio_url) {
      const url = ttsAPI.getAudioUrl(result.audio_url);
      const a = document.createElement('a');
      a.href = url;
      a.download = 'speech.mp3';
      a.click();
    }
  };

  const reset = () => {
    setResult(null);
    stopAudio();
  };

  const languages = [
    { code: 'en', label: '🇺🇸 English' },
    { code: 'sw', label: '🇰🇪 Swahili' },
    { code: 'fr', label: '🇫🇷 French' },
    { code: 'es', label: '🇪🇸 Spanish' },
    { code: 'de', label: '🇩🇪 German' },
  ];

  return (
    <div className="page-container">
      <div className="max-w-3xl mx-auto">
        {/* Header */}
        <div className="text-center mb-8">
          <div className="w-16 h-16 rounded-2xl bg-gradient-to-br from-green-500 to-emerald-500 flex items-center justify-center mx-auto mb-4">
            <Volume2 className="w-8 h-8 text-white" />
          </div>
          <h1 className="page-title">Text to Speech</h1>
          <p className="page-subtitle">
            Convert written text to natural-sounding speech
          </p>
        </div>

        {/* Input */}
        <div className="card mb-6">
          <label className="label">Enter Text</label>
          <textarea
            className="textarea-field h-36"
            placeholder="Type or paste text to convert to speech..."
            value={text}
            onChange={(e) => setText(e.target.value)}
            maxLength={5000}
          />
          <div className="text-right text-xs text-gray-400 mt-1">{text.length}/5000</div>

          {/* Options */}
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 mt-4">
            <div>
              <label className="label">Language</label>
              <select className="input-field" value={lang} onChange={(e) => setLang(e.target.value)}>
                {languages.map((l) => (
                  <option key={l.code} value={l.code}>{l.label}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="label">Speed ({speed}x)</label>
              <input type="range" min="0.5" max="2" step="0.1"
                value={speed} onChange={(e) => setSpeed(parseFloat(e.target.value))}
                className="w-full h-2 mt-3 accent-primary-600" />
            </div>
            <div>
              <label className="label">Voice</label>
              <select className="input-field" value={voice} onChange={(e) => setVoice(e.target.value)}>
                <option value="default">Default</option>
                <option value="male">Male</option>
                <option value="female">Female</option>
              </select>
            </div>
          </div>

          <button
            onClick={handleConvert}
            disabled={loading || !text.trim()}
            className="btn-primary w-full mt-6 flex items-center justify-center gap-2"
          >
            {loading ? (
              <div className="w-5 h-5 border-2 border-white border-t-transparent rounded-full animate-spin" />
            ) : (
              <Send className="w-4 h-4" />
            )}
            {loading ? 'Generating...' : 'Generate Speech'}
          </button>
        </div>

        {/* Loading */}
        {loading && (
          <div className="card">
            <LoadingSpinner size="lg" text="Generating speech audio..." />
          </div>
        )}

        {/* Result */}
        {result && !loading && (
          <div className="card animate-slide-up">
            <h3 className="section-title">Generated Audio</h3>

            {/* Audio Player */}
            <div className="bg-gradient-to-br from-green-50 to-emerald-50 rounded-2xl p-8 text-center border border-green-200">
              <audio
                ref={audioRef}
                src={ttsAPI.getAudioUrl(result.audio_url)}
                onEnded={() => setIsPlaying(false)}
                onPlay={() => setIsPlaying(true)}
                onPause={() => setIsPlaying(false)}
              />

              <div className="flex items-center justify-center gap-4 mb-4">
                <button onClick={togglePlay}
                  className="w-16 h-16 rounded-full bg-green-600 hover:bg-green-700 text-white flex items-center justify-center transition-all hover:scale-105">
                  {isPlaying ? <Pause className="w-7 h-7" /> : <Play className="w-7 h-7 ml-1" />}
                </button>
                <button onClick={stopAudio} className="btn-icon bg-white shadow-sm">
                  <Square className="w-5 h-5 text-gray-600" />
                </button>
              </div>

              {/* Native audio controls */}
              <audio
                controls
                src={ttsAPI.getAudioUrl(result.audio_url)}
                className="w-full mt-3"
              />
            </div>

            {/* Actions */}
            <div className="flex items-center justify-center gap-3 mt-4">
              <button onClick={downloadAudio} className="btn-secondary flex items-center gap-2">
                <Download className="w-4 h-4" /> Download
              </button>
              <button onClick={reset} className="btn-secondary flex items-center gap-2">
                <RotateCcw className="w-4 h-4" /> New
              </button>
            </div>

            {/* Metrics */}
            <div className="grid grid-cols-2 gap-4 mt-6">
              <div className="bg-gray-50 rounded-lg p-3 text-center">
                <Clock className="w-4 h-4 mx-auto mb-1 text-blue-500" />
                <p className="text-sm font-bold">{result.duration_seconds?.toFixed(1)}s</p>
                <p className="text-xs text-gray-500">Audio Duration</p>
              </div>
              <div className="bg-gray-50 rounded-lg p-3 text-center">
                <Clock className="w-4 h-4 mx-auto mb-1 text-green-500" />
                <p className="text-sm font-bold">{result.processing_time_ms?.toFixed(0)}ms</p>
                <p className="text-xs text-gray-500">Processing</p>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
