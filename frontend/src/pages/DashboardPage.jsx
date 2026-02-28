/**
 * DashboardPage — Shows submission history with real-time WebSocket updates.
 * Submissions auto-update when grading completes.
 */
import { useState, useEffect, useRef, useCallback } from 'react';
import { Link } from 'react-router-dom';
import { motion } from 'framer-motion';
import toast from 'react-hot-toast';
import api from '../api/axios';
import { useAuth } from '../context/AuthContext';
import SubmissionCard from '../components/SubmissionCard';
import './DashboardPage.css';

export default function DashboardPage() {
    const [submissions, setSubmissions] = useState([]);
    const [loading, setLoading] = useState(true);
    const { user } = useAuth();
    const wsRef = useRef(null);

    const fetchSubmissions = useCallback(async () => {
        try {
            const { data } = await api.get('/submissions/list/');
            setSubmissions(data.results || data);
        } catch (err) {
            toast.error('Failed to load submissions');
        } finally {
            setLoading(false);
        }
    }, []);

    // Fetch submissions on mount
    useEffect(() => {
        fetchSubmissions();
    }, [fetchSubmissions]);

    // WebSocket connection for real-time grading updates
    useEffect(() => {
        if (!user) return;

        const wsProtocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
        const wsUrl = `${wsProtocol}//${window.location.host}/ws/grading/`;

        const connect = () => {
            const ws = new WebSocket(wsUrl);

            ws.onopen = () => {
                console.log('WebSocket connected for grading updates');
            };

            ws.onmessage = (event) => {
                const data = JSON.parse(event.data);
                if (data.type === 'grading_update') {
                    // Update the submission in state
                    setSubmissions((prev) =>
                        prev.map((sub) => {
                            if (sub.id === data.submission_id) {
                                return {
                                    ...sub,
                                    status: data.status,
                                    grade_result: data.status === 'completed'
                                        ? {
                                            ...sub.grade_result,
                                            final_grade: data.final_grade,
                                            letter_grade: data.letter_grade,
                                            plagiarism_flag: data.plagiarism_flag,
                                        }
                                        : sub.grade_result,
                                };
                            }
                            return sub;
                        })
                    );

                    if (data.status === 'completed') {
                        toast.success(
                            `"${data.assignment_title}" graded: ${data.letter_grade} (${data.final_grade}%)`,
                            { duration: 5000 }
                        );
                        // Refresh to get full grade result
                        fetchSubmissions();
                    } else if (data.status === 'failed') {
                        toast.error(`Grading failed for "${data.assignment_title}"`);
                    }
                }
            };

            ws.onclose = () => {
                console.log('WebSocket disconnected, reconnecting in 3s...');
                setTimeout(connect, 3000);
            };

            ws.onerror = () => {
                ws.close();
            };

            wsRef.current = ws;
        };

        connect();

        return () => {
            if (wsRef.current) {
                wsRef.current.close();
            }
        };
    }, [user, fetchSubmissions]);

    // Count stats
    const stats = {
        total: submissions.length,
        completed: submissions.filter((s) => s.status === 'completed').length,
        pending: submissions.filter((s) => s.status === 'pending' || s.status === 'processing').length,
        avgGrade: submissions
            .filter((s) => s.grade_result?.final_grade)
            .reduce((acc, s, _, arr) => acc + s.grade_result.final_grade / arr.length, 0),
    };

    return (
        <div className="page">
            <div className="container">
                <div className="page-header">
                    <h1>Dashboard</h1>
                    <p>Track your submissions and grading results</p>
                </div>

                {/* Stats Cards */}
                <div className="stats-grid">
                    <motion.div
                        className="stat-card glass-card"
                        initial={{ opacity: 0, y: 10 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ delay: 0.05 }}
                    >
                        <span className="stat-value">{stats.total}</span>
                        <span className="stat-label">Total Submissions</span>
                    </motion.div>
                    <motion.div
                        className="stat-card glass-card"
                        initial={{ opacity: 0, y: 10 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ delay: 0.1 }}
                    >
                        <span className="stat-value text-green">{stats.completed}</span>
                        <span className="stat-label">Completed</span>
                    </motion.div>
                    <motion.div
                        className="stat-card glass-card"
                        initial={{ opacity: 0, y: 10 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ delay: 0.15 }}
                    >
                        <span className="stat-value text-yellow">{stats.pending}</span>
                        <span className="stat-label">In Progress</span>
                    </motion.div>
                    <motion.div
                        className="stat-card glass-card"
                        initial={{ opacity: 0, y: 10 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ delay: 0.2 }}
                    >
                        <span className="stat-value text-blue">{stats.avgGrade.toFixed(1)}%</span>
                        <span className="stat-label">Avg Grade</span>
                    </motion.div>
                </div>

                {/* Submissions Grid */}
                {loading ? (
                    <div className="loading-center">
                        <div className="spinner spinner-lg" />
                        <p>Loading submissions...</p>
                    </div>
                ) : submissions.length === 0 ? (
                    <div className="empty-state glass-card">
                        <span className="empty-icon">📝</span>
                        <h2>No submissions yet</h2>
                        <p>Upload your first assignment to get started</p>
                        <Link to="/upload" className="btn btn-primary">
                            Upload Assignment
                        </Link>
                    </div>
                ) : (
                    <div className="submissions-grid">
                        {submissions.map((sub, i) => (
                            <SubmissionCard key={sub.id} submission={sub} index={i} />
                        ))}
                    </div>
                )}
            </div>
        </div>
    );
}
