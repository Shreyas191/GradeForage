/**
 * Submission card component for the dashboard grid.
 * Shows assignment name, status badge, grade, and submission date.
 */
import { useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import './SubmissionCard.css';

export default function SubmissionCard({ submission, index }) {
    const navigate = useNavigate();
    const result = submission.grade_result;

    const formatDate = (dateStr) => {
        const d = new Date(dateStr);
        return d.toLocaleDateString('en-US', {
            month: 'short',
            day: 'numeric',
            hour: '2-digit',
            minute: '2-digit',
        });
    };

    return (
        <motion.div
            className="submission-card glass-card"
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: index * 0.05, duration: 0.3 }}
            onClick={() => navigate(`/result/${submission.id}`)}
            role="button"
            tabIndex={0}
            id={`submission-card-${submission.id}`}
        >
            <div className="card-header">
                <h3 className="card-title">{submission.assignment_title}</h3>
                <span className={`badge badge-${submission.status}`}>
                    {submission.status === 'processing' && <span className="spinner" style={{ width: 12, height: 12, borderWidth: 2 }} />}
                    {submission.status}
                </span>
            </div>

            <div className="card-meta">
                <span className="meta-type">{submission.assignment_type}</span>
                <span className="meta-date">{formatDate(submission.submitted_at)}</span>
            </div>

            {submission.status === 'completed' && result && (
                <div className="card-result">
                    <div className={`grade-badge grade-${result.letter_grade}`}>
                        {result.letter_grade}
                    </div>
                    <div className="result-details">
                        <span className="result-score">{result.final_grade}%</span>
                        {result.plagiarism_flag && (
                            <span className="plagiarism-flag">⚠ Plagiarism Flagged</span>
                        )}
                    </div>
                </div>
            )}

            {submission.status === 'failed' && (
                <div className="card-error">
                    <span>❌ Grading failed</span>
                </div>
            )}

            {submission.status === 'pending' && (
                <div className="card-pending">
                    <span>⏳ Waiting in queue...</span>
                </div>
            )}

            {submission.status === 'processing' && (
                <div className="card-processing">
                    <div className="spinner" />
                    <span>Grading in progress...</span>
                </div>
            )}
        </motion.div>
    );
}
