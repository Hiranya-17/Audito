import React, { useState, useEffect } from 'react';

const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:5001';

function UserProfile({ userId }) {
  // ... existing state ...

  async function fetchUser() {
    try {
      const response = await fetch(`${API_BASE}/api/users/${userId}`);
      if (!response.ok) throw new Error('User not found');
      const data = await response.json();
      setUser(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    fetchUser();

    fetch(`${API_BASE}/api/songs`)
      .then((res) => res.json())
      .then((data) => {
        setSongs(data);
        if (data.length > 0) setSelectedTrack(data[0].track_id);
      });
  }, [userId]);

  async function handleAddRating(e) {
    e.preventDefault();
    if (!selectedTrack) return;

    const response = await fetch(`${API_BASE}/api/ratings`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        user_id: userId,
        track_id: selectedTrack,
        rating: Number(score),
      }),
    });

    if (response.ok) {
      fetchUser();
    }
  }

  // ... rest of component ...
}

export default UserProfile