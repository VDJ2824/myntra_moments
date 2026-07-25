import { createContext, useContext, useEffect, useState } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { apiClient } from '../api/client';
import { useToast } from '../components/ToastProvider';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState('');
  const navigate = useNavigate();
  const location = useLocation();
  const { showToast } = useToast();

  useEffect(() => {
    let ignore = false;

    async function restoreSession() {
      try {
        const response = await apiClient.getCurrentUser();
        if (!ignore) {
          setUser(response.data.user);
          setError('');
        }
      } catch (requestError) {
        if (!ignore) {
          setUser(null);
          if (requestError.status !== 401) {
            setError(requestError.message);
          }
        }
      } finally {
        if (!ignore) {
          setIsLoading(false);
        }
      }
    }

    restoreSession();

    return () => {
      ignore = true;
    };
  }, []);

  async function register(formData) {
    await apiClient.register(formData);
    const restored = await apiClient.getCurrentUser();
    setUser(restored.data.user);
    setError('');
    showToast('Account created. Your session is now active.', 'success');
    navigate('/', { replace: true, state: { from: location.pathname } });
    return restored.data.user;
  }

  async function login(formData) {
    await apiClient.login(formData);
    const restored = await apiClient.getCurrentUser();
    setUser(restored.data.user);
    setError('');
    showToast(`Welcome back, ${restored.data.user.name}.`, 'success');
    navigate('/', { replace: true, state: { from: location.pathname } });
    return restored.data.user;
  }

  async function logout() {
    await apiClient.logout();
    setUser(null);
    showToast('Signed out successfully.', 'success');
    navigate('/login', { replace: true });
  }

  async function refreshSession() {
    const response = await apiClient.getCurrentUser();
    setUser(response.data.user);
    return response.data.user;
  }

  return (
    <AuthContext.Provider
      value={{
        user,
        isLoading,
        error,
        isAuthenticated: Boolean(user),
        register,
        login,
        logout,
        refreshSession
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within AuthProvider.');
  }

  return context;
}
