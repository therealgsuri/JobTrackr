# PM Job Monitor Application

## Overview

This is a production-ready Flask-based web application designed for monitoring PM (Product Manager) jobs. The application uses SQLite for data persistence and is built with a secure, scalable architecture suitable for deployment on Replit. The application features proper user management, company tracking, and job monitoring capabilities with comprehensive error handling and logging.

## Current Status

**COMPLETED**: Full-featured Flask application with complete user authentication system:

### Core Infrastructure (✅ Production-Ready)
- Flask web application with secure configuration  
- SQLite database with complete schema (user_profiles, user_companies, user_jobs)
- Production WSGI server (Gunicorn) configuration
- Comprehensive error handling and logging
- Foreign key constraints enabled for data integrity
- Environment-based secret key management

### User Authentication System (✅ Fully Implemented) 
- **Registration**: New user signup with form validation (username, email, password)
- **Login**: Secure authentication with username/email + password
- **Session Management**: Flask sessions with login_required decorator
- **User Dashboard**: Personalized welcome page with account information
- **Logout**: Secure session cleanup with confirmation
- **Password Security**: Werkzeug password hashing and verification
- **Form Validation**: Server-side validation with user-friendly error messages
- **Bootstrap UI**: Professional responsive design with navigation and alerts

### Email Notification System (✅ Production-Ready)
- **Replit Mail Integration**: Secure email delivery using Replit's built-in mail service
- **Instant Alerts**: Real-time notifications when new PM jobs are discovered
- **Daily Summaries**: 7am EST comprehensive reports of last 14 days of job activity
- **Professional HTML Templates**: Two distinct email designs with inline CSS
  - *Instant Alert*: Red header design with job cards and "Apply Now" buttons
  - *Daily Summary*: Blue header design with jobs grouped by age (today, yesterday, older)
- **Security Features**: 
  - HTML sanitization preventing injection attacks
  - Authentication-locked endpoints (only sends to user's registered email)
  - URL validation ensuring only safe http/https links
- **Smart Content**: Location icons (🏠 remote, 📍 office), salary formatting, company details
- **Duplicate Prevention**: Job tracking with `is_notified` flags to prevent repeat emails
- **API Endpoints**: Three secure endpoints for instant alerts, daily summaries, and testing

### Automated Scheduling System (✅ Production-Ready)
- **APScheduler Integration**: BlockingScheduler with US/Eastern timezone support
- **Hourly Job Monitoring**: Automated checks from 7am-10pm EST (16 checks/day)
- **Daily Summary Delivery**: 7am EST comprehensive reports every morning
- **Multi-User Support**: Processes all active users with valid email addresses
- **Rate Limiting**: 1.5-second delays between company scrapes to prevent blocking
- **Duplicate Detection**: Advanced job tracking prevents repeat notifications
- **Graceful Shutdown**: Proper signal handling for clean termination
- **Comprehensive Logging**: Detailed activity logs with emoji indicators for easy monitoring
- **Error Resilience**: Individual user/company failures don't crash the entire system
- **Smart Email Logic**: Only sends instant alerts when new jobs are found, skips empty summaries

## User Preferences

Preferred communication style: Simple, everyday language.

## System Architecture

### Backend Framework
- **Flask**: Chosen as the web framework for its simplicity and rapid development capabilities
- **SQLite**: Selected as the database solution for its serverless nature and ease of deployment
- **Gunicorn**: Used as the WSGI HTTP server for production deployments

### Database Design
- SQLite database with foreign key constraints enabled for data integrity
- Connection pooling handled through Flask's application context (`g` object)
- Database file: `pm_job_monitor.db`
- Proper connection management with automatic cleanup

### Configuration Management
- Environment-based configuration for security (SESSION_SECRET)
- Development vs production mode handling
- Automatic secret key generation for development environments
- Fail-fast approach for missing production configurations

### Security Considerations
- Session secret key management through environment variables
- Development safety with temporary key generation
- Production security validation with runtime checks

### Logging System
- Structured logging with timestamps and log levels
- Application-wide logging configuration
- Development and production logging support

## External Dependencies

### Python Packages
- **Flask 3.0.0**: Web framework for handling HTTP requests and responses
- **Werkzeug 3.0.1**: WSGI utility library that Flask depends on
- **gunicorn 21.2.0**: Python WSGI HTTP Server for UNIX systems
- **email-validator**: Email address validation for secure email sending
- **trafilatura**: Web content extraction for job scraping
- **requests**: HTTP library for external API calls and email service integration
- **beautifulsoup4**: HTML parsing for web scraping functionality
- **APScheduler 3.11.0**: Advanced Python Scheduler for automated job monitoring
- **pytz**: Timezone support for US/Eastern scheduling

### Database
- **SQLite**: Embedded database engine (no external service required)
- Local file-based storage (`pm_job_monitor.db`)

### Environment Variables
- **SESSION_SECRET**: Required for production deployments to secure user sessions
- **REPL_IDENTITY/WEB_REPL_RENEWAL**: Replit authentication tokens for email service integration