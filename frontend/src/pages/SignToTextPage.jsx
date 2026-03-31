import { useState, useRef } from 'react';
import { useLanguage } from '../context/LanguageContext';
import { signAPI } from '../api/sign';
import { ttsAPI } from '../api/tts';
import { useVideoRecorder } from '../hooks/useVideoRecorder';
import FileUpload from '../components/common/FileUpload';
import ConfidenceMeter from '../components/common/ConfidenceMeter';
import LoadingSpinner from '../components/common/LoadingSpinner';
import LanguageSelector from '../components/common/LanguageSelector';
import StatusBadge from '../components/common/StatusBadge';
import {
  Video, VideoOff, Camera, Upload, Copy, Check,
  Clock, Volume2, RotateCcw, FileVideo, Eye,
} from 'lucide-react';
import toast from 'react-hot-toast';

export default function SignToTextPage() {
  const { language } = useLanguage();
  const videoRecorder = useVideoRecorder();
  const videoPreviewRef = useRef(null);

  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [copied, setCopied] = useState(false);
  const [mode, setMode] = useState('record');
  const [generateAudio, setGenerateAudio] = useState(false);
  const [showDetections, setShowDetections] = useState(false);
  const [audioPlayer, setAudioPlayer] = useState(null);

  const handleStartPreview = async () => {
    try {
      await videoRecorder.startPreview(videoPreviewRef.current);
    } catch (err) {
      toast.error(err.message || 'Camera access denied');
    }
  };

  const handleStartRecording = async () => {
    try {
      if (!videoRecorder.isPreviewing) {
        await videoRecorder.startPreview(videoPreviewRef.current);
      }
      await videoRecorder.startRecording();
      toast.success('Recording started — perform your signs');
    } catch (err) {
      toast.error(err.message || 'Failed to start recording');
    }
  };

  const handleStopRecording = async () => {
    const blob = await videoRecorder.stopRecording();
    if (blob) {
      await processVideo(blob, 'sign_recording.webm');
    }
  };

  const handleFileUpload = async (file) => {
    if (!file) return;
    await processVideo(file, file.name);
  };

  const processVideo = async (blobOrFile, filename) => {
    setLoading(true);
    setResult(null);
    try {
      const file = new File([blobOrFile], filename, {
        type: blobOrFile.type || 'video/webm',
      });
      const data = await signAPI.signToText(file, language, generateAudio);
      setResult(data);
      if (data.text) {
        toast.success('Sign language recognized!');
      } else {
        toast.error('No signs detected — try again with clearer gestures');
      }
    } catch (err) {
      toast.error(err.message || 'Recognition failed');
    } finally {
      setLoading(false);
    }
  };

  const playAudio = () => {
    if (result?.audio_url) {
      const url = ttsAPI.getAudioUrl(result.audio_url);
      const audio = new Audio(url);
      audio.play();
      setAudioPlayer(audio);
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
    videoRecorder.stopPreview();
    if (audioPlayer) audioPlayer.pause();
  };

  return (
    <div className="page-container">
      <div className="max-w-4xl mx-auto">
        {/* Header */}
        <div className="text-center mb-8">
          <div className="w-16 h-16 rounded-2xl bg-gradient-to-br from-orange-500 to-red-500 flex items-center justify-center mx-auto mb-4">
            <Video className="w-8 h-8 text-white" />
          </div>
          <h1 className="page-title">Sign Language to Text</h1>
          <p className="page-subtitle">
            Record or upload a sign language video for AI recognition
          </p>
        </div>

        {/* Mode & Options */}
        <div className="flex flex-col sm:flex-row items-center justify-center gap-4 mb-8">
          <div className="flex rounded-lg border border-gray-300 overflow-hidden">
            <button
              onClick={() => setMode('record')}
              className={`flex items-center gap-2 px-5 py-2.5 text-sm font-medium transition-all ${
                mode === 'record' ? 'bg-primary-600 text-white' : 'bg-white text-gray-600 hover:bg-gray-50'
              }`}
            >
              <Camera className="w-4 h-4" /> Record
            </button>
            <button
              onClick={() => setMode('upload')}
              className={`flex items-center gap-2 px-5 py-2.5 text-sm font-medium transition-all ${
                mode === 'upload' ? 'bg-primary-600 text-white' : 'bg-white text-gray-600 hover:bg-gray-50'
              }`}
            >
              <Upload className="w-4 h-4" /> Upload
            </button>
          </div>
          <LanguageSelector />
        </div>

        <div className="grid lg:grid-cols-2 gap-6">
          {/* Input Panel */}
          <div className="space-y-4">
            {mode === 'record' && (
              <div className="card">
                {/* Video Preview */}
                <div className="relative rounded-xl overflow-hidden bg-gray-900 aspect-video mb-4">
                  <video
                    ref={videoPreviewRef}
                    autoPlay
                    muted
                    playsInline
                    className="w-full h-full object-cover"
                    style={{ transform: 'scaleX(-1)' }}
                  />
                  {!videoRecorder.isPreviewing && (
                    <div className="absolute inset-0 flex flex-col items-center justify-center text-white bg-gray-800">
                      <Camera className="w-12 h-12 mb-3 opacity-50" />
                      <p className="text-sm opacity-70">Camera preview</p>
                    </div>
                  )}
                  {videoRecorder.isRecording && (
                    <div className="absolute top-3 left-3 flex items-center gap-2">
                      <StatusBadge status="recording" text={`● REC ${videoRecorder.formattedDuration}`} />
                    </div>
                  )}
                </div>

                {/* Camera Controls */}
                <div className="flex items-center justify-center gap-3">
                  {!videoRecorder.isPreviewing ? (
                    <button onClick={handleStartPreview} className="btn-primary flex items-center gap-2">
                      <Eye className="w-4 h-4" /> Start Camera
                    </button>
                  ) : !videoRecorder.isRecording ? (
                    <>
                      <button onClick={handleStartRecording}
                        className="w-14 h-14 rounded-full bg-red-500 hover:bg-red-600 text-white flex items-center justify-center transition-all hover:scale-105">
                        <Video className="w-6 h-6" />
                      </button>
                      <button onClick={() => videoRecorder.stopPreview()} className="btn-secondary text-sm">
                        Stop Camera
                      </button>
                    </>
                  ) : (
                    <button onClick={handleStopRecording}
                      className="w-14 h-14 rounded-full bg-red-500 hover:bg-red-600 text-white flex items-center justify-center recording-pulse">
                      <VideoOff className="w-6 h-6" />
                    </button>
                  )}
                </div>

                <p className="text-xs text-gray-400 text-center mt-3">
                  Face the camera directly • Good lighting • Clear hand movements
                </p>
              </div>
            )}

            {mode === 'upload' && (
              <div className="card">
                <FileUpload
                  accept="video/*,.mp4,.avi,.webm,.mov"
                  onFile={handleFileUpload}
                  label="Drop sign language video here or click to browse"
                  hint="Supports MP4, AVI, WebM, MOV (max 50MB)"
                  icon={FileVideo}
                />
              </div>
            )}

            {/* Options */}
            <div className="card-flat">
              <label className="flex items-center gap-3 cursor-pointer">
                <input type="checkbox" checked={generateAudio} onChange={(e) => setGenerateAudio(e.target.checked)}
                  className="w-4 h-4 rounded border-gray-300 text-primary-600 focus:ring-primary-500" />
                <div>
                  <span className="text-sm font-medium text-gray-700">Generate Audio</span>
                  <p className="text-xs text-gray-400">Also produce TTS audio of the recognized text</p>
                </div>
              </label>
            </div>
          </div>

          {/* Results Panel */}
          <div className="space-y-4">
            {loading && (
              <div className="card min-h-[300px] flex items-center justify-center">
                <LoadingSpinner size="lg" text="Analyzing sign language with CNN/LSTM..." />
              </div>
            )}

            {result && !loading && (
              <div className="animate-slide-up space-y-4">
                {/* Recognized Text */}
                <div className="card">
                  <div className="flex items-center justify-between mb-3">
                    <h3 className="section-title mb-0">Recognized Text</h3>
                    <div className="flex items-center gap-2">
                      {result.audio_url && (
                        <button onClick={playAudio} className="btn-icon" title="Play Audio">
                          <Volume2 className="w-4 h-4 text-green-600" />
                        </button>
                      )}
                      <button onClick={copyText} className="btn-icon">
                        {copied ? <Check className="w-4 h-4 text-green-600" /> : <Copy className="w-4 h-4 text-gray-500" />}
                      </button>
                      <button onClick={reset} className="btn-icon">
                        <RotateCcw className="w-4 h-4 text-gray-500" />
                      </button>
                    </div>
                  </div>

                  {result.text ? (
                    <p className="text-xl text-gray-800 bg-gray-50 rounded-xl p-5 font-medium">
                      {result.text}
                    </p>
                  ) : (
                    <p className="text-gray-400 italic bg-gray-50 rounded-xl p-5">
                      No signs were recognized. Try with clearer gestures.
                    </p>
                  )}
                </div>

                {/* Metrics */}
                <div className="grid grid-cols-3 gap-3">
                  <div className="card-flat text-center">
                    <ConfidenceMeter value={result.confidence} />
                  </div>
                  <div className="card-flat text-center">
                    <Clock className="w-5 h-5 mx-auto mb-1 text-blue-500" />
                    <p className="text-lg font-bold">{result.processing_time_ms?.toFixed(0)}ms</p>
                    <p className="text-xs text-gray-500">Processing</p>
                  </div>
                  <div className="card-flat text-center">
                    <Video className="w-5 h-5 mx-auto mb-1 text-purple-500" />
                    <p className="text-lg font-bold">{result.signs_detected?.length || 0}</p>
                    <p className="text-xs text-gray-500">Detections</p>
                  </div>
                </div>

                {/* Detection Details */}
                {result.signs_detected?.length > 0 && (
                  <div className="card">
                    <button
                      onClick={() => setShowDetections(!showDetections)}
                      className="flex items-center justify-between w-full text-sm font-medium text-gray-700"
                    >
                      <span>Detection Details ({result.signs_detected.length})</span>
                      {showDetections ? <Eye className="w-4 h-4" /> : <Eye className="w-4 h-4 opacity-40" />}
                    </button>
                    {showDetections && (
                      <div className="mt-3 space-y-2 max-h-60 overflow-auto">
                        {result.signs_detected.map((d, i) => (
                          <div key={i} className="flex items-center justify-between bg-gray-50 rounded-lg px-3 py-2 text-sm">
                            <span className="font-medium">{d.sign}</span>
                            <div className="flex items-center gap-3">
                              <StatusBadge status={d.type === 'dynamic' ? 'info' : 'success'} text={d.type} />
                              <span className="text-xs text-gray-500">{(d.confidence * 100).toFixed(1)}%</span>
                            </div>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                )}
              </div>
            )}

            {!result && !loading && (
              <div className="card flex flex-col items-center justify-center min-h-[300px] text-gray-400">
                <Video className="w-16 h-16 mb-4 opacity-30" />
                <p className="text-lg font-medium">Results will appear here</p>
                <p className="text-sm mt-1">Record or upload a sign language video</p>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
