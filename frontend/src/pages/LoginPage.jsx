import { useState } from 'react';
import { useNavigate, Link, useLocation } from 'react-router-dom';
import { Loader2, LogIn } from 'lucide-react';
import { useAuth } from '../context/AuthContext';

export default function LoginPage() {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const { login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      await login(email, password);
      navigate(location.state?.from?.pathname || '/', { replace: true });
    } catch (err) {
      setError(err.message);
    }
    setLoading(false);
  };

  return (
    <div className="auth-page">
      <div className="auth-page__mark">AH</div>
      <header className="auth-page__header">
        <h2>Welcome back</h2>
        <p>Log in to AspireHub.</p>
      </header>

      <form onSubmit={handleSubmit} className="auth-card">
        <input
          className="input-box"
          type="email"
          placeholder="Email"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          required
        />
        <input
          className="input-box"
          type="password"
          placeholder="Password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          required
        />
        {error && <div className="auth-card__error">{error}</div>}
        <button type="submit" className="auth-card__submit" disabled={loading}>
          {loading ? <Loader2 size={18} className="spin" /> : <LogIn size={18} />}
          <span>Log in</span>
        </button>
      </form>

      <p className="auth-page__switch">
        No account yet? <Link to="/register">Register</Link>
      </p>
    </div>
  );
}
