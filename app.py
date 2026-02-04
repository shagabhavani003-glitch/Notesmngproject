


from flask import Flask, render_template, request, redirect, session, flash, url_for
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash
import smtplib
from email.message import EmailMessage
import secrets
from datetime import datetime, timedelta

app = Flask(__name__)
app.secret_key = "myverysecretkey"

DB_NAME = "notes.db"

# ---------------- DB Connection ----------------
def get_db_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row   # dict-like access
    return conn

# ---------------- Email Config ----------------
EMAIL_ADDRESS = "shagabhavani003@gmail.com"
EMAIL_PASSWORD = "hoql mbbq cfox wpnn"

def send_reset_email(to_email, reset_link):
    msg = EmailMessage()
    msg['Subject'] = "Reset Your Password - Notes App"
    msg['From'] = EMAIL_ADDRESS
    msg['To'] = to_email
    msg.set_content(f"""
Hello,

Click the link below to reset your password:
{reset_link}

This link is valid for 15 minutes.

Regards,
Notes App Team
""")
    with smtplib.SMTP_SSL('smtp.gmail.com', 465) as smtp:
        smtp.login(EMAIL_ADDRESS, EMAIL_PASSWORD)
        smtp.send_message(msg)

# ---------------- Home ----------------
@app.route('/')
def home():
    return render_template('home.html')

# ---------------- About ----------------
@app.route('/about')
def about():
    return render_template('about.html')

# ---------------- Contact ----------------
@app.route('/contact')
def contact():
    return render_template('contact.html')

# ---------------- Dashboard ----------------
@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        flash("Please login first.", "warning")
        return redirect('/login')
    return render_template('dashboard.html')

# ---------------- Register ----------------
@app.route('/register', methods=['GET','POST'])
def register():
    if request.method == 'POST':
        fname = request.form['first_name']
        lname = request.form['last_name']
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        confirm = request.form['confirm']

        if password != confirm:
            flash("Passwords do not match", "danger")
            return redirect('/register')

        hashed_pw = generate_password_hash(password)

        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO users(first_name,last_name,username,email,password)
            VALUES(?,?,?,?,?)
        """,(fname,lname,username,email,hashed_pw))
        conn.commit()
        conn.close()

        flash("Registration successful. Please login.", "success")
        return redirect('/login')

    return render_template('register.html')

# ---------------- Login ----------------
@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT * FROM users WHERE username=?", (username,))
        user = cur.fetchone()
        conn.close()

        if user and check_password_hash(user['password'], password):
            session['user_id'] = user['id']
            session['username'] = user['username']
            return redirect('/dashboard')
        else:
            flash("Invalid login credentials", "danger")

    return render_template('login.html')

# ---------------- Forgot Password ----------------
@app.route('/forgot-password', methods=['GET','POST'])
def forgot_password():
    if request.method == 'POST':
        email = request.form['email']
        token = secrets.token_urlsafe(32)
        expiry = datetime.now() + timedelta(minutes=15)

        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("""
            UPDATE users SET reset_token=?, reset_expiry=? WHERE email=?
        """,(token, expiry, email))
        conn.commit()
        conn.close()

        reset_link = url_for('reset_password', token=token, _external=True)
        send_reset_email(email, reset_link)

        flash("Password reset link sent to your email.", "info")
        return redirect('/login')

    return render_template('forgot_password.html')

# ---------------- Reset Password ----------------
@app.route('/reset-password/<token>', methods=['GET','POST'])
def reset_password(token):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT * FROM users
        WHERE reset_token=? AND reset_expiry > ?
    """,(token, datetime.now()))
    user = cur.fetchone()

    if not user:
        conn.close()
        flash("Invalid or expired link", "danger")
        return redirect('/login')

    if request.method == 'POST':
        new_pw = generate_password_hash(request.form['password'])
        cur.execute("""
            UPDATE users
            SET password=?, reset_token=NULL, reset_expiry=NULL
            WHERE id=?
        """,(new_pw, user['id']))
        conn.commit()
        conn.close()
        flash("Password reset successful", "success")
        return redirect('/login')

    conn.close()
    return render_template('reset_password.html')

