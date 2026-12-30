import React, { useState } from 'react';
import { Box, Button, TextField, Grid, CircularProgress, Alert } from '@mui/material';
import { Save as SaveIcon } from '@mui/icons-material';
import { createContact, reasonOf } from '../../services/apiService';

export default function ContactForm({ onSuccess }) {
  const [formData, setFormData] = useState({
    telegram_id: '',
    display_name: '',
    username: '',
    phone_number: '',
    first_name: '',
    last_name: '',
    additional_info: '',
  });

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleChange = (e) => {
    const { name, value } = e.target;
    setFormData((prev) => ({
      ...prev,
      [name]: value,
    }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError('');

    try {
      const values = Object.fromEntries(Object.entries(formData).map(([k, v]) => [k, v.trim() || null]));
      const response = await createContact({ ...values, telegram_id: Number(values.telegram_id) });
      onSuccess(response.data);
    } catch (err) {
      setError(reasonOf(err, 'The contact could not be saved. Try again.'));
    } finally {
      setLoading(false);
    }
  };

  return (
    <Box component="form" onSubmit={handleSubmit}>
      {error && (
        <Alert severity="error" sx={{ mb: 2 }}>
          {error}
        </Alert>
      )}

      <Grid container spacing={2}>
        <Grid item xs={12} sm={6}>
          <TextField
            required
            fullWidth
            label="Telegram ID"
            name="telegram_id"
            value={formData.telegram_id}
            onChange={handleChange}
            disabled={loading}
            inputProps={{ inputMode: 'numeric', pattern: '[0-9]+' }}
            helperText="The number of the account, not the phone number"
          />
        </Grid>

        <Grid item xs={12} sm={6}>
          <TextField
            fullWidth
            label="Display Name"
            name="display_name"
            value={formData.display_name}
            onChange={handleChange}
            disabled={loading}
          />
        </Grid>

        <Grid item xs={12} sm={6}>
          <TextField
            fullWidth
            label="Username"
            name="username"
            value={formData.username}
            onChange={handleChange}
            disabled={loading}
          />
        </Grid>

        <Grid item xs={12} sm={6}>
          <TextField
            fullWidth
            label="Phone Number"
            name="phone_number"
            value={formData.phone_number}
            onChange={handleChange}
            disabled={loading}
          />
        </Grid>

        <Grid item xs={12} sm={6}>
          <TextField
            fullWidth
            label="First Name"
            name="first_name"
            value={formData.first_name}
            onChange={handleChange}
            disabled={loading}
          />
        </Grid>

        <Grid item xs={12} sm={6}>
          <TextField
            fullWidth
            label="Last Name"
            name="last_name"
            value={formData.last_name}
            onChange={handleChange}
            disabled={loading}
          />
        </Grid>

        <Grid item xs={12}>
          <TextField
            fullWidth
            label="Additional Information"
            name="additional_info"
            value={formData.additional_info}
            onChange={handleChange}
            multiline
            rows={4}
            disabled={loading}
          />
        </Grid>
      </Grid>

      <Box mt={3} display="flex" justifyContent="flex-end">
        <Button
          type="submit"
          variant="contained"
          startIcon={loading ? <CircularProgress size={20} /> : <SaveIcon />}
          disabled={loading}
        >
          {loading ? 'Saving...' : 'Create Contact'}
        </Button>
      </Box>
    </Box>
  );
}
