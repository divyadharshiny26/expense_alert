#!/bin/bash
# ================================================
# SmartSpend AI — AWS Deployment Script
# ================================================
# Builds Docker image, pushes to ECR, deploys CloudFormation stack
# 
# Prerequisites:
#   - AWS CLI configured with appropriate credentials
#   - Docker installed and running
#   - .env file with AWS configuration
#
# Usage:
#   chmod +x scripts/deploy.sh
#   ./scripts/deploy.sh [--stack-only | --docker-only | --full]
# ================================================

set -euo pipefail

# ── Configuration ──
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

# Load environment variables
if [ -f "$PROJECT_DIR/.env" ]; then
    export $(grep -v '^#' "$PROJECT_DIR/.env" | xargs)
    echo "✅ Loaded .env configuration"
else
    echo "⚠️  No .env file found. Using defaults/environment variables."
fi

# Defaults
AWS_REGION="${AWS_REGION:-us-east-1}"
AWS_ACCOUNT_ID="${AWS_ACCOUNT_ID:-$(aws sts get-caller-identity --query Account --output text 2>/dev/null || echo 'UNKNOWN')}"
ECR_REPOSITORY="${ECR_REPOSITORY:-smartspend-api}"
STACK_NAME="${STACK_NAME:-SmartSpendMonitoring}"
ALERT_EMAIL="${ALERT_EMAIL:-your-email@example.com}"
IMAGE_TAG="$(date +%Y%m%d-%H%M%S)"
ECR_URI="${AWS_ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com/${ECR_REPOSITORY}"

echo ""
echo "╔════════════════════════════════════════════════════╗"
echo "║     SmartSpend AI — AWS Deployment Pipeline        ║"
echo "╠════════════════════════════════════════════════════╣"
echo "║  Region:      ${AWS_REGION}                              ║"
echo "║  Account:     ${AWS_ACCOUNT_ID}                        ║"
echo "║  Repository:  ${ECR_REPOSITORY}                         ║"
echo "║  Stack:       ${STACK_NAME}                    ║"
echo "║  Image Tag:   ${IMAGE_TAG}                  ║"
echo "╚════════════════════════════════════════════════════╝"
echo ""

# ── Parse Arguments ──
MODE="${1:---full}"

# ──────────────────────────────────────────────────
# Step 1: Create ECR Repository (if not exists)
# ──────────────────────────────────────────────────
create_ecr_repo() {
    echo "📦 Step 1: Ensuring ECR repository exists..."
    
    aws ecr describe-repositories \
        --repository-names "$ECR_REPOSITORY" \
        --region "$AWS_REGION" > /dev/null 2>&1 || \
    aws ecr create-repository \
        --repository-name "$ECR_REPOSITORY" \
        --region "$AWS_REGION" \
        --image-scanning-configuration scanOnPush=true \
        --encryption-configuration encryptionType=AES256
    
    echo "   ✅ ECR repository ready: ${ECR_REPOSITORY}"
}

# ──────────────────────────────────────────────────
# Step 2: Build Docker Image
# ──────────────────────────────────────────────────
build_image() {
    echo "🔨 Step 2: Building Docker image..."
    
    cd "$PROJECT_DIR"
    
    docker build \
        --tag "${ECR_REPOSITORY}:${IMAGE_TAG}" \
        --tag "${ECR_REPOSITORY}:latest" \
        --file Dockerfile \
        .
    
    echo "   ✅ Image built: ${ECR_REPOSITORY}:${IMAGE_TAG}"
}

# ──────────────────────────────────────────────────
# Step 3: Push to ECR
# ──────────────────────────────────────────────────
push_to_ecr() {
    echo "🚀 Step 3: Pushing image to ECR..."
    
    # Authenticate Docker to ECR
    aws ecr get-login-password --region "$AWS_REGION" | \
        docker login --username AWS --password-stdin "${AWS_ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com"
    
    # Tag for ECR
    docker tag "${ECR_REPOSITORY}:${IMAGE_TAG}" "${ECR_URI}:${IMAGE_TAG}"
    docker tag "${ECR_REPOSITORY}:latest" "${ECR_URI}:latest"
    
    # Push both tags
    docker push "${ECR_URI}:${IMAGE_TAG}"
    docker push "${ECR_URI}:latest"
    
    echo "   ✅ Image pushed to ECR: ${ECR_URI}:${IMAGE_TAG}"
}

