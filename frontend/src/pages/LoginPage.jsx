/**
 * LoginPage — Authentication with login/register toggle.
 * Clean dark-themed design with gradient accents.
 */
import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { motion, AnimatePresence } from 'framer-motion';
import toast from 'react-hot-toast';
import { useAuth } from '../context/AuthContext';
import './LoginPage.css';

export default function LoginPage() {
    const [isRegister, setIsRegister] = useState(false);
    const [form, setForm] = useState({
        email: '',
        password: '',
        username: '',
        role: 'student',
    });
    const [loading, setLoading] = useState(false);
    const { login, register } = useAuth();
    const navigate = useNavigate();

    const handleChange = (e) => {
        setForm({ ...form, [e.target.name]: e.target.value });
    };

    const handleSubmit = async (e) => {
        e.preventDefault();
        setLoading(true);
        try {
            if (isRegister) {
                await register(form.username, form.email, form.password, form.role);
                toast.success('Account created! Please log in.');
                setIsRegister(false);
            } else {
                await login(form.email, form.password);
                toast.success('Welcome back!');
                navigate('/');
            }
        } catch (err) {
            const msg = err.response?.data?.detail ||
                err.response?.data?.email?.[0] ||
                err.response?.data?.password?.[0] ||
                'Something went wrong';
            toast.error(msg);
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className="login-page">
            <div className="login-bg">
                <div className="bg-orb orb-1" />
                <div className="bg-orb orb-2" />
                <div className="bg-orb orb-3" />
            </div>

            <motion.div
                className="login-container"
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.5 }}
            >
                <div className="login-header">
                    <span className="login-icon">⚡</span>
                    <h1>AutoGrader</h1>
                    <p>Intelligent automated assignment grading</p>
                </div>

                <div className="login-card glass-card">
                    <div className="tab-switcher">
                        <button
                            className={`tab ${!isRegister ? 'active' : ''}`}
                            onClick={() => setIsRegister(false)}
                            type="button"
                        >
                            Sign In
                        </button>
                        <button
                            className={`tab ${isRegister ? 'active' : ''}`}
                            onClick={() => setIsRegister(true)}
                            type="button"
                        >
                            Register
                        </button>
                    </div>

                    <form onSubmit={handleSubmit} className="login-form">
                        <AnimatePresence mode="wait">
                            {isRegister && (
                                <motion.div
                                    key="register-fields"
                                    initial={{ opacity: 0, height: 0 }}
                                    animate={{ opacity: 1, height: 'auto' }}
                                    exit={{ opacity: 0, height: 0 }}
                                    transition={{ duration: 0.2 }}
                                >
                                    <div className="form-group">
                                        <label htmlFor="username">Username</label>
                                        <input
                                            id="username"
                                            name="username"
                                            type="text"
                                            className="form-input"
                                            placeholder="Choose a username"
                                            value={form.username}
                                            onChange={handleChange}
                                            required={isRegister}
                                        />
                                    </div>
                                </motion.div>
                            )}
                        </AnimatePresence>

                        <div className="form-group">
                            <label htmlFor="email">Email</label>
                            <input
                                id="email"
                                name="email"
                                type="email"
                                className="form-input"
                                placeholder="your@email.com"
                                value={form.email}
                                onChange={handleChange}
                                required
                            />
                        </div>

                        <div className="form-group">
                            <label htmlFor="password">Password</label>
                            <input
                                id="password"
                                name="password"
                                type="password"
                                className="form-input"
                                placeholder="••••••••"
                                value={form.password}
                                onChange={handleChange}
                                required
                                minLength={8}
                            />
                        </div>

                        <AnimatePresence mode="wait">
                            {isRegister && (
                                <motion.div
                                    key="role-field"
                                    initial={{ opacity: 0, height: 0 }}
                                    animate={{ opacity: 1, height: 'auto' }}
                                    exit={{ opacity: 0, height: 0 }}
                                    transition={{ duration: 0.2 }}
                                >
                                    <div className="form-group">
                                        <label htmlFor="role">Role</label>
                                        <select
                                            id="role"
                                            name="role"
                                            className="form-input"
                                            value={form.role}
                                            onChange={handleChange}
                                        >
                                            <option value="student">Student</option>
                                            <option value="instructor">Instructor</option>
                                        </select>
                                    </div>
                                </motion.div>
                            )}
                        </AnimatePresence>

                        <button
                            type="submit"
                            className="btn btn-primary btn-full"
                            disabled={loading}
                        >
                            {loading ? (
                                <span className="spinner" style={{ width: 18, height: 18, borderWidth: 2 }} />
                            ) : isRegister ? 'Create Account' : 'Sign In'}
                        </button>
                    </form>
                </div>
            </motion.div>
        </div>
    );
}
