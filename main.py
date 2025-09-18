import sqlite3
import logging
import os
from datetime import datetime
from flask import Flask, render_template_string, g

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

@app.route('/')
def home():
    """Homepage route."""
    try:
        html_template = '''
        <!DOCTYPE html>
        <html lang="en">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>PM Job Monitor</title>
            <style>
                body {
                    font-family: Arial, sans-serif;
                    background-color: #f4f4f4;
                    margin: 0;
                    padding: 0;
                    display: flex;
                    justify-content: center;
                    align-items: center;
                    height: 100vh;
                }
                .container {
                    background-color: white;
                    padding: 2rem;
                    border-radius: 10px;
                    box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
                    text-align: center;
                    max-width: 500px;
                }
                h1 {
                    color: #333;
                    margin-bottom: 1rem;
                }
                p {
                    color: #666;
                    font-size: 1.1em;
                }
            </style>
        </head>
        <body>
            <div class="container">
                <h1>PM Job Monitor - Coming Soon</h1>
                <p>Your personal job monitoring system for Product Manager positions is being built.</p>
            </div>
        </body>
        </html>
        '''
        return render_template_string(html_template)
    except Exception as e:
        logger.error(f"Error in home route: {e}")
        return "Internal Server Error", 500

@app.errorhandler(404)
def not_found(error):
    """Handle 404 errors."""
    logger.warning(f"404 error: {error}")
    return "Page not found", 404

@app.errorhandler(500)
def internal_error(error):
    """Handle 500 errors."""
    logger.error(f"500 error: {error}")
    return "Internal server error", 500

# Initialize database on startup
init_db()

if __name__ == '__main__':
    # This is only for local development
    # In production, use gunicorn: gunicorn -w 2 -b 0.0.0.0:$PORT main:app
    port = int(os.environ.get('PORT', 5000))
    host = '0.0.0.0'
    
    logger.info(f"Starting PM Job Monitor on {host}:{port} (development mode)")
    app.run(host=host, port=port, debug=False)