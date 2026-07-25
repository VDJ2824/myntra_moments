import { Link } from 'react-router-dom';
import StatusView from '../components/StatusView';

export default function NotFoundPage() {
  return (
    <StatusView
      title="Page not found"
      message="The page you were looking for doesn’t exist in this build."
      action={
        <Link to="/" className="primary-button inline-link">
          Return home
        </Link>
      }
    />
  );
}
