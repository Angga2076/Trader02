# Overview

This is a Telegram bot for cryptocurrency trading automation on the Indodax exchange (Indonesian cryptocurrency exchange). The bot provides real-time monitoring, trading capabilities, and notifications for SOL/USDT trading pairs through a Telegram interface. It integrates with Indodax's API for executing trades and retrieving market data, while using matplotlib for generating price charts and visualizations.

# User Preferences

Preferred communication style: Simple, everyday language.

# System Architecture

## Bot Framework
- **Telegram Bot API**: Uses the `telebot` library as the primary interface for user interactions
- **Command-based Architecture**: Implements a command-driven interface where users can trigger specific trading actions through Telegram commands
- **Owner-only Access**: Restricts bot usage to a single owner ID for security purposes

## Trading Integration
- **Indodax API Integration**: Direct integration with Indodax cryptocurrency exchange API for SOL/USDT trading
- **HMAC Authentication**: Implements HMAC-SHA512 signature generation for secure API authentication
- **RESTful API Communication**: Uses HTTP requests with proper error handling and timeouts

## Data Visualization
- **Chart Generation**: Uses matplotlib for creating price charts and trading visualizations
- **Real-time Data**: Fetches live market data from ticker endpoints for current price information

## Configuration Management
- **Environment Variables**: Uses environment-based configuration for sensitive data (API keys, bot tokens, owner ID)
- **Centralized Settings**: All configuration parameters are defined at the top of the application for easy management

## Error Handling & Logging
- **Structured Logging**: Implements comprehensive logging with timestamps and log levels
- **Graceful Degradation**: Handles API failures and network issues without crashing the bot
- **Input Validation**: Validates environment variables and API responses before processing

# External Dependencies

## Cryptocurrency Exchange
- **Indodax API**: Indonesian cryptocurrency exchange for trading SOL/USDT pairs
- **API Authentication**: Requires API key and secret for authenticated endpoints

## Messaging Platform
- **Telegram Bot API**: For bot communication and user interface
- **Bot Token**: Required for Telegram bot authentication and message handling

## Python Libraries
- **telebot**: Telegram Bot API wrapper for Python
- **requests**: HTTP library for API communications
- **matplotlib**: Plotting library for chart generation
- **hmac/hashlib**: Built-in libraries for API signature generation

## Environment Variables
- `INDODAX_KEY`: API key for Indodax exchange
- `INDODAX_SECRET`: API secret for request signing
- `TELEGRAM_TOKEN`: Bot token from Telegram BotFather
- `OWNER_ID`: Telegram user ID for bot access control