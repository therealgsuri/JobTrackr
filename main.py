import sqlite3
import logging
import os
import json
from datetime import datetime
from functools import wraps
from flask import Flask, render_template, render_template_string, g, request, session, redirect, url_for, flash, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
import trafilatura
import requests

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
                    base_url TEXT,
                    is_active BOOLEAN DEFAULT 1,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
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

# Popular companies pre-configured data
POPULAR_COMPANIES = {
    'apple': {
        'company_name': 'Apple',
        'company_url': 'https://jobs.apple.com/en-us/search',
        'industry': 'Consumer Electronics',
        'base_url': 'https://jobs.apple.com',
        'selectors': {
            'job_container': '.table--advanced-search tbody tr',
            'title': 'a[id*="jobTitle"]',
            'location': '.table-col-2',
            'link': 'a[id*="jobTitle"]',
            'salary': '.salary'
        }
    },
    'google': {
        'company_name': 'Google',
        'company_url': 'https://careers.google.com/jobs/results/',
        'industry': 'Technology',
        'base_url': 'https://careers.google.com',
        'selectors': {
            'job_container': '.gc-card',
            'title': 'h3.gc-card__title',
            'location': '.gc-job-tags__location',
            'link': 'a.gc-card__link',
            'salary': '.gc-job-tags__salary'
        }
    },
    'meta': {
        'company_name': 'Meta',
        'company_url': 'https://www.metacareers.com/jobs/',
        'industry': 'Social Media/VR',
        'base_url': 'https://www.metacareers.com',
        'selectors': {
            'job_container': '._8sel',
            'title': '._8see a',
            'location': '._8sef',
            'link': '._8see a',
            'salary': '._8seg'
        }
    },
    'tesla': {
        'company_name': 'Tesla',
        'company_url': 'https://www.tesla.com/careers/search/',
        'industry': 'Automotive/Energy',
        'base_url': 'https://www.tesla.com',
        'selectors': {
            'job_container': '.results-item',
            'title': '.results-item-title a',
            'location': '.results-item-meta',
            'link': '.results-item-title a',
            'salary': '.results-item-salary'
        }
    },
    'nvidia': {
        'company_name': 'NVIDIA',
        'company_url': 'https://nvidia.wd5.myworkdayjobs.com/NVIDIAExternalCareerSite/',
        'industry': 'Semiconductors/AI',
        'base_url': 'https://nvidia.wd5.myworkdayjobs.com',
        'selectors': {
            'job_container': '[data-automation-id="jobPostingItem"]',
            'title': '[data-automation-id="jobPostingTitle"]',
            'location': '[data-automation-id="jobPostingLocation"]',
            'link': 'a[data-automation-id="jobPostingItem"]',
            'salary': '[data-automation-id="jobPostingSalary"]'
        }
    }
}

# Company helper functions
def get_user_companies(user_id):
    """Get all companies for a user."""
    db = get_db()
    return db.execute(
        'SELECT * FROM user_companies WHERE user_id = ? ORDER BY created_at DESC',
        (user_id,)
    ).fetchall()

def get_company_by_id(company_id, user_id):
    """Get company by ID for a specific user."""
    db = get_db()
    return db.execute(
        'SELECT * FROM user_companies WHERE id = ? AND user_id = ?',
        (company_id, user_id)
    ).fetchone()

