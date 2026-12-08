import React, { useState, useEffect } from 'react';

function UserProfile({ userId }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    async function fetchUser() {
      try {
        const response = await fetch(`http://localhost:5001/api/users/${userId}`);
        if (!response.ok) {
          throw new Error('User not found');
        }
        const data = await response.json();
        setUser(data);
      } catch (err) {
        setError(err.message);
      } finally {
        setLoading(false);
      }
    }

    fetchUser();
  }, [userId]);

  if (loading) return <p>Loading profile...</p>;
  if (error) return <p>Error: {error}</p>;
  if (!user) return <p>No user found.</p>;

  const dateJoined = user.created_at
    ? new Date(user.created_at).toLocaleDateString('en-US', {
        year: 'numeric',
        month: 'long',
        day: 'numeric',
      })
    : 'Unknown';

  return (
    <div style={{ padding: '20px', maxWidth: '500px', border: '1px solid #ccc', borderRadius: '8px' }}>
      <h2>{user.username}</h2>
      <p><strong>Date Joined:</strong> {dateJoined}</p>

      <div className="user-ratings" style={{ marginTop: '20px' }}>
        <h3>Rated Songs ({user.ratings?.length || 0})</h3>

        {user.ratings && user.ratings.length > 0 ? (
          <ul>
            {user.ratings.map((item) => (
              <li key={item.id}>
                <strong>{item.track_name}</strong> — {item.artist}{' '}
                <span>({item.rating} / 5 ★)</span>
              </li>
            ))}
          </ul>
        ) : (
          <p>You haven't rated any songs yet.</p>
        )}
      </div>
    </div>
  );
}

export default UserProfile;