# ---------------- Logout ----------------
@app.route('/logout')
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect('/login')

# ---------------- Add Note ----------------
@app.route('/addnote', methods=['GET','POST'])
def addnote():
    if 'user_id' not in session:
        flash("Please login first.", "warning")
        return redirect('/login')

    if request.method == 'POST':
        title = request.form['title'].strip()
        content = request.form['content'].strip()
        user_id = session['user_id']

        if not title or not content:
            flash("Title and content cannot be empty.", "danger")
            return redirect('/addnote')

        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO notes (title, content, user_id, created_at)
            VALUES (?, ?, ?, ?)
        """,(title, content, user_id, datetime.now()))
        conn.commit()
        conn.close()

        flash("Note added successfully.", "success")
        return redirect('/viewall')

    return render_template('addnote.html')

# ---------------- View All Notes ----------------

@app.route('/viewnote/<int:note_id>')
def viewnote(note_id):
    conn = sqlite3.connect('database.db')
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    cur.execute("SELECT * FROM notes WHERE id = ?", (note_id,))
    note = cur.fetchone()

    conn.close()
    return render_template('viewnote.html', note=note)









@app.route('/viewall')
def viewall():
    if 'user_id' not in session:
        return redirect('/login')

    user_id = session['user_id']
    search = request.args.get('q')

    conn = get_db_connection()
    cur = conn.cursor()

    if search:
        cur.execute("""
            SELECT id, title, content, created_at
            FROM notes
            WHERE user_id=?
            AND (title LIKE ? OR content LIKE ?)
            ORDER BY created_at DESC
        """,(user_id, f"%{search}%", f"%{search}%"))
    else:
        cur.execute("""
            SELECT id, title, content, created_at
            FROM notes
            WHERE user_id=?
            ORDER BY created_at DESC
        """,(user_id,))

    notes = cur.fetchall()
    conn.close()
    return render_template('viewnotes.html', notes=notes)

# ---------------- Single Note ----------------
@app.route('/viewnotes/<int:note_id>')
def viewnotes(note_id):
    if 'user_id' not in session:
        return redirect('/login')

    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT id, title, content, created_at
        FROM notes WHERE id=? AND user_id=?
    """,(note_id, session['user_id']))
    note = cur.fetchone()
    conn.close()

    if not note:
        flash("You don't have access to this note.", "danger")
        return redirect('/viewall')

    return render_template('singlenote.html', note=note)

# ---------------- Update Note ----------------
@app.route('/updatenote/<int:note_id>', methods=['GET','POST'])
def updatenote(note_id):
    if 'user_id' not in session:
        return redirect('/login')

    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT id, title, content
        FROM notes WHERE id=? AND user_id=?
    """,(note_id, session['user_id']))
    note = cur.fetchone()

    if not note:
        conn.close()
        flash("You are not authorized to edit this note.", "danger")
        return redirect('/viewall')

    if request.method == 'POST':
        title = request.form['title'].strip()
        content = request.form['content'].strip()

        cur.execute("""
            UPDATE notes SET title=?, content=?
            WHERE id=? AND user_id=?
        """,(title, content, note_id, session['user_id']))
        conn.commit()
        conn.close()
        flash("Note updated successfully.", "success")
        return redirect('/viewall')

    conn.close()
    return render_template('updatenote.html', note=note)

# ---------------- Delete Note ----------------
@app.route('/deletenote/<int:note_id>', methods=['POST'])
def deletenote(note_id):
    if 'user_id' not in session:
        return redirect('/login')

    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM notes WHERE id=? AND user_id=?",
                (note_id, session['user_id']))
    conn.commit()
    conn.close()

    flash("Note deleted.", "info")
    return redirect('/viewall')

# ---------------- Run App ----------------
if __name__ == '__main__':
    app.run(debug=True)
