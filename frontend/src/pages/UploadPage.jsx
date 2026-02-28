/**
 * UploadPage — Assignment file upload with drag-and-drop.
 * For instructors: also shows assignment creation form.
 * For students: assignment selector + file upload.
 */
import { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { useDropzone } from 'react-dropzone';
import { motion, AnimatePresence } from 'framer-motion';
import toast from 'react-hot-toast';
import api from '../api/axios';
import { useAuth } from '../context/AuthContext';
import './UploadPage.css';

export default function UploadPage() {
    const [assignments, setAssignments] = useState([]);
    const [selectedAssignment, setSelectedAssignment] = useState('');
    const [file, setFile] = useState(null);
    const [uploading, setUploading] = useState(false);
    const [showCreate, setShowCreate] = useState(false);
    const { isInstructor } = useAuth();
    const navigate = useNavigate();

    // Create assignment form state (instructor only)
    const [newAssignment, setNewAssignment] = useState({
        title: '',
        description: '',
        assignment_type: 'text',
        reference_file: null,
        expected_output: '',
        test_cases: '[]',
    });

    useEffect(() => {
        loadAssignments();
    }, []);

    const loadAssignments = async () => {
        try {
            const { data } = await api.get('/assignments/');
            setAssignments(data.results || data);
        } catch (err) {
            toast.error('Failed to load assignments');
        }
    };

    const onDrop = useCallback((acceptedFiles) => {
        if (acceptedFiles.length > 0) {
            setFile(acceptedFiles[0]);
        }
    }, []);

    const { getRootProps, getInputProps, isDragActive } = useDropzone({
        onDrop,
        maxFiles: 1,
        maxSize: 10 * 1024 * 1024, // 10MB
        accept: {
            'text/plain': ['.txt'],
            'application/pdf': ['.pdf'],
            'text/x-python': ['.py'],
            'text/x-java-source': ['.java'],
        },
        onDropRejected: (rejections) => {
            const error = rejections[0]?.errors[0];
            if (error?.code === 'file-too-large') {
                toast.error('File too large. Maximum size is 10MB.');
            } else if (error?.code === 'file-invalid-type') {
                toast.error('Invalid file type. Accepted: .txt, .pdf, .py, .java');
            }
        },
    });

    const handleUpload = async (e) => {
        e.preventDefault();
        if (!selectedAssignment || !file) {
            toast.error('Please select an assignment and upload a file');
            return;
        }

        setUploading(true);
        const formData = new FormData();
        formData.append('assignment', selectedAssignment);
        formData.append('file', file);

        try {
            const { data } = await api.post('/submissions/', formData, {
                headers: { 'Content-Type': 'multipart/form-data' },
            });
            toast.success('File uploaded! Grading has been queued.');
            navigate('/');
        } catch (err) {
            const msg = err.response?.data?.file?.[0] ||
                err.response?.data?.assignment?.[0] ||
                err.response?.data?.detail ||
                'Upload failed';
            toast.error(msg);
        } finally {
            setUploading(false);
        }
    };

    const handleCreateAssignment = async (e) => {
        e.preventDefault();
        const formData = new FormData();
        formData.append('title', newAssignment.title);
        formData.append('description', newAssignment.description);
        formData.append('assignment_type', newAssignment.assignment_type);
        if (newAssignment.reference_file) {
            formData.append('reference_file', newAssignment.reference_file);
        }
        formData.append('expected_output', newAssignment.expected_output);
        try {
            formData.append('test_cases', newAssignment.test_cases);
        } catch {
            formData.append('test_cases', '[]');
        }

        try {
            await api.post('/assignments/', formData, {
                headers: { 'Content-Type': 'multipart/form-data' },
            });
            toast.success('Assignment created!');
            setShowCreate(false);
            setNewAssignment({
                title: '', description: '', assignment_type: 'text',
                reference_file: null, expected_output: '', test_cases: '[]',
            });
            loadAssignments();
        } catch (err) {
            toast.error(err.response?.data?.detail || 'Failed to create assignment');
        }
    };

    return (
        <div className="page">
            <div className="container">
                <div className="page-header">
                    <h1>Upload Assignment</h1>
                    <p>Submit your work for automated grading</p>
                </div>

                {/* Instructor: Create Assignment */}
                {isInstructor && (
                    <div className="instructor-section">
                        <button
                            className="btn btn-secondary"
                            onClick={() => setShowCreate(!showCreate)}
                            id="toggle-create-assignment"
                        >
                            {showCreate ? '✕ Cancel' : '+ Create New Assignment'}
                        </button>

                        <AnimatePresence>
                            {showCreate && (
                                <motion.form
                                    className="create-form glass-card"
                                    onSubmit={handleCreateAssignment}
                                    initial={{ opacity: 0, height: 0 }}
                                    animate={{ opacity: 1, height: 'auto' }}
                                    exit={{ opacity: 0, height: 0 }}
                                >
                                    <h3>Create Assignment</h3>
                                    <div className="form-grid">
                                        <div className="form-group">
                                            <label>Title</label>
                                            <input
                                                className="form-input"
                                                value={newAssignment.title}
                                                onChange={(e) => setNewAssignment({ ...newAssignment, title: e.target.value })}
                                                required
                                                placeholder="e.g. Python Homework 1"
                                            />
                                        </div>
                                        <div className="form-group">
                                            <label>Type</label>
                                            <select
                                                className="form-input"
                                                value={newAssignment.assignment_type}
                                                onChange={(e) => setNewAssignment({ ...newAssignment, assignment_type: e.target.value })}
                                            >
                                                <option value="text">Text (TXT/PDF)</option>
                                                <option value="code">Code (Python/Java)</option>
                                            </select>
                                        </div>
                                        <div className="form-group full-width">
                                            <label>Description</label>
                                            <textarea
                                                className="form-input"
                                                value={newAssignment.description}
                                                onChange={(e) => setNewAssignment({ ...newAssignment, description: e.target.value })}
                                                placeholder="Assignment description..."
                                                rows={3}
                                            />
                                        </div>
                                        <div className="form-group full-width">
                                            <label>Reference File</label>
                                            <input
                                                type="file"
                                                className="form-input"
                                                accept=".txt,.pdf,.py,.java"
                                                onChange={(e) => setNewAssignment({ ...newAssignment, reference_file: e.target.files[0] })}
                                            />
                                        </div>
                                        {newAssignment.assignment_type === 'code' && (
                                            <>
                                                <div className="form-group full-width">
                                                    <label>Expected Output</label>
                                                    <textarea
                                                        className="form-input"
                                                        value={newAssignment.expected_output}
                                                        onChange={(e) => setNewAssignment({ ...newAssignment, expected_output: e.target.value })}
                                                        placeholder="Expected stdout output (use --- to separate test cases)"
                                                        rows={3}
                                                    />
                                                </div>
                                                <div className="form-group full-width">
                                                    <label>Test Cases (JSON)</label>
                                                    <textarea
                                                        className="form-input"
                                                        value={newAssignment.test_cases}
                                                        onChange={(e) => setNewAssignment({ ...newAssignment, test_cases: e.target.value })}
                                                        placeholder='["input1", "input2"]'
                                                        rows={2}
                                                    />
                                                </div>
                                            </>
                                        )}
                                    </div>
                                    <button type="submit" className="btn btn-primary" id="create-assignment-btn">
                                        Create Assignment
                                    </button>
                                </motion.form>
                            )}
                        </AnimatePresence>
                    </div>
                )}

                {/* Student Upload Form */}
                <form onSubmit={handleUpload} className="upload-form">
                    <div className="form-group">
                        <label>Select Assignment</label>
                        <select
                            className="form-input"
                            value={selectedAssignment}
                            onChange={(e) => setSelectedAssignment(e.target.value)}
                            required
                            id="assignment-select"
                        >
                            <option value="">Choose an assignment...</option>
                            {assignments.map((a) => (
                                <option key={a.id} value={a.id}>
                                    {a.title} ({a.assignment_type})
                                </option>
                            ))}
                        </select>
                    </div>

                    <div
                        {...getRootProps()}
                        className={`dropzone glass-card ${isDragActive ? 'active' : ''} ${file ? 'has-file' : ''}`}
                        id="file-dropzone"
                    >
                        <input {...getInputProps()} />
                        {file ? (
                            <div className="file-preview">
                                <span className="file-icon">📄</span>
                                <div>
                                    <p className="file-name">{file.name}</p>
                                    <p className="file-size">{(file.size / 1024).toFixed(1)} KB</p>
                                </div>
                                <button
                                    type="button"
                                    className="btn-remove"
                                    onClick={(e) => { e.stopPropagation(); setFile(null); }}
                                >
                                    ✕
                                </button>
                            </div>
                        ) : (
                            <div className="dropzone-content">
                                <span className="dropzone-icon">📁</span>
                                <p className="dropzone-text">
                                    {isDragActive ? 'Drop your file here...' : 'Drag & drop your file here'}
                                </p>
                                <p className="dropzone-hint">or click to browse</p>
                                <p className="dropzone-formats">Accepted: .txt, .pdf, .py, .java (max 10MB)</p>
                            </div>
                        )}
                    </div>

                    <button
                        type="submit"
                        className="btn btn-primary btn-full"
                        disabled={!selectedAssignment || !file || uploading}
                        id="submit-upload"
                    >
                        {uploading ? (
                            <>
                                <span className="spinner" style={{ width: 18, height: 18, borderWidth: 2 }} />
                                Uploading...
                            </>
                        ) : (
                            '🚀 Submit for Grading'
                        )}
                    </button>
                </form>
            </div>
        </div>
    );
}
