import sampleAlbum from './assets/albumCoverPH.svg'
import logo from './assets/auditoMain.svg'
import { useEffect, useState } from 'react'
import googleLogo from './assets/google-g.png'
// import UserProfile from './UserProfile'

function MenuBar({ user, onSignOut }) {
    return(
        <header className="site-header">
            <nav className="navbar" aria-label="Main Navigation">
                <a className="logo-link" href="/">
                    <img className="site-logo" src={logo} alt="Audito Home" />
                </a>
                <a className="nav-link" href="/">HOME</a>
                <a className="nav-link" href="/profile">PROFILE</a>{user ? (
                <button type="button" className="nav-link account-link" onClick={onSignOut}>
                    SIGN OUT
                </button>
            ) : (
                <a className="nav-link account-link" href="/signin">SIGN IN</a>
            )}
            </nav>
        </header>
    )
}

function SongCard({ song }) {
    return (
        <article className="song-card">
            <img
                className="album-image"
                src={song.albumImage || sampleAlbum}
                alt={`${song.title} album cover`}
            />

            <div className="song-info">
                <h2>
                    <a className="song-title-link" href={`/songs/${encodeURIComponent(song.id)}`}>
                        {song.title}
                    </a>
                </h2>
                <p className="song-artist">
                    <a className="song-artist-link" href={`/artists/${encodeURIComponent(song.artist)}`}>
                        {song.artist}
                    </a>
                    {song.genre && (
                        <a className="song-genre" href={`/genres/${encodeURIComponent(song.genre)}`}>
                            {song.genre}
                        </a>
                    )}
                </p>
                <p className="song-rating">Rating: {song.rating ?? "-"}</p>
            </div>
        </article>
    )
}

function Recommendations() {
    const [songs, setSongs] = useState([])
    const [loading, setLoading] = useState(true)
    const [error, setError] = useState('')

    useEffect(() => {
    const controller = new AbortController()

    async function loadSongs() {
        try {
        const response = await fetch('/api/recommendations', {
            signal: controller.signal,
            cache: 'no-store'
        })

        if (!response.ok) {
            throw new Error('Failed to call data.')
        }

        const data = await response.json()
        setSongs(data)
        } catch (err) {
        if (err.name !== 'AbortError') {
            setError('Failed to call data. Please check PY server.')
        }
        } finally {
        if (!controller.signal.aborted) {
            setLoading(false)
        }
        }
    }

    loadSongs()

    return () => controller.abort()
    }, [])
    return (
        <main className="home">
            <h1>Recommendation</h1>

            {loading && <p>Loading recommendations...</p>}
            {error && <p role="alert">{error}</p>}

            {!loading && !error && songs.length === 0 && (
            <p>No recommendations found.</p>
            )}

            <div className="song-grid">
            {songs.map((song) => (
                <SongCard key={song.id} song={song} />
            ))}
            </div>
        </main>
    )
}

function SignIn() {
    return (
        <main className="home">
            <h1 className="sign-in-title">Sign in to Audito</h1>
            <div className="sign-in-actions">
                <a
                    className="account-action google-sign-in"
                    href="/api/auth/google/start"
                >
                    <img src={googleLogo} alt="" />
                    <span>Continue with Google</span>
                </a>
            </div>
        </main>
    )
}

function Privacy() {
    return (
        <main className="home">
            <h1>Privacy Policy</h1>
            <p>Audito is a student club project. When you sign in with Google, we receive your name, email address, and profile picture. We use them only to create your account and show your ratings and reviews. We don't sell or share your data. To have your data deleted, contact tigheb@bu.edu.</p>
        </main>
    )
}

function Profile({ user }) {
    const [failedAvatarUrl, setFailedAvatarUrl] = useState(null)
    const avatarUrl = user?.avatarUrl
    const initial = Array.from(user?.name?.trim() || 'A')[0].toUpperCase()

    return (
        <main className="home">
            {user ? (
                <div className="profile-header">
                    <div className="profile-avatar profile-page-avatar">
                        {user && (
                                <div className="profile-avatar profile-page-avatar">
                                    {avatarUrl && avatarUrl !== failedAvatarUrl ? (
                                        <img
                                            src={avatarUrl}
                                            alt="Profile photo"
                                            referrerPolicy="no-referrer"
                                            onError={() => setFailedAvatarUrl(avatarUrl)}
                                        />
                                    ) : (
                                        <span aria-label="Profile initial">{initial}</span>
                                    )}
                                </div>
                            )}
                    </div>

                    <div className="profile-info">
                        <h1>{user.name || 'Audito member'}</h1>
                        {user.email && <p>{user.email}</p>}
                    </div>
                </div>
            ) : (
                <h1>Profile Page</h1>
            )}
        </main>
    )
}

/*Actual Page Calling*/
export default function App() {
    const path = window.location.pathname
    const [user, setUser] = useState(null)

    useEffect(() => {
        const controller = new AbortController()

        async function loadSession() {
            try {
                const response = await fetch('/api/auth/session', {
                    signal: controller.signal,
                })
                if (!response.ok) throw new Error('Could not load session')

                const data = await response.json()
                setUser(data.user)
            } catch (error) {
                if (error.name !== 'AbortError') console.error(error)
            }
        }

        loadSession()
        return () => controller.abort()
    }, [])

    async function handleSignOut() {
        try {
            const response = await fetch('/api/auth/logout', { method: 'POST' })
            if (!response.ok) throw new Error('Sign out failed')

            window.location.assign('/')
        } catch (error) {
            console.error(error)
            window.alert('Could not sign out. Please try again.')
        }
    }

    let page = <Recommendations />

    if (path === '/signin') {
        page = <SignIn />
    } else if (path === '/profile') {
        page = <Profile user={user} />
    } else if (path === '/privacy') {
        page = <Privacy />
    }

    return (
        <>
            <MenuBar user={user} onSignOut={handleSignOut}/>
            {page}
        </>
    )
    }