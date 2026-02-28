/**
 * ResultPage — Displays detailed grading results for a submission.
 * Polls for status while grading is in progress, shows full breakdown when complete.
 */
import { useState, useEffect, useRef } from 'react';
import { useParams, Link } from 'react-router-dom';
import { motion } from 'framer-motion';
import api from '../api/axios';
import GradeBreakdown from '../components/GradeBreakdown';
import './ResultPage.css';

export default function ResultPage() {
    const { id } = useParams();
    const [submission, setSubmission] = useState(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState(null);
    const pollRef = useRef(null);

    useEffect(() => {
        fetchSubmission();
        return () => {
            if (pollRef.current) clearInterval(pollRef.current);
        };
    }, [id]);

    const fetchSubmission = async () => {
        try {
            const { data } = await api.get(`/submissions/${id}/`);
            setSubmission(data);
            setLoading(false);

            // If still processing, poll for updates
            if (data.status === 'pending' || data.status === 'processing') {
                startPolling();
            } else {
                if (pollRef.current) clearInterval(pollRef.current);
            }
        } catch (err) {
            setError('Submission not found');
            setLoading(false);
        }
    };

    const startPolling = () => {
        if (pollRef.current) clearInterval(pollRef.current);
        pollRef.current = setInterval(async () => {
            try {
                const { data } = await api.get(`/submissions/${id}/status/`);
                if (data.status === 'completed' || data.status === 'failed') {
                    clearInterval(pollRef.current);
                    fetchSubmission(); // Fetch full data
                } else {
                    setSubmission((prev) => prev ? { ...prev, status: data.status } : prev);
                }
            } catch {
                // ignore polling errors
            }
        }, 2000);
    };

    if (loading) {
        return (
            <div className="page">
                <div className="container">
                    <div className="loading-center">
                        <div className="spinner spinner-lg" />
                        <p>Loading submission...</p>
                    </div>
                </div>
            </div>
        );
    }

    if (error || !submission) {
        return (
            <div className="page">
                <div className="container">
                    <div className="error-state glass-card">
                        <h2>❌ {error || 'Submission not found'}</h2>
                        <Link to="/" className="btn btn-primary">Back to Dashboard</Link>
                    </div>
                </div>
            </div>
        );
    }

    return (
        <div className="page">
            <div className="container">
                <div className="result-header">
                    <Link to="/" className="back-link">← Back to Dashboard</Link>
                    <div className="page-header">
                        <h1>{submission.assignment_title}</h1>
                        <p>Submitted on {new Date(submission.submitted_at).toLocaleString()}</p>
                    </div>
                </div>

                {/* Processing State */}
                {(submission.status === 'pending' || submission.status === 'processing') && (
                    <motion.div
                        className="processing-state glass-card"
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                    >
                        <div className="processing-animation">
                            <div className="spinner spinner-lg" />
                        </div>
                        <h2>
                            {submission.status === 'pending' ? 'Waiting in Queue...' : 'Grading in Progress...'}
                        </h2>
                        <p>
                            {submission.status === 'pending'
                                ? 'Your submission is queued and will be processed shortly.'
                                : 'AI is analyzing your submission. This usually takes 5-30 seconds.'}
                        </p>
                        <div className="processing-steps">
                            <div className={`step ${submission.status !== 'pending' ? 'active' : ''}`}>
                                <span className="step-dot" />
                                <span>Upload received</span>
                            </div>
                            <div className={`step ${submission.status === 'processing' ? 'active' : ''}`}>
                                <span className="step-dot" />
                                <span>Analyzing content</span>
                            </div>
                            <div className="step">
                                <span className="step-dot" />
                                <span>Computing grade</span>
                            </div>
                        </div>
                    </motion.div>
                )}

                {/* Failed State */}
                {submission.status === 'failed' && (
                    <div className="failed-state glass-card">
                        <h2>❌ Grading Failed</h2>
                        <p>{submission.error_message || 'An unexpected error occurred during grading.'}</p>
                        <Link to="/upload" className="btn btn-primary">Try Again</Link>
                    </div>
                )}

                {/* Completed: Show Grade Breakdown */}
                {submission.status === 'completed' && submission.grade_result && (
                    <GradeBreakdown
                        result={submission.grade_result}
                        assignmentType={submission.assignment_type}
                    />
                )}
            </div>
        </div>
    );
}
