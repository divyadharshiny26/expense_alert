"""
SmartSpend AI — Flask REST API
================================
Containerized REST API wrapper around the SmartSpend expense tracker.
Provides health checks, transaction CRUD, financial summaries, and budget
management endpoints. Integrates with AWS CloudWatch for custom metrics
and AWS SNS for critical alert notifications.

Endpoints:
    GET  /health                    — Health check (used by ALB + ECS)
    GET  /api/status                — Detailed app status + metrics
    POST /api/auth/login            — User authentication
    POST /api/auth/register         — New user registration
    GET  /api/transactions          — List transactions (with filters)
    POST /api/transactions          — Create new transaction
    GET  /api/summary               — Financial summary for a month
    GET  /api/budgets/<month>       — Get budget for a month
    POST /api/budgets               — Set/update budget
    POST /api/test-alert            — Trigger a test SNS notification
"""

import os
import sys
import time
import json
import logging
from datetime import datetime, date
from functools import wraps

from flask import Flask, request, jsonify, g

# Ensure project modules are importable
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from database.db_manager import DatabaseManager
from auth.auth_manager import AuthManager
from monitoring.cloudwatch_metrics import CloudWatchMetrics, LatencyTracker
from monitoring.sns_notifier import SNSNotifier

# ──────────────────────────────────────────────────
# Logging Configuration (structured JSON for CloudWatch)
# ──────────────────────────────────────────────────

class JSONFormatter(logging.Formatter):
    """Structured JSON log formatter for CloudWatch Logs ingestion."""
    def format(self, record):
        log_entry = {
            'timestamp': datetime.utcnow().isoformat() + 'Z',
            'level': record.levelname,
            'logger': record.name,
            'message': record.getMessage(),
            'module': record.module,
            'function': record.funcName,
        }
        if record.exc_info and record.exc_info[0]:
            log_entry['exception'] = self.formatException(record.exc_info)
        return json.dumps(log_entry)


def configure_logging():
    """Setup JSON-structured logging for CloudWatch compatibility."""
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JSONFormatter())
    
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)
    root_logger.handlers = [handler]
    
    # Suppress noisy libraries
    logging.getLogger('botocore').setLevel(logging.WARNING)
    logging.getLogger('urllib3').setLevel(logging.WARNING)


configure_logging()
logger = logging.getLogger('smartspend-api')

# ──────────────────────────────────────────────────
# Flask App Initialization
# ──────────────────────────────────────────────────

app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv('FLASK_SECRET_KEY', 'dev-secret-key-change-in-prod')

# Core dependencies
db_manager = DatabaseManager()
auth_manager = AuthManager(db_manager)

# AWS monitoring services
cw_metrics = CloudWatchMetrics()
sns_notifier = SNSNotifier()

# Application state
app_start_time = time.time()
request_count = 0
error_count = 0

# ──────────────────────────────────────────────────
# Middleware
# ──────────────────────────────────────────────────

@app.before_request
def before_request():
    """Track request timing and increment counter."""
    global request_count
    g.start_time = time.time()
    request_count += 1


@app.after_request
def after_request(response):
    """Log request completion and publish latency metrics."""
    if hasattr(g, 'start_time'):
        latency_ms = (time.time() - g.start_time) * 1000
        
        # Publish latency metric to CloudWatch
        cw_metrics.put_response_latency(
            endpoint=request.path,
            latency_ms=latency_ms
        )
        
        # Log request details
        logger.info(f"{request.method} {request.path} — {response.status_code} — {latency_ms:.1f}ms")
    
    # CORS headers for dashboard
    response.headers['Access-Control-Allow-Origin'] = '*'
    response.headers['Access-Control-Allow-Headers'] = 'Content-Type, Authorization'
    response.headers['Access-Control-Allow-Methods'] = 'GET, POST, PUT, DELETE, OPTIONS'
    
    return response


@app.errorhandler(Exception)
def handle_exception(e):
    """Global error handler — logs and publishes error metrics."""
    global error_count
    error_count += 1
    
    logger.error(f"Unhandled exception: {str(e)}", exc_info=True)
    cw_metrics.put_error_count(1)
    
    return jsonify({
        'error': 'Internal Server Error',
        'message': str(e),
        'timestamp': datetime.utcnow().isoformat() + 'Z'
    }), 500


