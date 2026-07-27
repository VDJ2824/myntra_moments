import { Navigate, Route, Routes } from 'react-router-dom';
import AppShell from './layout/AppShell';
import ProtectedRoute from './components/ProtectedRoute';
import RegisterPage from './pages/RegisterPage';
import LoginPage from './pages/LoginPage';
import DashboardPage from './pages/DashboardPage';
import MomentsPage from './pages/MomentsPage';
import ProductsPage from './pages/ProductsPage';
import MomentBuilderPage from './pages/MomentBuilderPage';
import SavedMomentsPage from './pages/SavedMomentsPage';
import WishlistPage from './pages/WishlistPage';
import ProfilePage from './pages/ProfilePage';
import AdminPage from './pages/AdminPage';
import NotFoundPage from './pages/NotFoundPage';

export default function App() {
  return (
    <Routes>
      <Route path="/register" element={<RegisterPage />} />
      <Route path="/login" element={<LoginPage />} />
      <Route
        path="/"
        element={
          <ProtectedRoute>
            <AppShell />
          </ProtectedRoute>
        }
      >
        <Route index element={<DashboardPage />} />
        <Route path="moments" element={<MomentsPage />} />
        <Route path="products" element={<ProductsPage />} />
        <Route path="moments/builder" element={<MomentBuilderPage />} />
        <Route path="saved-moments" element={<SavedMomentsPage />} />
        <Route path="wishlist" element={<WishlistPage />} />
        <Route path="profile" element={<ProfilePage />} />
        <Route
          path="admin"
          element={
            <ProtectedRoute requireAdmin>
              <AdminPage />
            </ProtectedRoute>
          }
        />
      </Route>
      <Route path="/home" element={<Navigate to="/" replace />} />
      <Route path="*" element={<NotFoundPage />} />
    </Routes>
  );
}
