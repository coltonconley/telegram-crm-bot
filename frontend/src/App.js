import React from 'react';
import { Routes, Route, Navigate, useLocation } from 'react-router-dom';
import Box from '@mui/material/Box';

import Login from './pages/auth/Login';
import TelegramAuth from './pages/auth/TelegramAuth';
import Layout from './components/layout/Layout';
import ErrorBoundary from './components/common/ErrorBoundary';
import LoadingSpinner from './components/common/LoadingSpinner';
import Dashboard from './pages/Dashboard';
import MessagesList from './pages/messages/MessagesList';
import MessageDetail from './pages/messages/MessageDetail';
import ContactsList from './pages/contacts/ContactsList';
import ContactDetail from './pages/contacts/ContactDetail';
import NewContact from './pages/contacts/NewContact';
import MLInsights from './pages/ml/MLInsights';
import Settings from './pages/Settings';
import { AuthProvider, useAuth } from './contexts/AuthContext';
import { StatsProvider } from './contexts/StatsContext';

function ProtectedRoute({ children }) {
  const { isAuthenticated } = useAuth();
  const location = useLocation();
  if (!isAuthenticated) {
    return <Navigate to="/login" state={{ from: location }} replace />;
  }
  return children;
}

function Pages() {
  const { loading } = useAuth();
  if (loading) return <LoadingSpinner />;

  return (
    <Box sx={{ display: 'flex' }}>
      <Routes>
        <Route path="/login" element={<Login />} />
        <Route
          path="/telegram-auth"
          element={
            <ProtectedRoute>
              <TelegramAuth />
            </ProtectedRoute>
          }
        />
        <Route
          path="/"
          element={
            <ProtectedRoute>
              <Layout />
            </ProtectedRoute>
          }
        >
          <Route index element={<Dashboard />} />
          <Route path="messages" element={<MessagesList />} />
          <Route path="messages/:id" element={<MessageDetail />} />
          <Route path="contacts" element={<ContactsList />} />
          <Route path="contacts/new" element={<NewContact />} />
          <Route path="contacts/:id" element={<ContactDetail />} />
          <Route path="ml-insights" element={<MLInsights />} />
          <Route path="settings" element={<Settings />} />
        </Route>
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </Box>
  );
}

export default function App() {
  return (
    <ErrorBoundary>
      <AuthProvider>
        <StatsProvider>
          <Pages />
        </StatsProvider>
      </AuthProvider>
    </ErrorBoundary>
  );
}