@app.errorhandler(404)
def not_found(e):
    return jsonify({
        'error': 'Not Found',
        'message': 'The requested endpoint does not exist.',
        'timestamp': datetime.utcnow().isoformat() + 'Z'
    }), 404

# ──────────────────────────────────────────────────
# Health & Status Endpoints
# ──────────────────────────────────────────────────

@app.route('/health', methods=['GET'])
def health_check():
    """
    Health check endpoint for ALB target group and ECS health monitoring.
    Returns 200 if the application is healthy.
    """
    try:
        # Verify database connectivity
        db_manager.get_connection().close()
        
        cw_metrics.put_health_check_status(healthy=True)
        
        return jsonify({
            'status': 'healthy',
            'service': 'smartspend-api',
            'timestamp': datetime.utcnow().isoformat() + 'Z',
            'uptime_seconds': round(time.time() - app_start_time, 1)
        }), 200
    except Exception as e:
        cw_metrics.put_health_check_status(healthy=False)
        sns_notifier.send_health_alert(
            service='smartspend-api',
            status='unhealthy',
            details=str(e)
        )
        return jsonify({
            'status': 'unhealthy',
            'error': str(e),
            'timestamp': datetime.utcnow().isoformat() + 'Z'
        }), 503


@app.route('/api/status', methods=['GET'])
def app_status():
    """Detailed application status with metrics summary."""
    uptime = time.time() - app_start_time
    
    return jsonify({
        'service': 'smartspend-api',
        'version': '1.0.0',
        'status': 'running',
        'environment': os.getenv('APP_ENVIRONMENT', 'production'),
        'timestamp': datetime.utcnow().isoformat() + 'Z',
        'metrics': {
            'uptime_seconds': round(uptime, 1),
            'uptime_human': f"{int(uptime // 3600)}h {int((uptime % 3600) // 60)}m",
            'total_requests': request_count,
            'total_errors': error_count,
            'error_rate': f"{(error_count / max(request_count, 1) * 100):.2f}%"
        },
        'aws': {
            'cloudwatch_enabled': cw_metrics._enabled,
            'sns_enabled': sns_notifier._enabled,
            'region': os.getenv('AWS_REGION', 'us-east-1'),
            'cloudwatch_namespace': os.getenv('CLOUDWATCH_NAMESPACE', 'SmartSpend/Application')
        }
    })

# ──────────────────────────────────────────────────
# Authentication Endpoints
# ──────────────────────────────────────────────────

@app.route('/api/auth/register', methods=['POST', 'OPTIONS'])
def register():
    """Register a new user account."""
    if request.method == 'OPTIONS':
        return '', 204
    
    data = request.get_json()
    
    if not data:
        return jsonify({'error': 'Request body is required'}), 400
    
    username = data.get('username', '').strip()
    password = data.get('password', '').strip()
    email = data.get('email', '').strip()
    currency = data.get('currency', '₹')
    
    if not username or not password:
        return jsonify({'error': 'Username and password are required'}), 400
    
    if len(password) < 6:
        return jsonify({'error': 'Password must be at least 6 characters'}), 400
    
    # Use auth manager signup (requires confirm_password)
    success, result = auth_manager.signup(username, password, password, email, currency)
    
    if success:
        user_id = result
        # Populate sample data for new users
        db_manager.insert_sample_data(user_id)
        
        cw_metrics.put_transaction_count(1)
        logger.info(f"New user registered: {username} (ID: {user_id})")
        
        return jsonify({
            'message': 'User registered successfully',
            'user_id': user_id,
            'username': username
        }), 201
    else:
        return jsonify({'error': str(result)}), 409


@app.route('/api/auth/login', methods=['POST', 'OPTIONS'])
def login():
    """Authenticate a user and return session details."""
    if request.method == 'OPTIONS':
        return '', 204
    
    data = request.get_json()
    
    if not data:
        return jsonify({'error': 'Request body is required'}), 400
    
    username = data.get('username', '').strip()
    password = data.get('password', '').strip()
    
    if not username or not password:
        return jsonify({'error': 'Username and password are required'}), 400
    
    success, result = auth_manager.login(username, password)
    
    if success:
        user = result  # result is the user dict on success
        logger.info(f"User logged in: {username}")
        cw_metrics.put_active_users(1)
        
        return jsonify({
            'message': 'Login successful',
            'user': {
                'id': user['id'],
                'username': user['username'],
                'email': user['email'],
                'currency': user['currency']
            }
        }), 200
    else:
        logger.warning(f"Failed login attempt for: {username}")
        cw_metrics.put_error_count(1)
        
        return jsonify({'error': str(result)}), 401

