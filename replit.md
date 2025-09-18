# PM Job Monitor Application

## Overview

This is a production-ready Flask-based web application designed for monitoring PM (Product Manager) jobs. The application uses SQLite for data persistence and is built with a secure, scalable architecture suitable for deployment on Replit. The application features proper user management, company tracking, and job monitoring capabilities with comprehensive error handling and logging.

## Current Status

**COMPLETED**: Core application infrastructure is fully implemented and production-ready:
- Flask web application with secure configuration
- SQLite database with complete schema (user_profiles, user_companies, user_jobs)
- Production WSGI server (Gunicorn) configuration
- Comprehensive error handling and logging
- Homepage displaying "PM Job Monitor - Coming Soon"
- Foreign key constraints enabled for data integrity
- Environment-based secret key management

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

### Database
- **SQLite**: Embedded database engine (no external service required)
- Local file-based storage (`pm_job_monitor.db`)

### Environment Variables
- **SESSION_SECRET**: Required for production deployments to secure user sessions