# ──────────────────────────────────────────────────
# Step 4: Deploy CloudFormation Stack
# ──────────────────────────────────────────────────
deploy_stack() {
    echo "☁️  Step 4: Deploying CloudFormation stack..."
    
    TEMPLATE_FILE="$PROJECT_DIR/aws/cloudformation-stack.yaml"
    
    if [ ! -f "$TEMPLATE_FILE" ]; then
        echo "   ❌ CloudFormation template not found at: $TEMPLATE_FILE"
        exit 1
    fi
    
    # Validate template
    echo "   🔍 Validating template..."
    aws cloudformation validate-template \
        --template-body "file://${TEMPLATE_FILE}" \
        --region "$AWS_REGION" > /dev/null
    echo "   ✅ Template valid"
    
    # Deploy/Update stack
    echo "   📤 Deploying stack: ${STACK_NAME}..."
    aws cloudformation deploy \
        --template-file "$TEMPLATE_FILE" \
        --stack-name "$STACK_NAME" \
        --region "$AWS_REGION" \
        --parameter-overrides \
            AlertEmail="$ALERT_EMAIL" \
            ContainerImage="${ECR_URI}:${IMAGE_TAG}" \
            Environment="production" \
        --capabilities CAPABILITY_IAM CAPABILITY_NAMED_IAM \
        --no-fail-on-empty-changeset
    
    echo "   ✅ Stack deployed successfully"
    
    # Display outputs
    echo ""
    echo "📊 Stack Outputs:"
    aws cloudformation describe-stacks \
        --stack-name "$STACK_NAME" \
        --region "$AWS_REGION" \
        --query 'Stacks[0].Outputs[*].[OutputKey,OutputValue]' \
        --output table
}

# ──────────────────────────────────────────────────
# Step 5: Verify Deployment
# ──────────────────────────────────────────────────
verify_deployment() {
    echo ""
    echo "🔍 Step 5: Verifying deployment..."
    
    # Get ALB URL from stack outputs
    ALB_URL=$(aws cloudformation describe-stacks \
        --stack-name "$STACK_NAME" \
        --region "$AWS_REGION" \
        --query 'Stacks[0].Outputs[?OutputKey==`LoadBalancerURL`].OutputValue' \
        --output text 2>/dev/null || echo "")
    
    if [ -n "$ALB_URL" ]; then
        echo "   🌐 Application URL: http://${ALB_URL}"
        echo "   🏥 Health Check: http://${ALB_URL}/health"
        echo ""
        
        # Wait for service to stabilize
        echo "   ⏳ Waiting for service to stabilize (30s)..."
        sleep 30
        
        # Test health endpoint
        echo "   🏥 Testing health endpoint..."
        HTTP_CODE=$(curl -s -o /dev/null -w "%{http_code}" "http://${ALB_URL}/health" 2>/dev/null || echo "000")
        
        if [ "$HTTP_CODE" = "200" ]; then
            echo "   ✅ Health check PASSED (HTTP 200)"
        else
            echo "   ⚠️  Health check returned HTTP ${HTTP_CODE}"
            echo "   ℹ️  Service may still be starting up. Check ECS console."
        fi
    fi
    
    # Check CloudWatch alarms
    echo ""
    echo "📊 CloudWatch Alarms Status:"
    aws cloudwatch describe-alarms \
        --alarm-name-prefix "SmartSpend" \
        --region "$AWS_REGION" \
        --query 'MetricAlarms[*].[AlarmName,StateValue]' \
        --output table 2>/dev/null || echo "   ⚠️  No alarms found yet"
    
    echo ""
    echo "╔════════════════════════════════════════════════════╗"
    echo "║        ✅ Deployment Complete!                     ║"
    echo "╚════════════════════════════════════════════════════╝"
    echo ""
    echo "📧 Important: Check your email ($ALERT_EMAIL) to"
    echo "   confirm the SNS subscription for alert notifications."
    echo ""
}

# ──────────────────────────────────────────────────
# Execute based on mode
# ──────────────────────────────────────────────────
case "$MODE" in
    --docker-only)
        create_ecr_repo
        build_image
        push_to_ecr
        ;;
    --stack-only)
        deploy_stack
        ;;
    --full|*)
        create_ecr_repo
        build_image
        push_to_ecr
        deploy_stack
        verify_deployment
        ;;
esac