def test_css_selectors(url, selectors_dict, base_url=None):
    """Test CSS selectors on a given URL."""
    try:
        # Basic URL validation for security
        if not url.startswith(('http://', 'https://')):
            return {'success': False, 'error': 'URL must start with http:// or https://'}
        
        # Block common internal/localhost URLs for basic SSRF protection
        from urllib.parse import urlparse
        parsed = urlparse(url)
        if parsed.hostname in ['localhost', '127.0.0.1', '0.0.0.0'] or parsed.hostname.startswith('192.168.') or parsed.hostname.startswith('10.'):
            return {'success': False, 'error': 'Internal URLs are not allowed'}
        # Use trafilatura to fetch and parse the page
        downloaded = trafilatura.fetch_url(url)
        if not downloaded:
            return {'success': False, 'error': 'Could not fetch the webpage'}
        
        from lxml import html
        from urllib.parse import urljoin
        tree = html.fromstring(downloaded)
        
        results = {}
        for selector_name, selector in selectors_dict.items():
            try:
                elements = tree.cssselect(selector)
                sample_text = ''
                
                if elements:
                    sample_text = elements[0].text_content().strip()[:100]
                    
                    # If this is a link selector and we have a base_url, try to resolve relative URLs
                    if selector_name == 'link' and base_url:
                        href = elements[0].get('href')
                        if href:
                            if href.startswith('/'):
                                # Relative URL, resolve with base_url
                                sample_text = f"{base_url.rstrip('/')}{href} | Text: {sample_text[:50]}"
                            elif not href.startswith(('http://', 'https://')):
                                # Relative URL without leading slash
                                sample_text = f"{base_url.rstrip('/')}/{href} | Text: {sample_text[:50]}"
                            else:
                                sample_text = f"{href} | Text: {sample_text[:50]}"
                else:
                    sample_text = 'No elements found'
                
                results[selector_name] = {
                    'found': len(elements),
                    'sample_text': sample_text,
                    'error': None
                }
            except Exception as e:
                results[selector_name] = {
                    'found': 0,
                    'sample_text': 'Error occurred',
                    'error': str(e)
                }
        
        return {'success': True, 'results': results}
    except Exception as e:
        return {'success': False, 'error': str(e)}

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

@app.route('/profile')
@login_required
def profile():
    """User profile and company management."""
    user = get_user_by_id(session['user_id'])
    companies = get_user_companies(session['user_id'])
    
    # Parse JSON selectors for each company for the template
    parsed_companies = []
    for company in companies:
        company_dict = dict(company)
        if company_dict['selectors']:
            try:
                company_dict['selectors_json'] = json.loads(company_dict['selectors'])
            except:
                company_dict['selectors_json'] = {}
        else:
            company_dict['selectors_json'] = {}
        parsed_companies.append(company_dict)
    
    return render_template('profile.html', current_user=user, companies=parsed_companies, popular_companies=POPULAR_COMPANIES)

@app.route('/api/companies', methods=['POST'])
@login_required
def add_company():
    """Add a new company."""
    try:
        data = request.json
        company_type = data.get('type')  # 'popular' or 'custom'
        
        if company_type == 'popular':
            company_key = data.get('company_key')
            if company_key not in POPULAR_COMPANIES:
                return jsonify({'success': False, 'error': 'Invalid company selection'})
            
            company_data = POPULAR_COMPANIES[company_key]
            company_name = company_data['company_name']
            company_url = company_data['company_url']
            industry = company_data['industry']
            base_url = company_data['base_url']
            selectors = json.dumps(company_data['selectors'])
            
        else:  # custom
            company_name = data.get('company_name', '').strip()
            company_url = data.get('company_url', '').strip()
            industry = data.get('industry', '').strip()
            base_url = data.get('base_url', '').strip()
            
            selectors_data = {
                'job_container': data.get('job_container', '').strip(),
                'title': data.get('title', '').strip(),
                'location': data.get('location', '').strip(),
                'link': data.get('link', '').strip(),
                'salary': data.get('salary', '').strip()
            }
            
            if not all([company_name, company_url, selectors_data['job_container'], selectors_data['title']]):
                return jsonify({'success': False, 'error': 'Required fields missing'})
            
            selectors = json.dumps(selectors_data)
        
        # Check if company already exists for user
        db = get_db()
        existing = db.execute(
            'SELECT id FROM user_companies WHERE user_id = ? AND company_name = ?',
            (session['user_id'], company_name)
        ).fetchone()
        
        if existing:
            return jsonify({'success': False, 'error': 'Company already exists in your list'})
        
        # Insert new company
        cursor = db.cursor()
        cursor.execute(
            '''INSERT INTO user_companies (user_id, company_name, company_url, industry, 
               selectors, base_url, is_active) VALUES (?, ?, ?, ?, ?, ?, ?)''',
            (session['user_id'], company_name, company_url, industry, selectors, base_url, True)
        )
        db.commit()
        
        logger.info(f"User {session['username']} added company: {company_name}")
        return jsonify({'success': True, 'message': f'{company_name} added successfully'})
        
    except Exception as e:
        logger.error(f"Error adding company: {e}")
        return jsonify({'success': False, 'error': 'Failed to add company'})

