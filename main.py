import sqlite3
import logging
import os
from datetime import datetime
from functools import wraps
from flask import Flask, render_template, render_template_string, g, request, session, redirect, url_for, flash
from werkzeug.security import generate_password_hash, check_password_hash

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize Flask app
app = Flask(__name__)

# Ensure SECRET_KEY is set for production security
secret_key = os.environ.get('SESSION_SECRET')
if not secret_key:
    if __name__ == '__main__':
        # Development mode - generate temporary key
        import secrets
        secret_key = secrets.token_hex(32)
        logger.warning("Using temporary SECRET_KEY for development. Set SESSION_SECRET environment variable for production.")
    else:
        # Production mode - fail fast if no secret key
        logger.error("SESSION_SECRET environment variable is required for production deployment")
        raise RuntimeError("Missing SESSION_SECRET environment variable")

app.config['SECRET_KEY'] = secret_key

# Database configuration
DATABASE = 'pm_job_monitor.db'

def get_db():
    """Get database connection."""
    if 'db' not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.execute('PRAGMA foreign_keys = ON')  # Enable foreign key constraints
        g.db.row_factory = sqlite3.Row
    return g.db

def close_db(error):
    """Close database connection."""
    db = g.pop('db', None)
    if db is not None:
        db.close()

def init_db():
    """Initialize database with required tables."""
    try:
        with sqlite3.connect(DATABASE) as conn:
            conn.execute('PRAGMA foreign_keys = ON')  # Enable foreign key constraints
            cursor = conn.cursor()
            
            # Create user_profiles table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS user_profiles (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE NOT NULL,
                    email TEXT UNIQUE NOT NULL,
                    password_hash TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    is_active BOOLEAN DEFAULT 1
                )
            ''')
            
            # Create user_companies table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS user_companies (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    company_name TEXT NOT NULL,
                    company_url TEXT,
                    industry TEXT,
                    selectors TEXT,
                    is_active BOOLEAN DEFAULT 1,
                    FOREIGN KEY (user_id) REFERENCES user_profiles (id)
                )
            ''')
            
            # Create user_jobs table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS user_jobs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    company_name TEXT NOT NULL,
                    title TEXT NOT NULL,
                    location TEXT,
                    link TEXT,
                    found_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES user_profiles (id)
                )
            ''')
            
            conn.commit()
            logger.info("Database tables created successfully")
            
    except sqlite3.Error as e:
        logger.error(f"Database initialization error: {e}")
        raise

# Register database teardown handler
app.teardown_appcontext(close_db)

# Authentication helper functions
def get_user_by_id(user_id):
    """Get user by ID."""
    db = get_db()
    return db.execute('SELECT * FROM user_profiles WHERE id = ?', (user_id,)).fetchone()

def get_user_by_username_or_email(username_email):
    """Get user by username or email."""
    db = get_db()
    return db.execute(
        'SELECT * FROM user_profiles WHERE username = ? OR email = ?',
        (username_email, username_email)
    ).fetchone()

def login_required(f):
    """Decorator to require login for routes."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to access this page.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

@app.route('/')
def home():
    """Homepage route - redirect to dashboard if logged in, otherwise to login."""
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    else:
        return redirect(url_for('login'))

@app.route('/register', methods=['GET', 'POST'])
def register():
    """User registration route."""
    if request.method == 'POST':
        username = request.form['username'].strip()
        email = request.form['email'].strip().lower()
        password = request.form['password']
        confirm_password = request.form['confirm_password']
        
        # Validation
        if not username or not email or not password:
            flash('All fields are required.', 'error')
            return render_template('register.html')
            
        if len(username) < 3 or len(username) > 50:
            flash('Username must be between 3 and 50 characters.', 'error')
            return render_template('register.html')
            
        if len(password) < 6:
            flash('Password must be at least 6 characters long.', 'error')
            return render_template('register.html')
            
        if password != confirm_password:
            flash('Passwords do not match.', 'error')
            return render_template('register.html')
        
        # Check if user already exists
        if get_user_by_username_or_email(username) or get_user_by_username_or_email(email):
            flash('Username or email already exists.', 'error')
            return render_template('register.html')
        
        # Create new user
        try:
            db = get_db()
            password_hash = generate_password_hash(password)
            cursor = db.cursor()
            cursor.execute(
                'INSERT INTO user_profiles (username, email, password_hash) VALUES (?, ?, ?)',
                (username, email, password_hash)
            )
            db.commit()
            
            flash('Registration successful! Please log in.', 'success')
            logger.info(f"New user registered: {username}")
            return redirect(url_for('login'))
            
        except sqlite3.Error as e:
            logger.error(f"Registration error: {e}")
            flash('Registration failed. Please try again.', 'error')
            return render_template('register.html')
    
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    """User login route."""
    if request.method == 'POST':
        username_email = request.form['username_email'].strip()
        password = request.form['password']
        
        if not username_email or not password:
            flash('Please enter both username/email and password.', 'error')
            return render_template('login.html')
        
        # Find user by username or email
        user = get_user_by_username_or_email(username_email)
        
        if user and check_password_hash(user['password_hash'], password):
            if user['is_active']:
                session['user_id'] = user['id']
                session['username'] = user['username']
                flash(f'Welcome back, {user["username"]}!', 'success')
                logger.info(f"User logged in: {user['username']}")
                return redirect(url_for('dashboard'))
            else:
                flash('Your account is inactive. Please contact support.', 'error')
        else:
            flash('Invalid username/email or password.', 'error')
            logger.warning(f"Failed login attempt for: {username_email}")
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    """User logout route."""
    username = session.get('username', 'User')
    session.clear()
    flash(f'You have been logged out successfully. Goodbye, {username}!', 'info')
    logger.info(f"User logged out: {username}")
    return redirect(url_for('login'))

@app.route('/dashboard')
@login_required
def dashboard():
    """User dashboard route."""
    user = get_user_by_id(session['user_id'])
    if not user:
        session.clear()
        flash('Session expired. Please log in again.', 'error')
        return redirect(url_for('login'))
    
    return render_template('dashboard.html', current_user=user)

@app.errorhandler(404)
def not_found(error):
    """Handle 404 errors."""
    logger.warning(f"404 error: {error}")
    flash('The page you requested could not be found.', 'error')
    return redirect(url_for('home'))

@app.errorhandler(500)
def internal_error(error):
    """Handle 500 errors."""
    logger.error(f"500 error: {error}")
    flash('An internal server error occurred. Please try again.', 'error')
    return redirect(url_for('home'))

# Initialize database on startup
init_db()

if __name__ == '__main__':
    # This is only for local development
    # In production, use gunicorn: gunicorn -w 2 -b 0.0.0.0:$PORT main:app
    port = int(os.environ.get('PORT', 5000))
    host = '0.0.0.0'
    
    logger.info(f"Starting PM Job Monitor on {host}:{port} (development mode)")
    app.run(host=host, port=port, debug=False)