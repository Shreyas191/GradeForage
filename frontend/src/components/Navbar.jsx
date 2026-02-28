/**
 * Navigation bar with user info, role badge, and navigation links.
 */
import { Link, useLocation } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import './Navbar.css';

export default function Navbar() {
    const { user, logout, isInstructor } = useAuth();
    const location = useLocation();

    const isActive = (path) => location.pathname === path;

    return (
        <nav className="navbar">
            <div className="navbar-inner container">
                <Link to="/" className="navbar-brand">
                    <span className="brand-icon">⚡</span>
                    <span className="brand-text">AutoGrader</span>
                </Link>

                <div className="navbar-links">
                    <Link
                        to="/"
                        className={`nav-link ${isActive('/') ? 'active' : ''}`}
                    >
                        Dashboard
                    </Link>
                    <Link
                        to="/upload"
                        className={`nav-link ${isActive('/upload') ? 'active' : ''}`}
                    >
                        Upload
                    </Link>
                </div>

                <div className="navbar-user">
                    <div className="user-info">
                        <span className="user-name">{user?.username}</span>
                        <span className={`role-badge ${isInstructor ? 'instructor' : 'student'}`}>
                            {user?.role}
                        </span>
                    </div>
                    <button onClick={logout} className="btn-logout">
                        Logout
                    </button>
                </div>
            </div>
        </nav>
    );
}
