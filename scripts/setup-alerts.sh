#!/bin/bash
# ================================================
# SmartSpend AI — Manual Alert & SNS Setup Script
# ================================================
# Creates CloudWatch alarms and SNS topic/subscriptions
# using AWS CLI commands. Use this for manual setup
# or as a reference for the CloudFormation template.
#
# Usage:
#   chmod +x scripts/setup-alerts.sh
#   ./scripts/setup-alerts.sh
# ================================================

set -euo pipefail

# ── Configuration ──
AWS_REGION="${AWS_REGION:-us-east-1}"
ALERT_EMAIL="${ALERT_EMAIL:-your-email@example.com}"
SNS_TOPIC_NAME="SmartSpendAlerts"
ECS_CLUSTER_NAME="SmartSpendCluster"
ECS_SERVICE_NAME="SmartSpendService"
CW_NAMESPACE="SmartSpend/Application"

echo ""
echo "╔════════════════════════════════════════════════════╗"
echo "║   SmartSpend — CloudWatch & SNS Alert Setup        ║"
echo "╠════════════════════════════════════════════════════╣"
echo "║  Region:  ${AWS_REGION}                                  ║"
echo "║  Email:   ${ALERT_EMAIL}                ║"
echo "╚════════════════════════════════════════════════════╝"
echo ""

# ──────────────────────────────────────────────────
# Step 1: Create SNS Topic
# ──────────────────────────────────────────────────
echo "📬 Step 1: Creating SNS Topic..."

SNS_TOPIC_ARN=$(aws sns create-topic \
    --name "$SNS_TOPIC_NAME" \
    --region "$AWS_REGION" \
    --query 'TopicArn' \
    --output text)

echo "   ✅ SNS Topic Created: ${SNS_TOPIC_ARN}"

# ──────────────────────────────────────────────────
# Step 2: Subscribe Email to SNS Topic
# ──────────────────────────────────────────────────
echo "📧 Step 2: Subscribing email: ${ALERT_EMAIL}..."

aws sns subscribe \
    --topic-arn "$SNS_TOPIC_ARN" \
    --protocol email \
    --notification-endpoint "$ALERT_EMAIL" \
    --region "$AWS_REGION"

echo "   ✅ Subscription created. Check your email to CONFIRM the subscription!"
echo "   ⚠️  You must confirm the subscription before alerts will be delivered."
echo ""

# ──────────────────────────────────────────────────
# Step 3: Create CloudWatch Alarms
# ──────────────────────────────────────────────────
echo "🔔 Step 3: Creating CloudWatch Alarms..."

# --- Alarm 1: High CPU Utilization ---
echo "   📊 Creating: HighCPUAlarm (CPU > 80%)..."
aws cloudwatch put-metric-alarm \
    --alarm-name "SmartSpend-HighCPU" \
    --alarm-description "Alert when ECS CPU utilization exceeds 80% for 5 minutes" \
    --metric-name "CPUUtilization" \
    --namespace "AWS/ECS" \
    --statistic "Average" \
    --period 300 \
    --threshold 80 \
    --comparison-operator "GreaterThanThreshold" \
    --evaluation-periods 2 \
    --alarm-actions "$SNS_TOPIC_ARN" \
    --ok-actions "$SNS_TOPIC_ARN" \
    --dimensions "Name=ClusterName,Value=${ECS_CLUSTER_NAME}" "Name=ServiceName,Value=${ECS_SERVICE_NAME}" \
    --treat-missing-data "notBreaching" \
    --region "$AWS_REGION"
echo "   ✅ HighCPUAlarm created"

# --- Alarm 2: High Memory Utilization ---
echo "   📊 Creating: HighMemoryAlarm (Memory > 80%)..."
aws cloudwatch put-metric-alarm \
    --alarm-name "SmartSpend-HighMemory" \
    --alarm-description "Alert when ECS memory utilization exceeds 80% for 5 minutes" \
    --metric-name "MemoryUtilization" \
    --namespace "AWS/ECS" \
    --statistic "Average" \
    --period 300 \
    --threshold 80 \
    --comparison-operator "GreaterThanThreshold" \
    --evaluation-periods 2 \
    --alarm-actions "$SNS_TOPIC_ARN" \
    --ok-actions "$SNS_TOPIC_ARN" \
    --dimensions "Name=ClusterName,Value=${ECS_CLUSTER_NAME}" "Name=ServiceName,Value=${ECS_SERVICE_NAME}" \
    --treat-missing-data "notBreaching" \
    --region "$AWS_REGION"