@app.route('/api/companies/<int:company_id>/toggle', methods=['POST'])
@login_required
def toggle_company(company_id):
    """Toggle company active status."""
    try:
        company = get_company_by_id(company_id, session['user_id'])
        if not company:
            return jsonify({'success': False, 'error': 'Company not found'})
        
        new_status = not company['is_active']
        db = get_db()
        db.execute(
            'UPDATE user_companies SET is_active = ? WHERE id = ? AND user_id = ?',
            (new_status, company_id, session['user_id'])
        )
        db.commit()
        
        status_text = 'activated' if new_status else 'deactivated'
        logger.info(f"User {session['username']} {status_text} company: {company['company_name']}")
        return jsonify({'success': True, 'is_active': new_status, 'message': f'{company["company_name"]} {status_text}'})
        
    except Exception as e:
        logger.error(f"Error toggling company: {e}")
        return jsonify({'success': False, 'error': 'Failed to update company status'})

@app.route('/api/companies/<int:company_id>', methods=['DELETE'])
@login_required
def delete_company(company_id):
    """Delete a company."""
    try:
        company = get_company_by_id(company_id, session['user_id'])
        if not company:
            return jsonify({'success': False, 'error': 'Company not found'})
        
        db = get_db()
        db.execute(
            'DELETE FROM user_companies WHERE id = ? AND user_id = ?',
            (company_id, session['user_id'])
        )
        db.commit()
        
        logger.info(f"User {session['username']} deleted company: {company['company_name']}")
        return jsonify({'success': True, 'message': f'{company["company_name"]} deleted successfully'})
        
    except Exception as e:
        logger.error(f"Error deleting company: {e}")
        return jsonify({'success': False, 'error': 'Failed to delete company'})

@app.route('/api/companies/test-selectors', methods=['POST'])
@login_required
def test_selectors_api():
    """Test CSS selectors on a URL."""
    try:
        data = request.json
        url = data.get('url', '').strip()
        selectors = data.get('selectors', {})
        
        if not url or not selectors:
            return jsonify({'success': False, 'error': 'URL and selectors are required'})
        
        # Get base_url from the request if available
        base_url = data.get('base_url', '')
        result = test_css_selectors(url, selectors, base_url)
        return jsonify(result)
        
    except Exception as e:
        logger.error(f"Error testing selectors: {e}")
        return jsonify({'success': False, 'error': 'Failed to test selectors'})

@app.route('/api/companies/<int:company_id>', methods=['PUT'])
@login_required
def update_company(company_id):
    """Update a company."""
    try:
        company = get_company_by_id(company_id, session['user_id'])
        if not company:
            return jsonify({'success': False, 'error': 'Company not found'})
        
        data = request.json
        company_name = data.get('company_name', '').strip()
        industry = data.get('industry', '').strip()
        company_url = data.get('company_url', '').strip()
        base_url = data.get('base_url', '').strip()
        
        selectors_data = {
            'job_container': data.get('job_container', '').strip(),
            'title': data.get('title', '').strip(),
            'location': data.get('location', '').strip(),
            'link': data.get('link', '').strip(),
            'salary': data.get('salary', '').strip()
        }
        
        if not all([company_name, company_url, selectors_data['job_container'], selectors_data['title']]):
            return jsonify({'success': False, 'error': 'Required fields missing'})
        
        selectors = json.dumps(selectors_data)
        
        db = get_db()
        db.execute(
            '''UPDATE user_companies SET company_name = ?, industry = ?, company_url = ?, 
               base_url = ?, selectors = ? WHERE id = ? AND user_id = ?''',
            (company_name, industry, company_url, base_url, selectors, company_id, session['user_id'])
        )
        db.commit()
        
        logger.info(f"User {session['username']} updated company: {company_name}")
        return jsonify({'success': True, 'message': f'{company_name} updated successfully'})
        
    except Exception as e:
        logger.error(f"Error updating company: {e}")
        return jsonify({'success': False, 'error': 'Failed to update company'})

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

# Update requirements.txt to include trafilatura
try:
    with open('requirements.txt', 'r') as f:
        content = f.read()
    if 'trafilatura' not in content:
        with open('requirements.txt', 'a') as f:
            f.write('\ntrafilatura\nrequests\nlxml\n')
except Exception:
    pass  # Ignore if file doesn't exist or can't be updated

if __name__ == '__main__':
    # This is only for local development
    # In production, use gunicorn: gunicorn -w 2 -b 0.0.0.0:$PORT main:app
    port = int(os.environ.get('PORT', 5000))
    host = '0.0.0.0'
    
    logger.info(f"Starting PM Job Monitor on {host}:{port} (development mode)")
    app.run(host=host, port=port, debug=False)