# ──────────────────────────────────────────────────
# Transaction Endpoints
# ──────────────────────────────────────────────────

@app.route('/api/transactions', methods=['GET'])
def get_transactions():
    """
    List transactions with optional filters.
    Query params: user_id, start_date, end_date, category, type, search
    """
    user_id = request.args.get('user_id', type=int)
    
    if not user_id:
        return jsonify({'error': 'user_id is required'}), 400
    
    transactions = db_manager.get_transactions(
        user_id=user_id,
        start_date=request.args.get('start_date'),
        end_date=request.args.get('end_date'),
        category=request.args.get('category'),
        t_type=request.args.get('type'),
        search=request.args.get('search')
    )
    
    result = []
    for t in transactions:
        result.append({
            'id': t['id'],
            'type': t['type'],
            'category': t['category'],
            'amount': t['amount'],
            'date': t['transaction_date'],
            'description': t['description'],
            'created_at': t['created_at']
        })
    
    cw_metrics.put_transaction_count(0)  # Read operation
    
    return jsonify({
        'transactions': result,
        'count': len(result)
    })


@app.route('/api/transactions', methods=['POST'])
def create_transaction():
    """Create a new income or expense transaction."""
    data = request.get_json()
    
    if not data:
        return jsonify({'error': 'Request body is required'}), 400
    
    required = ['user_id', 'type', 'category', 'amount', 'date']
    for field in required:
        if field not in data:
            return jsonify({'error': f'{field} is required'}), 400
    
    transaction_id = db_manager.add_transaction(
        user_id=data['user_id'],
        t_type=data['type'],
        category=data['category'],
        amount=float(data['amount']),
        t_date=data['date'],
        description=data.get('description', '')
    )
    
    # Publish transaction metric
    cw_metrics.put_transaction_count(1)
    
    # Check budget utilization after expense
    if data['type'] == 'Expense':
        _check_budget_utilization(data['user_id'], data['date'][:7])
    
    logger.info(f"Transaction created: ID={transaction_id}, type={data['type']}, amount={data['amount']}")
    
    return jsonify({
        'message': 'Transaction created successfully',
        'transaction_id': transaction_id
    }), 201

# ──────────────────────────────────────────────────
# Financial Summary Endpoints
# ──────────────────────────────────────────────────

@app.route('/api/summary', methods=['GET'])
def get_summary():
    """
    Get financial summary (total income, expense, balance).
    Query params: user_id, month (YYYY-MM format, optional)
    """
    user_id = request.args.get('user_id', type=int)
    month = request.args.get('month')
    
    if not user_id:
        return jsonify({'error': 'user_id is required'}), 400
    
    summary = db_manager.get_financial_summary(user_id, month)
    
    return jsonify({
        'summary': summary,
        'month': month or 'all-time'
    })

# ──────────────────────────────────────────────────
# Budget Endpoints
# ──────────────────────────────────────────────────

@app.route('/api/budgets/<month>', methods=['GET'])
def get_budget(month):
    """Get budget limit for a specific month (YYYY-MM format)."""
    user_id = request.args.get('user_id', type=int)
    
    if not user_id:
        return jsonify({'error': 'user_id is required'}), 400
    
    budget = db_manager.get_budget(user_id, month)
    summary = db_manager.get_financial_summary(user_id, month)
    
    utilization = 0
    if budget and budget > 0:
        utilization = (summary['total_expense'] / budget) * 100
    
    return jsonify({
        'month': month,
        'budget_limit': budget,
        'total_expense': summary['total_expense'],
        'utilization_percent': round(utilization, 1),
        'status': 'over_budget' if utilization > 100 else 'within_budget'
    })