echo "   ✅ HighMemoryAlarm created"

# --- Alarm 3: Application Error Count ---
echo "   📊 Creating: HighErrorRateAlarm (Errors > 5 in 5min)..."
aws cloudwatch put-metric-alarm \
    --alarm-name "SmartSpend-HighErrorRate" \
    --alarm-description "Alert when application error count exceeds 5 in a 5-minute window" \
    --metric-name "AppErrorCount" \
    --namespace "$CW_NAMESPACE" \
    --statistic "Sum" \
    --period 300 \
    --threshold 5 \
    --comparison-operator "GreaterThanThreshold" \
    --evaluation-periods 1 \
    --alarm-actions "$SNS_TOPIC_ARN" \
    --ok-actions "$SNS_TOPIC_ARN" \
    --dimensions "Name=Environment,Value=production" "Name=Service,Value=smartspend-api" \
    --treat-missing-data "notBreaching" \
    --region "$AWS_REGION"
echo "   ✅ HighErrorRateAlarm created"

# --- Alarm 4: Budget Overspend ---
echo "   📊 Creating: BudgetOverspendAlarm (Utilization > 100%)..."
aws cloudwatch put-metric-alarm \
    --alarm-name "SmartSpend-BudgetOverspend" \
    --alarm-description "Alert when any user's budget utilization exceeds 100%" \
    --metric-name "BudgetUtilization" \
    --namespace "$CW_NAMESPACE" \
    --statistic "Maximum" \
    --period 900 \
    --threshold 100 \
    --comparison-operator "GreaterThanThreshold" \
    --evaluation-periods 1 \
    --alarm-actions "$SNS_TOPIC_ARN" \
    --dimensions "Name=Environment,Value=production" "Name=Service,Value=smartspend-api" \
    --treat-missing-data "notBreaching" \
    --region "$AWS_REGION"
echo "   ✅ BudgetOverspendAlarm created"

# --- Alarm 5: Health Check Failed ---
echo "   📊 Creating: HealthCheckFailedAlarm..."
aws cloudwatch put-metric-alarm \
    --alarm-name "SmartSpend-HealthCheckFailed" \
    --alarm-description "Alert when application health check reports unhealthy status" \
    --metric-name "HealthCheckStatus" \
    --namespace "$CW_NAMESPACE" \
    --statistic "Minimum" \
    --period 60 \
    --threshold 1 \
    --comparison-operator "LessThanThreshold" \
    --evaluation-periods 3 \
    --alarm-actions "$SNS_TOPIC_ARN" \
    --ok-actions "$SNS_TOPIC_ARN" \
    --dimensions "Name=Environment,Value=production" "Name=Service,Value=smartspend-api" \
    --treat-missing-data "breaching" \
    --region "$AWS_REGION"
echo "   ✅ HealthCheckFailedAlarm created"

echo ""

# ──────────────────────────────────────────────────
# Step 4: Send Test Notification
# ──────────────────────────────────────────────────
echo "🧪 Step 4: Sending test notification..."

aws sns publish \
    --topic-arn "$SNS_TOPIC_ARN" \
    --subject "[INFO] SmartSpend: Alert System Configured Successfully" \
    --message "SmartSpend alerting pipeline is now active.\n\nAlarms configured:\n1. HighCPU (>80%)\n2. HighMemory (>80%)\n3. HighErrorRate (>5 errors/5min)\n4. BudgetOverspend (>100%)\n5. HealthCheckFailed\n\nAll alarms will send notifications to: ${ALERT_EMAIL}\n\nTimestamp: $(date -u '+%Y-%m-%dT%H:%M:%SZ')" \
    --region "$AWS_REGION" > /dev/null

echo "   ✅ Test notification sent to: ${ALERT_EMAIL}"

echo ""
echo "╔════════════════════════════════════════════════════╗"
echo "║     ✅ Alert Setup Complete!                       ║"
echo "╠════════════════════════════════════════════════════╣"
echo "║                                                    ║"
echo "║  SNS Topic: ${SNS_TOPIC_NAME}                     ║"
echo "║  Alarms:    5 CloudWatch alarms configured         ║"
echo "║  Email:     ${ALERT_EMAIL}              ║"
echo "║                                                    ║"
echo "║  ⚠️  Remember to confirm your email subscription!  ║"
echo "╚════════════════════════════════════════════════════╝"
echo ""

# Export topic ARN for other scripts
echo "SNS_TOPIC_ARN=${SNS_TOPIC_ARN}"
