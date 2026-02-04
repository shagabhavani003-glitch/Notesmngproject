CREATE TABLE users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    first_name TEXT NOT NULL,
    last_name TEXT NOT NULL,
    username TEXT NOT NULL UNIQUE,
    email TEXT NOT NULL UNIQUE,
    password TEXT NOT NULL,
    reset_token TEXT,
    reset_expiry TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);


CREATE TABLE notes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,      -- Unique note ID
    title TEXT NOT NULL,                       -- Title of the note
    content TEXT NOT NULL,                     -- Note content
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP, -- Note creation time
    user_id INTEGER NOT NULL,                  -- References the user who owns the note
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);
