import React, { useState } from 'react';
import { Button, CircularProgress } from '@mui/material';
import { Sync as SyncIcon } from '@mui/icons-material';
import NotificationBar from './NotificationBar';
import { useStats } from '../../contexts/StatsContext';
import { reasonOf } from '../../services/apiService';

export default function SyncButton({ onDone = () => {} }) {
  const { syncing, sync } = useStats();
  const [note, setNote] = useState({ open: false, message: '', severity: 'info' });

  const handleSync = async () => {
    try {
      const result = await sync();
      const n = result.new_messages;
      setNote({ open: true, severity: 'success', message: `${n} new ${n === 1 ? 'message' : 'messages'}` });
      onDone();
    } catch (err) {
      setNote({ open: true, severity: 'error', message: reasonOf(err, 'Telegram could not be synced.') });
    }
  };

  return (
    <>
      <Button
        variant="outlined"
        startIcon={syncing ? <CircularProgress size={18} /> : <SyncIcon />}
        onClick={handleSync}
        disabled={syncing}
      >
        {syncing ? 'Syncing...' : 'Sync Telegram'}
      </Button>
      <NotificationBar {...note} onClose={() => setNote((prev) => ({ ...prev, open: false }))} />
    </>
  );
}
