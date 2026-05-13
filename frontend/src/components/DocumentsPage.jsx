import React, { useEffect, useState } from 'react';
import { FileText, Trash2, Eye, BookOpen } from 'lucide-react';
import useAppStore from '../stores/appStore';
import { documentsAPI, chatAPI } from '../services/api';
import toast from 'react-hot-toast';

export default function DocumentsPage() {
  const { documents, fetchDocuments } = useAppStore();
  const [selectedDoc, setSelectedDoc] = useState(null);
  const [summary, setSummary] = useState('');

  useEffect(() => { fetchDocuments(); }, []);

  const handleDelete = async (id) => {
    try {
      await documentsAPI.delete(id);
      fetchDocuments();
      toast.success('Deleted');
    } catch { toast.error('Failed'); }
  };

  const handleView = async (id) => {
    const { data } = await documentsAPI.get(id);
    setSelectedDoc(data);
  };

  const handleSummarize = async (id) => {
    const { data } = await chatAPI.summarize({ document_ids: [id] });
    setSummary(data.summary);
  };

  return (
    <>
      <div className="page-header"><div><h2>Documents</h2><p>{documents.length} files</p></div></div>
      {documents.length === 0 ? (
        <div className="empty-state"><div className="empty-icon"><FileText size={32}/></div><h3>No documents</h3></div>
      ) : (
        <div className="file-grid">
          {documents.map((d) => (
            <div key={d.id} className="glass-card file-card">
              <div style={{display:'flex',alignItems:'center',gap:12}}>
                <div className="file-icon pdf"><FileText size={20}/></div>
                <div><h4>{d.filename}</h4><span className="file-meta">{d.page_count} pages</span></div>
              </div>
              <div className="file-actions">
                <button className="btn btn-secondary" onClick={()=>handleView(d.id)} style={{padding:'6px 12px',fontSize:'0.8rem'}}><Eye size={14}/></button>
                <button className="btn btn-secondary" onClick={()=>handleSummarize(d.id)} style={{padding:'6px 12px',fontSize:'0.8rem'}}><BookOpen size={14}/></button>
                <button className="btn btn-danger" onClick={()=>handleDelete(d.id)} style={{padding:'6px 12px',fontSize:'0.8rem'}}><Trash2 size={14}/></button>
              </div>
            </div>
          ))}
        </div>
      )}
      {selectedDoc && <div className="glass-card summary-card" style={{marginTop:16}}><h3>{selectedDoc.filename}</h3><div className="summary-text">{selectedDoc.summary}</div></div>}
      {summary && <div className="glass-card summary-card" style={{marginTop:16}}><h3>AI Summary</h3><div className="summary-text">{summary}</div></div>}
    </>
  );
}
