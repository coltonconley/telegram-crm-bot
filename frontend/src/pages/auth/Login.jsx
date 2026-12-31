import React, { useEffect, useState } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import { Box, Button, TextField, Typography, Paper, Container, Alert, CircularProgress } from '@mui/material';
import { Formik, Form, Field } from 'formik';
import * as Yup from 'yup';
import { getAuthStatus, login, reasonOf, register } from '../../services/apiService';
import { useAuth } from '../../contexts/AuthContext';

const loginSchema = Yup.object({
  email: Yup.string().email('Invalid email address').required('Email is required'),
  password: Yup.string().required('Password is required'),
});
const newAccountSchema = loginSchema.shape({
  password: Yup.string()
    .min(8, 'Use at least 8 characters')
    .max(72, 'Use at most 72 characters')
    .required('Password is required'),
});

export default function Login() {
  const [error, setError] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [mayRegister, setMayRegister] = useState(false);
  const [isNew, setIsNew] = useState(false);
  const navigate = useNavigate();
  const location = useLocation();
  const { signIn } = useAuth();

  useEffect(() => {
    getAuthStatus()
      .then((response) => {
        setMayRegister(response.data.registration_open);
        setIsNew(response.data.registration_open);
      })
      .catch((err) => setError(reasonOf(err, 'The server has a problem. Look at its log.')));
  }, []);

  const handleSubmit = async (values) => {
    setError('');
    setIsSubmitting(true);
    try {
      const response = await (isNew ? register : login)(values.email, values.password);
      const user = await signIn(response.data.access_token);
      navigate(user.telegram_connected ? location.state?.from || '/' : '/telegram-auth', { replace: true });
    } catch (err) {
      setError(reasonOf(err, 'That did not work. Try again.'));
      setIsSubmitting(false);
    }
  };

  return (
    <Container component="main" maxWidth="xs">
      <Box
        sx={{
          marginTop: 8,
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
        }}
      >
        <Paper
          elevation={3}
          sx={{
            p: 4,
            display: 'flex',
            flexDirection: 'column',
            alignItems: 'center',
            width: '100%',
          }}
        >
          <Typography component="h1" variant="h5" gutterBottom>
            {isNew ? 'Create your account' : 'Sign in to Telegram CRM'}
          </Typography>

          {error && (
            <Alert severity="error" sx={{ width: '100%', mb: 2 }}>
              {error}
            </Alert>
          )}

          <Formik
            initialValues={{ email: '', password: '' }}
            validationSchema={isNew ? newAccountSchema : loginSchema}
            onSubmit={handleSubmit}
          >
            {({ errors, touched }) => (
              <Form style={{ width: '100%' }}>
                <Field
                  as={TextField}
                  margin="normal"
                  fullWidth
                  id="email"
                  label="Email Address"
                  name="email"
                  autoComplete="email"
                  autoFocus
                  error={touched.email && Boolean(errors.email)}
                  helperText={touched.email && errors.email}
                />
                <Field
                  as={TextField}
                  margin="normal"
                  fullWidth
                  name="password"
                  label="Password"
                  type="password"
                  id="password"
                  autoComplete={isNew ? 'new-password' : 'current-password'}
                  error={touched.password && Boolean(errors.password)}
                  helperText={touched.password && errors.password}
                />
                <Button
                  type="submit"
                  fullWidth
                  variant="contained"
                  sx={{ mt: 3, mb: 2 }}
                  disabled={isSubmitting}
                >
                  {isSubmitting ? <CircularProgress size={24} /> : isNew ? 'Create account' : 'Sign in'}
                </Button>
                {mayRegister && (
                  <Button fullWidth onClick={() => setIsNew(!isNew)} disabled={isSubmitting}>
                    {isNew ? 'I already have an account' : 'Create an account'}
                  </Button>
                )}
              </Form>
            )}
          </Formik>
        </Paper>
      </Box>
    </Container>
  );
}
