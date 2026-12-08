from bson import ObjectId
from flask import Flask, jsonify
from flask_cors import CORS
from backend.Mongo import users_collection, reviews_collection, songs_collection

app = Flask(__name__)
CORS(app, origins=[
    "http://localhost:5173",
    "https://your-frontend-app.vercel.app"
])

@app.route("/api/users/<user_id>", methods=["GET"])
def get_user_profile(user_id):
    user_oid = ObjectId(user_id)
    user = users_collection.find_one({"_id": user_oid})
    if not user:
        return jsonify({"error": "User not found"}), 404

    # 1. Fetch all reviews by this user (sorted newest first)
    user_reviews = list(
        reviews_collection.find({"user_id": user_oid}).sort("updated_at", -1)
    )

    # 2. Fetch all matching songs from songs_collection in one query
    track_ids = [r["track_id"] for r in user_reviews]
    songs = songs_collection.find({"_id": {"$in": track_ids}})
    songs_by_id = {song["_id"]: song for song in songs}

    # 3. Combine review + song info for the frontend
    ratings = []
    for r in user_reviews:
        song = songs_by_id.get(r["track_id"], {})
        artists = song.get("artists", [])
        artist_str = ", ".join(artists) if isinstance(artists, list) and artists else "Unknown Artist"

        ratings.append({
            "id": str(r["_id"]),
            "track_id": r["track_id"],
            "track_name": song.get("track_name", "Unknown Track"),
            "artist": artist_str,
            "rating": r["rating"],
            "average_rating": round(song.get("average_rating", 0), 2),
        })

    return jsonify({
        "id": str(user["_id"]),
        "username": user.get("username"),
        "email": user.get("email"),
        "created_at": user.get("created_at").isoformat() if user.get("created_at") else None,
        "ratings": ratings,
    })

if __name__ == "__main__":
    app.run(debug=True, port=5001)