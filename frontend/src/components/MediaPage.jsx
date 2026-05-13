import React, { useEffect, useState, useRef } from 'react';
import { Film, Trash2, Play, Clock } from 'lucide-react';
import useAppStore from '../stores/appStore';
import { mediaAPI } from '../services/api';
import toast from 'react-hot-toast';

export default function MediaPage() {
  const { mediaFiles, fetchMedia } = useAppStore();
  const [selectedMedia, setSelectedMedia] = useState(null);
  const playerRef = useRef(null);

  useEffect(() => { fetchMedia(); }, []);

  // Handle URL params for timestamp seeking
  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const playId = params.get('play');
    const time = params.get('t');
    if (playId) {
      handleView(playId).then(() => {
        if (time && playerRef.current) {
          playerRef.current.currentTime = parseFloat(time);
          playerRef.current.play();
        }
      });
    }
  }, []);

  const handleDelete = async (id) => {
    try {
      await mediaAPI.delete(id);
      fetchMedia();
      if (selectedMedia?.id === id) setSelectedMedia(null);
      toast.success('Deleted');
    } catch { toast.error('Failed'); }
  };

  const handleView = async (id) => {
    const { data } = await mediaAPI.get(id);
    setSelectedMedia(data);
  };

  const seekTo = (seconds) => {
    if (playerRef.current) {
      playerRef.current.currentTime = seconds;
      playerRef.current.play();
    }
  };

  const fmt = (s) => {
    const m = Math.floor(s / 60);
    const sec = Math.floor(s % 60);
    return `${m}:${sec.toString().padStart(2, '0')}`;
  };

  return (
    <>
      <div className="page-header"><div><h2>Media</h2><p>{mediaFiles.length} files</p></div></div>

      <div style={{ display: 'flex', gap: 24 }}>
        <div style={{ flex: 1 }}>
          {mediaFiles.length === 0 ? (
            <div className="empty-state"><div className="empty-icon"><Film size={32}/></div><h3>No media files</h3></div>
          ) : (
            <div className="file-grid">
              {mediaFiles.map((m) => (
                <div key={m.id} className="glass-card file-card">
                  <div style={{display:'flex',alignItems:'center',gap:12}}>
                    <div className={`file-icon ${m.media_type}`}><Film size={20}/></div>
                    <div>
                      <h4>{m.filename}</h4>
                      <span className="file-meta">{m.media_type} • {fmt(m.duration_seconds)}</span>
                    </div>
                  </div>
                  <div className="file-actions">
                    <button className="btn btn-secondary" onClick={()=>handleView(m.id)} style={{padding:'6px 12px',fontSize:'0.8rem'}}><Play size={14}/> Play</button>
                    <button className="btn btn-danger" onClick={()=>handleDelete(m.id)} style={{padding:'6px 12px',fontSize:'0.8rem'}}><Trash2 size={14}/></button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {selectedMedia && (
          <div style={{ width: 450 }}>
            <div className="glass-card media-player-container">
              <h3 style={{ marginBottom: 12, fontSize: '1rem' }}>{selectedMedia.filename}</h3>
              {selectedMedia.media_type === 'video' ? (
                <video ref={playerRef} controls src={mediaAPI.streamUrl(selectedMedia.id)} />
              ) : (
                <audio ref={playerRef} controls src={mediaAPI.streamUrl(selectedMedia.id)} style={{ width: '100%' }} />
              )}

              {selectedMedia.timestamps?.length > 0 && (
                <>
                  <h4 style={{ marginTop: 16, fontSize: '0.9rem', display: 'flex', alignItems: 'center', gap: 6 }}>
                    <Clock size={16}/> Timestamps
                  </h4>
                  <div className="timestamps-list">
                    {selectedMedia.timestamps.map((ts, i) => (
                      <div key={i} className="timestamp-item" onClick={() => seekTo(ts.start_seconds)}>
                        <span className="time-badge">{fmt(ts.start_seconds)}</span>
                        <span>{ts.text?.substring(0, 80)}</span>
                      </div>
                    ))}
                  </div>
                </>
              )}

              {selectedMedia.summary && (
                <div style={{ marginTop: 16 }}>
                  <h4 style={{ fontSize: '0.9rem', marginBottom: 8 }}>Summary</h4>
                  <p className="summary-text">{selectedMedia.summary}</p>
                </div>
              )}
            </div>
          </div>
        )}
      </div>
    </>
  );
}
