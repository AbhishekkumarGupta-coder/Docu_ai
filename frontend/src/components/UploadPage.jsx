import React, { useCallback, useState } from 'react';
import { useDropzone } from 'react-dropzone';
import { Upload, FileText, Music, Video, Check, AlertCircle } from 'lucide-react';
import { documentsAPI, mediaAPI } from '../services/api';
import useAppStore from '../stores/appStore';
import toast from 'react-hot-toast';

export default function UploadPage() {
  const [uploads, setUploads] = useState([]);
  const { fetchDocuments, fetchMedia } = useAppStore();

  const onDrop = useCallback(async (acceptedFiles) => {
    for (const file of acceptedFiles) {
      const id = Date.now() + Math.random();
      setUploads((prev) => [...prev, { id, name: file.name, status: 'uploading', progress: 0 }]);

      try {
        const ext = file.name.split('.').pop().toLowerCase();
        if (ext === 'pdf') {
          await documentsAPI.upload(file);
          fetchDocuments();
        } else {
          await mediaAPI.upload(file);
          fetchMedia();
        }
        setUploads((prev) =>
          prev.map((u) => (u.id === id ? { ...u, status: 'done' } : u))
        );
        toast.success(`${file.name} processed successfully!`);
      } catch (err) {
        setUploads((prev) =>
          prev.map((u) => (u.id === id ? { ...u, status: 'error', error: err.response?.data?.detail || 'Failed' } : u))
        );
        toast.error(`Failed to process ${file.name}`);
      }
    }
  }, []);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      'application/pdf': ['.pdf'],
      'audio/*': ['.mp3', '.wav', '.m4a', '.ogg'],
      'video/*': ['.mp4', '.webm'],
    },
  });

  const getIcon = (name) => {
    const ext = name.split('.').pop().toLowerCase();
    if (ext === 'pdf') return <FileText size={20} />;
    if (['mp3', 'wav', 'm4a', 'ogg'].includes(ext)) return <Music size={20} />;
    return <Video size={20} />;
  };

  return (
    <>
      <div className="page-header">
        <div>
          <h2>Upload Files</h2>
          <p>Upload PDFs, audio, or video files to analyze with AI</p>
        </div>
      </div>

      <div {...getRootProps()} className={`upload-zone ${isDragActive ? 'active' : ''}`}>
        <input {...getInputProps()} id="file-upload-input" />
        <div className="icon">
          <Upload size={28} />
        </div>
        <h3>Drop files here or click to browse</h3>
        <p>Supports PDF, MP3, WAV, M4A, OGG, MP4, WebM • Max 100MB</p>
      </div>

      {uploads.length > 0 && (
        <div className="file-grid">
          {uploads.map((u) => (
            <div key={u.id} className="glass-card file-card">
              <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
                {getIcon(u.name)}
                <div>
                  <h4>{u.name}</h4>
                  <span className="file-meta">
                    {u.status === 'uploading' && '⏳ Processing...'}
                    {u.status === 'done' && <span style={{ color: 'var(--success)' }}><Check size={14} /> Complete</span>}
                    {u.status === 'error' && <span style={{ color: 'var(--error)' }}><AlertCircle size={14} /> {u.error}</span>}
                  </span>
                </div>
              </div>
              {u.status === 'uploading' && (
                <div style={{ height: 4, background: 'var(--bg-tertiary)', borderRadius: 2, overflow: 'hidden' }}>
                  <div className="skeleton" style={{ height: '100%', width: '60%' }} />
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </>
  );
}
