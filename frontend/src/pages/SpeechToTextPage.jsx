import { useState } from 'react';
import { useLanguage } from '../context/LanguageContext';
import { speechAPI } from '../api/speech';
import { useAudioRecorder } from '../hooks/useAudioRecorder';
import FileUpload from '../components/common/FileUpload';
import ConfidenceMeter from '../components/common/ConfidenceMeter';
import LoadingSpinner from '../components/common/LoadingSpinner';
import LanguageSelector from '../components/common/LanguageSelector';
import StatusBadge from '../components/common/StatusBadge';
import {
  Mic, MicOff, Upload, Copy, Check,
  Clock, Cpu, Volume2, RotateCcw, FileAudio,
} from 'lucide-react';
import toast from 'react-hot-toast';

export default function SpeechToTextPage() {
  const { language } = useLanguage();
  const recorder = useAudioRecorder();

  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [copied, setCopied] = useState(false);
  const [mode, setMode] = useState('record'); // 'record' | 'upload'

  const handleRecordToggle = async () => {
    if (recorder.isRecording) {
      const blob = await recorder.stopRecording();
      if (blob) {
        await processAudio(blob, 'recording.webm');
      }
    } else {
      try {
        await recorder.startRecording();
      } catch (err) {
        toast.error(err.message || 'Microphone access denied');
      }
    }
  };

  const handleFileUpload = async (file) => {
    if (!file) return;
    await processAudio(file, file.name);
  };

  const processAudio = async (blobOrFile, filename) => {
    setLoading(true);
    setResult(null);
    try {
      const file = new File([blobOrFile], filename, {
        type: blobOrFile.type || 'audio/webm',
      });
      const data = await speechAPI.speechToText(file);
      setResult(data);
      if (data.text) {
        toast.success('Transcription complete!');
      } else {
        toast.error('No speech detected in audio');
      }
    } catch (err) {
      toast.error(err.message || 'Transcription failed');
    } finally {
      setLoading(false);
    }
  };

  const copyText = () => {
    if (result?.text) {
      navigator.clipboard.writeText(result.text);
      setCopied(true);
      toast.success('Copied to clipboard');
      setTimeout(() => setCopied(false), 2000);
    }
  };

  const reset = () => {
    setResult(null);
    recorder.cancelRecording();
  };

  return (
    <div className="page-container">
      <div className="max-w-3xl mx-auto">
        {/* Header */}
        <div className="text-center mb-8">
          <div className="w-16 h-16 rounded-2xl bg-gradient-to-br from-blue-500 to-cyan-500 flex items-center justify-center mx-auto mb-4">
            <Mic className="w-8 h-8 text-white" />
          </div>
          <h1 className="page-title">Speech to Text</h1>
          <p className="page-subtitle">
            Record or upload audio to convert speech into text
          </p>
        </div>

        {/* Mode Toggle */}
        <div className="flex justify-center mb-8">
          <div className="flex rounded-lg border border-gray-300 overflow-hidden">
            <button
              onClick={() => setMode('record')}
              className={`flex items-center gap-2 px-5 py-2.5 text-sm font-medium transition-all ${
                mode === 'record'
                  ? 'bg-primary-600 text-white'
                  : 'bg-white text-gray-600 hover:bg-gray-50'
              }`}
            >
              <Mic className="w-4 h-4" /> Record
            </button>
            <button
              onClick={() => setMode('upload')}
              className={`flex items-center gap-2 px-5 py-2.5 text-sm font-medium transition-all ${
                mode === 'upload'
                  ? 'bg-primary-600 text-white'
                  : 'bg-white text-gray-600 hover:bg-gray-50'
              }`}
            >
              <Upload className="w-4 h-4" /> Upload
            </button>
          </div>
        </div>

        {/* Recording Mode */}
        {mode === 'record' && (
          <div className="card text-center">
            <div className="mb-6">
              <button
                onClick={handleRecordToggle}
                disabled={loading}
                className={`w-28 h-28 rounded-full flex items-center justify-center mx-auto transition-all duration-300 ${
                  recorder.isRecording
                    ? 'bg-red-500 hover:bg-red-600 recording-pulse'
                    : 'bg-primary-600 hover:bg-primary-700 hover:scale-105'
                } disabled:opacity-50`}
              >
                {recorder.isRecording ? (
                  <MicOff className="w-10 h-10 text-white" />
                ) : (
                  <Mic className="w-10 h-10 text-white" />
                )}
              </button>
            </div>

            {recorder.isRecording ? (
              <div className="space-y-2">
                <StatusBadge status="recording" text="● Recording..." />
                <p className="text-3xl font-mono font-bold text-red-600">
                  {recorder.formattedDuration}
                </p>
                <p className="text-sm text-gray-500">
                  Click the button to stop and transcribe
                </p>
              </div>
            ) : (
              <div className="space-y-2">
                <p className="text-sm text-gray-600 font-medium">
                  {loading ? 'Processing audio...' : 'Tap to start recording'}
                </p>
                <p className="text-xs text-gray-400">
                  Speak clearly near the microphone
                </p>
              </div>
            )}

            {recorder.error && (
              <div className="mt-4 text-sm text-red-600 bg-red-50 rounded-lg p-3">
                {recorder.error}
              </div>
            )}
          </div>
        )}

        {/* Upload Mode */}
        {mode === 'upload' && (
          <div className="card">
            <FileUpload
              accept="audio/*,.wav,.mp3,.ogg,.flac,.webm"
              onFile={handleFileUpload}
              label="Drop audio file here or click to browse"
              hint="Supports WAV, MP3, OGG, FLAC, WebM (max 50MB)"
              icon={FileAudio}
            />
          </div>
        )}

        {/* Loading */}
        {loading && (
          <div className="card mt-6">
            <LoadingSpinner size="lg" text="Transcribing audio with AI..." />
          </div>
        )}

        {/* Results */}
        {result && !loading && (
          <div className="mt-6 space-y-4 animate-slide-up">
            {/* Transcribed Text */}
            <div className="card">
              <div className="flex items-center justify-between mb-4">
                <h3 className="section-title mb-0">Transcribed Text</h3>
                <div className="flex items-center gap-2">
                  <button onClick={copyText} className="btn-icon" title="Copy">
                    {copied ? (
                      <Check className="w-4 h-4 text-green-600" />
                    ) : (
                      <Copy className="w-4 h-4 text-gray-500" />
                    )}
                  </button>
                  <button onClick={reset} className="btn-icon" title="Reset">
                    <RotateCcw className="w-4 h-4 text-gray-500" />
                  </button>
                </div>
              </div>

              {result.text ? (
                <p className="text-lg text-gray-800 leading-relaxed bg-gray-50 rounded-xl p-5">
                  {result.text}
                </p>
              ) : (
                <p className="text-gray-400 italic bg-gray-50 rounded-xl p-5">
                  No speech detected in the audio
                </p>
              )}
            </div>

            {/* Metrics */}
            <div className="grid grid-cols-2 gap-4">
              <div className="card-flat">
                <ConfidenceMeter
                  value={result.confidence || 0}
                  label="Recognition Confidence"
                />
              </div>
              <div className="card-flat space-y-3">
                <div className="flex items-center gap-2 text-sm text-gray-500">
                  <Clock className="w-4 h-4" />
                  <span>
                    Processing: {result.processing_time_ms?.toFixed(0) || 0}ms
                  </span>
                </div>
                <div className="flex items-center gap-2 text-sm text-gray-500">
                  <Cpu className="w-4 h-4" />
                  <span>
                    Words: {result.text?.split(/\s+/).filter(Boolean).length || 0}
                  </span>
                </div>
              </div>
            </div>

            {/* Word-level details */}
            {result.words && result.words.length > 0 && (
              <div className="card">
                <h3 className="section-title">Word Details</h3>
                <div className="flex flex-wrap gap-2">
                  {result.words.map((w, i) => (
                    <div
                      key={i}
                      className="bg-gray-50 rounded-lg px-3 py-1.5 text-sm border"
                      title={`Confidence: ${(w.confidence * 100).toFixed(0)}%`}
                    >
                      <span className="font-medium">{w.word}</span>
                      <span className="text-xs text-gray-400 ml-1">
                        {(w.confidence * 100).toFixed(0)}%
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
