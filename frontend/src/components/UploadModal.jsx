import React, { useState } from 'react';

const getApiBase = () => {
  const envUrl = import.meta.env.VITE_API_URL;
  if (!envUrl) return 'http://localhost:8000';
  const url = envUrl.startsWith('http') ? envUrl : `https://${envUrl}`;
  return url.replace(/\/$/, '');
};

const UploadModal = ({ onUploadSuccess }) => {
  const [file, setFile] = useState(null);
  const [status, setStatus] = useState('idle');

  const handleFileChange = (e) => setFile(e.target.files[0]);

  const handleUpload = async () => {
    if (!file) return;
    setStatus('uploading');

    const formData = new FormData();
    formData.append('file', file);

    try {
      const resp = await fetch(`${getApiBase()}/api/upload`, {
        method: 'POST',
        body: formData,
      });
      if (!resp.ok) throw new Error(`Upload failed: ${resp.status}`);
      const data = await resp.json();
      setStatus('success');
      onUploadSuccess(data.document_id);
    } catch (e) {
      console.error(e);
      setStatus('error');
    }
  };

  return (
    <div className="upload-modal">
      <input type="file" onChange={handleFileChange} accept=".pdf" />
      <button onClick={handleUpload} disabled={!file || status === 'uploading'}>
        {status === 'uploading' ? 'Ingesting...' : 'Upload PDF'}
      </button>
      {status === 'error' && (
        <p className="error">Upload failed. Check that the backend is running.</p>
      )}
    </div>
  );
};

export default UploadModal;