import { Navigate, useLocation } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import StatusView from './StatusView';

export default function ProtectedRoute({ children, requireAdmin = false }) {
  const { isAuthenticated, isLoading, error, user } = useAuth();
  const location = useLocation();

  if (isLoading) {
    return <StatusView title="Restoring your session" message="Checking for an active Myntra Moments session." />;
  }

  if (error) {
    return <StatusView title="Connection issue" message={error} tone="error" />;
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" replace state={{ from: location.pathname }} />;
  }

  if (requireAdmin && user?.role !== 'ADMIN') {
    return (
      <StatusView
        title="Admin access only"
        message="This area is restricted to Myntra Moments admins."
        tone="error"
      />
    );
  }

  return children;
}
