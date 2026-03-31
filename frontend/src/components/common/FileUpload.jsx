import { useRef, useState } from 'react';
import { Upload, X, File } from 'lucide-react';

export default function FileUpload({
  accept,
  onFile,
  label = 'Upload file',
  hint = '',
  maxSizeMB = 50,
  icon: Icon = Upload,
}) {
  const inputRef = useRef(null);
  const [dragOver, setDragOver] = useState(false);
  const [selectedFile, setSelectedFile] = useState(null);

  const handleFile = (file) => {
    if (!file) return;
    if (file.size > maxSizeMB * 1024 * 1024) {
      alert(`File too large. Maximum size: ${maxSizeMB}MB`);
      return;
    }
    setSelectedFile(file);
    onFile(file);
  };

  const handleDrop = (e) => {
    e.preventDefault();
    setDragOver(false);
    const file = e.dataTransfer.files[0];
    handleFile(file);
  };

  const clear = () => {
    setSelectedFile(null);
    onFile(null);
    if (inputRef.current) inputRef.current.value = '';
  };

  return (
    <div>
      <div
        onDragOver={(e) => { e.preventDefault(); setDragOver(true); }}
        onDragLeave={() => setDragOver(false)}
        onDrop={handleDrop}
        onClick={() => inputRef.current?.click()}
        className={`relative cursor-pointer border-2 border-dashed rounded-xl p-8 text-center transition-all
          ${dragOver
            ? 'border-primary-500 bg-primary-50'
            : 'border-gray-300 hover:border-primary-400 hover:bg-gray-50'
          }`}
      >
        <input
          ref={inputRef}
          type="file"
          accept={accept}
          className="hidden"
          onChange={(e) => handleFile(e.target.files[0])}
        />
        <Icon className="w-10 h-10 mx-auto mb-3 text-gray-400" />
        <p className="text-sm font-medium text-gray-700">{label}</p>
        {hint && <p className="text-xs text-gray-400 mt-1">{hint}</p>}
      </div>

      {selectedFile && (
        <div className="mt-3 flex items-center gap-3 bg-gray-50 rounded-lg px-4 py-2">
          <File className="w-4 h-4 text-gray-500" />
          <span className="text-sm text-gray-700 flex-1 truncate">
            {selectedFile.name}
          </span>
          <span className="text-xs text-gray-400">
            {(selectedFile.size / 1024 / 1024).toFixed(1)}MB
          </span>
          <button onClick={(e) => { e.stopPropagation(); clear(); }} className="btn-icon p-1">
            <X className="w-4 h-4" />
          </button>
        </div>
      )}
    </div>
  );
}
