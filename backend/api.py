from flask import Flask, jsonify
from recommend import recommend, all_songs
from pathlib import Path
import pandas as pd
from auth import register_auth
import os
import requests

app = Flask(__name__)
register_auth(app)

def get_spotify_token():
    client_id = os.getenv("SPOTIFY_CLIENT_ID")
    client_secret = os.getenv("SPOTIFY_CLIENT_SECRET")

    if not client_id or not client_secret:
        return None

    try:
        response = requests.post(
            "https://accounts.spotify.com/api/token",
            auth=(client_id, client_secret),
            data={"grant_type": "client_credentials"},
            timeout=3,
        )
        response.raise_for_status()
        return response.json().get("access_token")
    except requests.RequestException:
        return None


def get_album_image(track_id, token):
    if not token:
        return None

    try:
        response = requests.get(
            f"https://api.spotify.com/v1/tracks/{track_id}",
            headers={"Authorization": f"Bearer {token}"},
            params={"market": "US"},
            timeout=3,
        )
        response.raise_for_status()
        images = response.json().get("album", {}).get("images", [])
        return images[0]["url"] if images else None
    except requests.RequestException:
        return None

@app.get("/api/recommendations")
def get_recommendations():
    track_ids = recommend(n=6)
    track_ids = recommend(n=6)
    token = get_spotify_token()
    results = []

    for track_id in track_ids:
        song = all_songs[
            all_songs["track_id"] == track_id
        ].iloc[0]

        results.append({
            "id": str(track_id),
            "title": str(song["track_name"]),
            "artist": str(song["artists"]),
            "genre": str(song["track_genre"]),
            "popularity": int(song["popularity"]),
            "albumImage": get_album_image(track_id, token),
            "rating": None
        })

    return jsonify(results)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)