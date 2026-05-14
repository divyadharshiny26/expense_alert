"""
AWS SNS Notification Publisher
===============================
Sends structured notifications to AWS SNS topics for critical application events.
Supports:
  - Budget overspend alerts
  - System health warnings
  - Login anomaly detection
  - Custom application alerts
"""

import boto3
import json
import logging
import os
from datetime import datetime
from botocore.exceptions import ClientError, NoCredentialsError

logger = logging.getLogger(__name__)

AWS_REGION = os.getenv('AWS_REGION', 'us-east-1')
SNS_TOPIC_ARN = os.getenv('SNS_TOPIC_ARN', '')


class SNSNotifier:
    """
    Publishes formatted notifications to an AWS SNS topic.
    
    Notifications are sent as structured JSON messages with a human-readable
    subject line, enabling both email-friendly and machine-parseable alerting.
    
    Usage:
        notifier = SNSNotifier()
        notifier.send_budget_alert(user="john", spent=15000, limit=10000, currency="₹")
        notifier.send_health_alert(service="smartspend-api", status="unhealthy")
    """

    def __init__(self, topic_arn=None, region=None):
        self.topic_arn = topic_arn or SNS_TOPIC_ARN
        self.region = region or AWS_REGION
        self._client = None
        self._enabled = True

        if not self.topic_arn:
            logger.warning("SNS_TOPIC_ARN not configured. SNS notifications disabled.")
            self._enabled = False
            return

        try:
            self._client = boto3.client('sns', region_name=self.region)
            logger.info(f"SNS client initialized — topic: {self.topic_arn}")
        except NoCredentialsError:
            logger.warning("AWS credentials not found. SNS notifications disabled.")
            self._enabled = False
        except Exception as e:
            logger.warning(f"Failed to initialize SNS client: {e}")
            self._enabled = False

    def _publish(self, subject, message_body, message_attributes=None):
        """
        Core publisher — sends a message to the configured SNS topic.
        
        Args:
            subject: Email subject line (max 100 chars)
            message_body: Dict that will be JSON-serialized as the message body
            message_attributes: Optional SNS message attributes for filtering
        
        Returns:
            MessageId string on success, None on failure
        """
        if not self._enabled:
            logger.debug(f"SNS disabled — skipping notification: {subject}")
            return None

        # Truncate subject to SNS limit
        subject = subject[:100]

        # Build the message payload
        payload = {
            'timestamp': datetime.utcnow().isoformat() + 'Z',
            'source': 'SmartSpend-API',
            'environment': os.getenv('APP_ENVIRONMENT', 'production'),
            **message_body
        }

        publish_params = {
            'TopicArn': self.topic_arn,
            'Subject': subject,
            'Message': json.dumps(payload, indent=2, default=str)
        }

        if message_attributes:
            publish_params['MessageAttributes'] = message_attributes

        try:
            response = self._client.publish(**publish_params)
            message_id = response.get('MessageId')
            logger.info(f"SNS notification sent — MessageId: {message_id}, Subject: {subject}")
            return message_id
        except ClientError as e:
            logger.error(f"Failed to publish SNS notification: {e}")
            return None

    # ──────────────────────────────────────────────
    # Pre-built Alert Types
    # ──────────────────────────────────────────────

    def send_budget_alert(self, user, spent, limit, currency='₹', utilization_pct=None):
        """
        Send a budget overspend notification.
        
        Args:
            user: Username or user identifier
            spent: Total amount spent
            limit: Budget limit amount
            currency: Currency symbol
            utilization_pct: Optional pre-calculated utilization percentage
        """
        if utilization_pct is None:
            utilization_pct = (spent / limit * 100) if limit > 0 else 0

        severity = 'CRITICAL' if utilization_pct > 120 else 'WARNING'

        subject = f"[{severity}] SmartSpend: Budget Alert for {user}"
        body = {
            'alert_type': 'BUDGET_OVERSPEND',
            'severity': severity,
            'details': {
                'username': user,
                'amount_spent': f"{currency}{spent:,.2f}",
                'budget_limit': f"{currency}{limit:,.2f}",
                'utilization': f"{utilization_pct:.1f}%",
                'overspend_amount': f"{currency}{max(0, spent - limit):,.2f}"
            },
            'recommendation': 'Review recent transactions and consider adjusting your budget or reducing discretionary spending.'
        }

        attributes = {
            'alert_type': {'DataType': 'String', 'StringValue': 'BUDGET_OVERSPEND'},
            'severity': {'DataType': 'String', 'StringValue': severity}
        }

        return self._publish(subject, body, attributes)

    def send_health_alert(self, service, status, details=None):
        """
        Send a service health status notification.
        
        Args:
            service: Service name (e.g., 'smartspend-api')
            status: Health status ('healthy', 'unhealthy', 'degraded')
            details: Optional additional context
        """
        severity = 'CRITICAL' if status == 'unhealthy' else 'WARNING'
        subject = f"[{severity}] SmartSpend: Service {status.upper()} — {service}"
        body = {
            'alert_type': 'HEALTH_CHECK',
            'severity': severity,
            'details': {
                'service': service,
                'status': status,
                'additional_info': details or 'No additional details available.'
            },
            'recommendation': 'Check ECS task logs in CloudWatch for error details.'
        }

        return self._publish(subject, body)

    def send_error_spike_alert(self, error_count, time_window_minutes=5, sample_errors=None):
        """
        Send an alert when application error rate exceeds threshold.
        
        Args:
            error_count: Number of errors in the time window
            time_window_minutes: Duration of the evaluation window
            sample_errors: Optional list of sample error messages
        """
        subject = f"[CRITICAL] SmartSpend: Error Spike Detected — {error_count} errors in {time_window_minutes}min"
        body = {
            'alert_type': 'ERROR_SPIKE',
            'severity': 'CRITICAL',
            'details': {
                'error_count': error_count,
                'time_window': f"{time_window_minutes} minutes",
                'sample_errors': (sample_errors or [])[:5]  # Max 5 samples
            },
            'recommendation': 'Investigate recent deployments and check application logs in CloudWatch.'
        }

        return self._publish(subject, body)

    def send_login_anomaly_alert(self, username, ip_address=None, reason='multiple_failed_attempts'):
        """
        Send an alert for suspicious login activity.
        
        Args:
            username: The username involved
            ip_address: Source IP address (if available)
            reason: Type of anomaly detected
        """
        subject = f"[WARNING] SmartSpend: Login Anomaly Detected — {username}"
        body = {
            'alert_type': 'LOGIN_ANOMALY',
            'severity': 'WARNING',
            'details': {
                'username': username,
                'source_ip': ip_address or 'unknown',
                'anomaly_type': reason
            },
            'recommendation': 'Review access logs and consider temporarily locking the account.'
        }

        return self._publish(subject, body)

    def send_custom_alert(self, title, severity, details, recommendation=None):
        """
        Send a custom application alert.
        
        Args:
            title: Alert title
            severity: 'INFO', 'WARNING', 'CRITICAL'
            details: Dict with alert-specific details
            recommendation: Optional action recommendation
        """
        subject = f"[{severity}] SmartSpend: {title}"
        body = {
            'alert_type': 'CUSTOM',
            'severity': severity,
            'details': details,
            'recommendation': recommendation or 'No specific action required.'
        }

        return self._publish(subject, body)

    def send_deployment_notification(self, version, status, deployed_by='CI/CD'):
        """
        Send a deployment status notification.
        
        Args:
            version: Application version being deployed
            status: 'started', 'completed', 'failed', 'rolled_back'
            deployed_by: Who initiated the deployment
        """
        subject = f"[INFO] SmartSpend: Deployment {status.upper()} — v{version}"
        body = {
            'alert_type': 'DEPLOYMENT',
            'severity': 'INFO' if status == 'completed' else 'WARNING',
            'details': {
                'version': version,
                'status': status,
                'deployed_by': deployed_by
            }
        }

        return self._publish(subject, body)
