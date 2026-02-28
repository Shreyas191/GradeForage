/**
 * Detailed grade breakdown component for the result page.
 * Shows all grading metrics in a visual layout.
 */
import { motion } from 'framer-motion';
import './GradeBreakdown.css';

export default function GradeBreakdown({ result, assignmentType }) {
    const feedback = result.feedback || {};

    return (
        <div className="grade-breakdown">
            {/* Overall Grade Header */}
            <motion.div
                className="grade-overview glass-card"
                initial={{ opacity: 0, scale: 0.95 }}
                animate={{ opacity: 1, scale: 1 }}
                transition={{ duration: 0.4 }}
            >
                <div className={`grade-badge-lg grade-${result.letter_grade}`}>
                    {result.letter_grade}
                </div>
                <div className="overview-details">
                    <h2>{result.final_grade}%</h2>
                    <p>Final Score</p>
                    {result.plagiarism_flag && (
                        <div className="plagiarism-alert">
                            ⚠️ This submission has been flagged for potential plagiarism
                        </div>
                    )}
                </div>
                <div className="overview-meta">
                    <span>Processed in {result.processing_time}s</span>
                </div>
            </motion.div>

            {/* Metrics Grid */}
            <div className="metrics-grid">
                {/* Similarity Score */}
                <motion.div
                    className="metric-card glass-card"
                    initial={{ opacity: 0, y: 20 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: 0.1 }}
                >
                    <div className="metric-header">
                        <span className="metric-icon">📊</span>
                        <h3>Similarity Score</h3>
                    </div>
                    <div className="metric-value">{result.similarity_score}%</div>
                    <div className="metric-bar">
                        <div
                            className="metric-bar-fill similarity"
                            style={{ width: `${Math.min(result.similarity_score, 100)}%` }}
                        />
                    </div>
                </motion.div>

                {/* Test Cases (code only) */}
                {assignmentType === 'code' && (
                    <motion.div
                        className="metric-card glass-card"
                        initial={{ opacity: 0, y: 20 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ delay: 0.15 }}
                    >
                        <div className="metric-header">
                            <span className="metric-icon">🧪</span>
                            <h3>Test Cases</h3>
                        </div>
                        <div className="metric-value">{result.test_case_score}%</div>
                        <div className="metric-bar">
                            <div
                                className="metric-bar-fill tests"
                                style={{ width: `${Math.min(result.test_case_score, 100)}%` }}
                            />
                        </div>
                        {feedback.test_cases && (
                            <div className="metric-detail">
                                {feedback.test_cases.passed}/{feedback.test_cases.total} passed
                            </div>
                        )}
                    </motion.div>
                )}

                {/* Structural Score (code only) */}
                {assignmentType === 'code' && (
                    <motion.div
                        className="metric-card glass-card"
                        initial={{ opacity: 0, y: 20 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ delay: 0.2 }}
                    >
                        <div className="metric-header">
                            <span className="metric-icon">🏗️</span>
                            <h3>Structural Match</h3>
                        </div>
                        <div className="metric-value">{result.structural_score}%</div>
                        <div className="metric-bar">
                            <div
                                className="metric-bar-fill structure"
                                style={{ width: `${Math.min(result.structural_score, 100)}%` }}
                            />
                        </div>
                    </motion.div>
                )}

                {/* Text Analysis Metrics */}
                {assignmentType === 'text' && feedback.tfidf_cosine_similarity !== undefined && (
                    <>
                        <motion.div
                            className="metric-card glass-card"
                            initial={{ opacity: 0, y: 20 }}
                            animate={{ opacity: 1, y: 0 }}
                            transition={{ delay: 0.15 }}
                        >
                            <div className="metric-header">
                                <span className="metric-icon">🔍</span>
                                <h3>TF-IDF Cosine</h3>
                            </div>
                            <div className="metric-value">{feedback.tfidf_cosine_similarity}%</div>
                            <div className="metric-bar">
                                <div
                                    className="metric-bar-fill tfidf"
                                    style={{ width: `${Math.min(feedback.tfidf_cosine_similarity, 100)}%` }}
                                />
                            </div>
                        </motion.div>

                        <motion.div
                            className="metric-card glass-card"
                            initial={{ opacity: 0, y: 20 }}
                            animate={{ opacity: 1, y: 0 }}
                            transition={{ delay: 0.2 }}
                        >
                            <div className="metric-header">
                                <span className="metric-icon">✏️</span>
                                <h3>Levenshtein</h3>
                            </div>
                            <div className="metric-value">{feedback.levenshtein_similarity}%</div>
                            <div className="metric-bar">
                                <div
                                    className="metric-bar-fill levenshtein"
                                    style={{ width: `${Math.min(feedback.levenshtein_similarity, 100)}%` }}
                                />
                            </div>
                        </motion.div>

                        <motion.div
                            className="metric-card glass-card"
                            initial={{ opacity: 0, y: 20 }}
                            animate={{ opacity: 1, y: 0 }}
                            transition={{ delay: 0.25 }}
                        >
                            <div className="metric-header">
                                <span className="metric-icon">🔑</span>
                                <h3>Keyword Coverage</h3>
                            </div>
                            <div className="metric-value">{feedback.keyword_coverage}%</div>
                            <div className="metric-bar">
                                <div
                                    className="metric-bar-fill keywords"
                                    style={{ width: `${Math.min(feedback.keyword_coverage, 100)}%` }}
                                />
                            </div>
                            {feedback.missing_keywords?.length > 0 && (
                                <div className="missing-keywords">
                                    <span className="label">Missing:</span>
                                    {feedback.missing_keywords.slice(0, 10).map((kw, i) => (
                                        <span key={i} className="keyword-chip">{kw}</span>
                                    ))}
                                </div>
                            )}
                        </motion.div>
                    </>
                )}
            </div>

            {/* Test Case Details (code only) */}
            {assignmentType === 'code' && feedback.test_cases?.details?.length > 0 && (
                <motion.div
                    className="test-details glass-card"
                    initial={{ opacity: 0, y: 20 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: 0.3 }}
                >
                    <h3>Test Case Details</h3>
                    <div className="test-list">
                        {feedback.test_cases.details.map((tc, i) => (
                            <div key={i} className={`test-item ${tc.passed ? 'passed' : 'failed'}`}>
                                <span className="test-status">{tc.passed ? '✅' : '❌'}</span>
                                <div className="test-info">
                                    <span className="test-name">Test #{tc.test_case || i + 1}</span>
                                    {tc.error && <span className="test-error">{tc.error}</span>}
                                    {!tc.error && !tc.passed && (
                                        <div className="test-diff">
                                            <div><strong>Expected:</strong> {tc.expected}</div>
                                            <div><strong>Got:</strong> {tc.actual}</div>
                                        </div>
                                    )}
                                </div>
                            </div>
                        ))}
                    </div>
                </motion.div>
            )}

            {/* Grade Explanation */}
            {feedback.grade_explanation && (
                <motion.div
                    className="explanation glass-card"
                    initial={{ opacity: 0, y: 20 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: 0.35 }}
                >
                    <h3>📐 How Your Grade Was Calculated</h3>
                    <p className="explanation-text">{feedback.grade_explanation}</p>
                </motion.div>
            )}
        </div>
    );
}
