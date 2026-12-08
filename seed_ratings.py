from backend.Mongo import songs_collection, users_collection
from backend.ratings import rate  # adjust import path if rate() is in another file

# 1. Grab your test user (or use your specific user ID string)
user = users_collection.find_one()
user_id = str(user["_id"])
print(f"Adding ratings for user: {user.get('username')} ({user_id})")

# 2. Grab up to 3 existing songs from songs_collection
songs = list(songs_collection.find().limit(3))

if not songs:
    # Fallback: insert 2 sample songs if songs_collection is empty
    sample_songs = [
        {"_id": "test_track_1", "track_name": "Midnight City", "artist_name": "M83"},
        {"_id": "test_track_2", "track_name": "Let It Happen", "artist_name": "Tame Impala"},
    ]
    songs_collection.insert_many(sample_songs)
    songs = sample_songs

# 3. Rate each song using your rate() function
test_scores = [5, 4, 5]
for song, score in zip(songs, test_scores):
    result = rate(user_id, song["_id"], score)
    print(f"Rated '{result['track_name']}' -> {score}/5 (avg: {result['average_rating']})")