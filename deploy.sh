#!/bin/bash

# Telegram Bot Deployment Script
# This script helps you deploy your Telegram bot to various platforms

echo "🤖 Telegram Bot Deployment Script"
echo "=================================="

# Check if git is initialized
if [ ! -d ".git" ]; then
    echo "📁 Initializing git repository..."
    git init
    git add .
    git commit -m "Initial commit"
fi

# Function to deploy to Railway
deploy_railway() {
    echo "🚂 Deploying to Railway..."
    
    # Check if Railway CLI is installed
    if ! command -v railway &> /dev/null; then
        echo "❌ Railway CLI not found. Installing..."
        npm install -g @railway/cli
    fi
    
    # Login to Railway
    echo "🔐 Logging into Railway..."
    railway login
    
    # Initialize and deploy
    echo "🚀 Deploying..."
    railway init
    railway up
    
    echo "✅ Railway deployment initiated!"
    echo "📝 Don't forget to set your environment variables in the Railway dashboard"
}

# Function to deploy to Heroku
deploy_heroku() {
    echo "🦸 Deploying to Heroku..."
    
    # Check if Heroku CLI is installed
    if ! command -v heroku &> /dev/null; then
        echo "❌ Heroku CLI not found. Installing..."
        curl https://cli-assets.heroku.com/install.sh | sh
    fi
    
    # Login to Heroku
    echo "🔐 Logging into Heroku..."
    heroku login
    
    # Create app
    echo "🏗️ Creating Heroku app..."
    heroku create
    
    # Set environment variables
    echo "🔧 Setting environment variables..."
    echo "Please enter your environment variables:"
    
    read -p "TELEGRAM_BOT_TOKEN: " BOT_TOKEN
    read -p "TELEGRAM_CHAT_ID: " CHAT_ID
    read -p "UPSTOX_API_KEY: " API_KEY
    read -p "UPSTOX_API_SECRET: " API_SECRET
    read -p "UPSTOX_ACCESS_TOKEN: " ACCESS_TOKEN
    
    heroku config:set TELEGRAM_BOT_TOKEN="$BOT_TOKEN"
    heroku config:set TELEGRAM_CHAT_ID="$CHAT_ID"
    heroku config:set UPSTOX_API_KEY="$API_KEY"
    heroku config:set UPSTOX_API_SECRET="$API_SECRET"
    heroku config:set UPSTOX_ACCESS_TOKEN="$ACCESS_TOKEN"
    
    # Deploy
    echo "🚀 Deploying to Heroku..."
    git add .
    git commit -m "Deploy to Heroku"
    git push heroku main
    
    # Scale to worker
    echo "⚙️ Scaling to worker dyno..."
    heroku ps:scale worker=1
    
    echo "✅ Heroku deployment completed!"
}

# Function to build Docker image
build_docker() {
    echo "🐳 Building Docker image..."
    docker build -t telegram-bot .
    echo "✅ Docker image built successfully!"
    echo "📝 To run the container, use:"
    echo "docker run -d -e TELEGRAM_BOT_TOKEN=your_token -e TELEGRAM_CHAT_ID=your_chat_id -e UPSTOX_API_KEY=your_key -e UPSTOX_API_SECRET=your_secret -e UPSTOX_ACCESS_TOKEN=your_token --name telegram-bot telegram-bot"
}

# Main menu
echo "Choose your deployment platform:"
echo "1) Railway (Recommended - Free tier available)"
echo "2) Heroku"
echo "3) Build Docker image"
echo "4) Exit"

read -p "Enter your choice (1-4): " choice

case $choice in
    1)
        deploy_railway
        ;;
    2)
        deploy_heroku
        ;;
    3)
        build_docker
        ;;
    4)
        echo "👋 Goodbye!"
        exit 0
        ;;
    *)
        echo "❌ Invalid choice. Please run the script again."
        exit 1
        ;;
esac

echo ""
echo "🎉 Deployment process completed!"
echo "📖 Check the README.md for detailed instructions and troubleshooting."