@app.route('/api/budgets', methods=['POST'])
def set_budget():
    """Set or update a monthly budget limit."""
    data = request.get_json()
    
    if not data:
        return jsonify({'error': 'Request body is required'}), 400
    
    user_id = data.get('user_id')
    month = data.get('month')
    limit_amount = data.get('limit_amount')
    
    if not all([user_id, month, limit_amount]):
        return jsonify({'error': 'user_id, month, and limit_amount are required'}), 400
    
    db_manager.set_budget(user_id, month, float(limit_amount))
    
    logger.info(f"Budget set: user={user_id}, month={month}, limit={limit_amount}")
    
    return jsonify({
        'message': 'Budget set successfully',
        'month': month,
        'limit_amount': limit_amount
    })

# ──────────────────────────────────────────────────
# Test & Debug Endpoints
# ──────────────────────────────────────────────────

@app.route('/api/test-alert', methods=['POST'])
def test_alert():
    """
    Trigger a test SNS notification to verify alerting pipeline.
    Useful for validating email subscription and message formatting.
    """
    data = request.get_json() or {}
    alert_type = data.get('type', 'test')
    
    if alert_type == 'budget':
        message_id = sns_notifier.send_budget_alert(
            user='TestUser',
            spent=15000,
            limit=10000,
            currency='₹',
            utilization_pct=150.0
        )
    elif alert_type == 'health':
        message_id = sns_notifier.send_health_alert(
            service='smartspend-api',
            status='degraded',
            details='This is a test health alert'
        )
    elif alert_type == 'error':
        message_id = sns_notifier.send_error_spike_alert(
            error_count=25,
            time_window_minutes=5,
            sample_errors=['Test error 1', 'Test error 2']
        )
    else:
        message_id = sns_notifier.send_custom_alert(
            title='Test Alert — Notification Pipeline Verification',
            severity='INFO',
            details={
                'message': 'This is a test alert from SmartSpend API',
                'triggered_by': 'Manual test via /api/test-alert endpoint',
                'timestamp': datetime.utcnow().isoformat() + 'Z'
            },
            recommendation='No action required — this is a test notification.'
        )
    
    return jsonify({
        'message': f'Test {alert_type} alert triggered',
        'sns_message_id': message_id,
        'sns_enabled': sns_notifier._enabled
    })


@app.route('/api/test-metric', methods=['POST'])
def test_metric():
    """Publish test metrics to CloudWatch for dashboard verification."""
    cw_metrics.put_transaction_count(1)
    cw_metrics.put_error_count(0)
    cw_metrics.put_health_check_status(True)
    cw_metrics.put_active_users(1)
    
    return jsonify({
        'message': 'Test metrics published to CloudWatch',
        'cloudwatch_enabled': cw_metrics._enabled,
        'namespace': os.getenv('CLOUDWATCH_NAMESPACE', 'SmartSpend/Application')
    })

# ──────────────────────────────────────────────────
# Helper Functions
# ──────────────────────────────────────────────────

def _check_budget_utilization(user_id, month_year):
    """Check if user has exceeded their budget and send alerts if needed."""
    budget = db_manager.get_budget(user_id, month_year)
    if not budget:
        return
    
    summary = db_manager.get_financial_summary(user_id, month_year)
    total_expense = summary['total_expense']
    utilization = (total_expense / budget) * 100 if budget > 0 else 0
    
    # Publish utilization metric
    cw_metrics.put_budget_utilization(user_id, utilization)
    
    # Send SNS alert if over budget
    if utilization > 100:
        user = db_manager.get_user_by_id(user_id)
        username = user['username'] if user else f'User-{user_id}'
        currency = user['currency'] if user else '₹'
        
        sns_notifier.send_budget_alert(
            user=username,
            spent=total_expense,
            limit=budget,
            currency=currency,
            utilization_pct=utilization
        )
        logger.warning(f"Budget exceeded: user={username}, utilization={utilization:.1f}%")

# ──────────────────────────────────────────────────
# Entry Point
# ──────────────────────────────────────────────────

if __name__ == '__main__':
    port = int(os.getenv('APP_PORT', 5000))
    debug = os.getenv('APP_ENVIRONMENT', 'production') != 'production'
    
    logger.info(f"Starting SmartSpend API on port {port}")
    logger.info(f"Environment: {os.getenv('APP_ENVIRONMENT', 'production')}")
    logger.info(f"CloudWatch: {'enabled' if cw_metrics._enabled else 'disabled'}")
    logger.info(f"SNS: {'enabled' if sns_notifier._enabled else 'disabled'}")
    
    app.run(host='0.0.0.0', port=port, debug=debug)
