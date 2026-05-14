"""
CloudWatch Custom Metrics Publisher
====================================
Publishes application-level custom metrics to AWS CloudWatch for monitoring
and alarm evaluation. Integrates with the SmartSpend API to track:
  - Transaction throughput
  - Error rates
  - Budget utilization percentages
  - Active user sessions
  - API response latency
"""

import boto3
import time
import logging
import os
from datetime import datetime
from botocore.exceptions import ClientError, NoCredentialsError

logger = logging.getLogger(__name__)

# CloudWatch namespace for all SmartSpend custom metrics
METRIC_NAMESPACE = os.getenv('CLOUDWATCH_NAMESPACE', 'SmartSpend/Application')
AWS_REGION = os.getenv('AWS_REGION', 'us-east-1')


class CloudWatchMetrics:
    """
    Publishes custom application metrics to AWS CloudWatch.
    
    Usage:
        metrics = CloudWatchMetrics()
        metrics.put_transaction_count(5)
        metrics.put_error_count(1)
        metrics.put_budget_utilization(user_id=1, percentage=85.5)
        metrics.put_response_latency(endpoint='/api/transactions', latency_ms=120.5)
    """

    def __init__(self, namespace=None, region=None):
        self.namespace = namespace or METRIC_NAMESPACE
        self.region = region or AWS_REGION
        self._client = None
        self._enabled = True

        try:
            self._client = boto3.client(
                'cloudwatch',
                region_name=self.region
            )
            logger.info(f"CloudWatch metrics client initialized — namespace: {self.namespace}, region: {self.region}")
        except NoCredentialsError:
            logger.warning("AWS credentials not found. CloudWatch metrics publishing disabled.")
            self._enabled = False
        except Exception as e:
            logger.warning(f"Failed to initialize CloudWatch client: {e}. Metrics publishing disabled.")
            self._enabled = False

    def _put_metric(self, metric_name, value, unit, dimensions=None):
        """
        Core metric publisher. Sends a single metric data point to CloudWatch.
        
        Args:
            metric_name: Name of the metric (e.g., 'TransactionCount')
            value: Numeric value of the metric
            unit: CloudWatch unit (Count, Percent, Milliseconds, etc.)
            dimensions: Optional list of {'Name': str, 'Value': str} dicts
        """
        if not self._enabled:
            logger.debug(f"Metrics disabled — skipping {metric_name}={value}")
            return False

        metric_data = {
            'MetricName': metric_name,
            'Value': value,
            'Unit': unit,
            'Timestamp': datetime.utcnow(),
        }

        if dimensions:
            metric_data['Dimensions'] = dimensions
        else:
            # Default dimension: Environment
            metric_data['Dimensions'] = [
                {'Name': 'Environment', 'Value': os.getenv('APP_ENVIRONMENT', 'production')},
                {'Name': 'Service', 'Value': 'smartspend-api'}
            ]

        try:
            self._client.put_metric_data(
                Namespace=self.namespace,
                MetricData=[metric_data]
            )
            logger.debug(f"Published metric: {metric_name}={value} {unit}")
            return True
        except NoCredentialsError:
            logger.warning("AWS credentials not available. Disabling CloudWatch metrics.")
            self._enabled = False
            return False
        except ClientError as e:
            logger.error(f"Failed to publish metric {metric_name}: {e}")
            return False
        except Exception as e:
            logger.warning(f"CloudWatch metric publish failed: {e}. Disabling metrics.")
            self._enabled = False
            return False

    def put_transaction_count(self, count=1):
        """Record number of transactions processed."""
        return self._put_metric('TransactionCount', count, 'Count')

    def put_error_count(self, count=1):
        """Record application error occurrences."""
        return self._put_metric('AppErrorCount', count, 'Count')

    def put_budget_utilization(self, user_id, percentage):
        """
        Record budget utilization percentage for a specific user.
        Triggers BudgetOverspendAlarm when > 100%.
        
        Args:
            user_id: The user's ID
            percentage: Budget utilization as a percentage (0-100+)
        """
        dimensions = [
            {'Name': 'Environment', 'Value': os.getenv('APP_ENVIRONMENT', 'production')},
            {'Name': 'Service', 'Value': 'smartspend-api'},
            {'Name': 'UserId', 'Value': str(user_id)}
        ]
        return self._put_metric('BudgetUtilization', percentage, 'Percent', dimensions)

    def put_active_users(self, count):
        """Record the current number of active user sessions."""
        return self._put_metric('ActiveUsers', count, 'Count')

    def put_response_latency(self, endpoint, latency_ms):
        """
        Record API response latency in milliseconds.
        
        Args:
            endpoint: The API endpoint path (e.g., '/api/transactions')
            latency_ms: Response time in milliseconds
        """
        dimensions = [
            {'Name': 'Environment', 'Value': os.getenv('APP_ENVIRONMENT', 'production')},
            {'Name': 'Service', 'Value': 'smartspend-api'},
            {'Name': 'Endpoint', 'Value': endpoint}
        ]
        return self._put_metric('ResponseLatency', latency_ms, 'Milliseconds', dimensions)

    def put_health_check_status(self, healthy=True):
        """Record health check status (1 = healthy, 0 = unhealthy)."""
        return self._put_metric('HealthCheckStatus', 1.0 if healthy else 0.0, 'Count')

    def put_batch_metrics(self, metrics_list):
        """
        Publish multiple metrics in a single API call (max 1000 per call).
        
        Args:
            metrics_list: List of dicts with keys: MetricName, Value, Unit, Dimensions (optional)
        """
        if not self._enabled:
            return False

        metric_data = []
        for m in metrics_list:
            entry = {
                'MetricName': m['MetricName'],
                'Value': m['Value'],
                'Unit': m['Unit'],
                'Timestamp': datetime.utcnow(),
                'Dimensions': m.get('Dimensions', [
                    {'Name': 'Environment', 'Value': os.getenv('APP_ENVIRONMENT', 'production')},
                    {'Name': 'Service', 'Value': 'smartspend-api'}
                ])
            }
            metric_data.append(entry)

        try:
            # CloudWatch accepts max 1000 metrics per call
            for i in range(0, len(metric_data), 1000):
                batch = metric_data[i:i + 1000]
                self._client.put_metric_data(
                    Namespace=self.namespace,
                    MetricData=batch
                )
            logger.info(f"Published batch of {len(metric_data)} metrics")
            return True
        except ClientError as e:
            logger.error(f"Failed to publish batch metrics: {e}")
            return False


class LatencyTracker:
    """
    Context manager to automatically measure and publish API response latency.
    
    Usage:
        metrics = CloudWatchMetrics()
        with LatencyTracker(metrics, '/api/transactions'):
            # ... handle request ...
            pass
    """

    def __init__(self, metrics_client, endpoint):
        self.metrics = metrics_client
        self.endpoint = endpoint
        self.start_time = None

    def __enter__(self):
        self.start_time = time.time()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        elapsed_ms = (time.time() - self.start_time) * 1000
        self.metrics.put_response_latency(self.endpoint, elapsed_ms)
        if exc_type:
            self.metrics.put_error_count(1)
        return False  # Don't suppress exceptions
