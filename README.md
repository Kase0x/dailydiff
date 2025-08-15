# Daily Differential Time Tracker

A Flask-based web application for automating daily time entries in ConnectWise PSA. This application helps manage daily differential and dispatch time tracking with automated submission capabilities.
In all honestly, I just got lazy of doing math and adding a time entry every day. 
I think the amount of time I've saved from this project vs the time it took to write it up has about broken even by now... So I got that going for me too. 

## Features

- **Automated Time Entry**: Creates daily differential/dispatch time entries in ConnectWise PSA
- **User Management**: User authentication via Authentik headers
- **Flexible Date Ranges**: Submit time entries for specific date ranges
- **Auto-Submit**: Scheduled automatic submissions at 5 PM on weekdays
- **Time Validation**: Ensures proper time calculations and prevents duplicate entries
- **Resource Management**: Automatically marks scheduled entries as complete
- **Alert System**: Database-driven notification system for users

## Architecture

- **Backend**: Flask web framework with SQLAlchemy ORM
- **Database**: SQLite for user settings and alerts
- **Scheduler**: APScheduler for automated daily submissions
- **Frontend**: Bootstrap-based responsive UI
- **Authentication**: Header-based authentication via Authentik
- **API Integration**: ConnectWise PSA REST API

## Requirements

- Python 3.8+
- ConnectWise PSA account with API access
- Authentik authentication proxy (for production)

## Environment Variables

Create a `.env` file with the following variables:

```env
SECRET_KEY=your_flask_secret_key
COMPANY_SHORT=your_connectwise_company_code
PUBLICKEY=your_connectwise_public_key
PRIVATEKEY=your_connectwise_private_key
CLIENTID=your_connectwise_client_id
COMPANYID=your_company_id
COMPANY=your_company_identifier
COMPANY_CUSTOMER=your_company_name
MOBILEGUID=your_mobile_guid
```

## Usage

### Manual Time Entry

1. Select your name from the dropdown
2. Choose start and end dates
3. Set start and stop times
4. Select differential type (Daily Differential or Daily Dispatch)
5. Click "Start" to submit entries

### Auto-Submit Configuration

1. Configure your preferred settings manually first
2. Enable auto-submit toggle
3. System will automatically submit at 5 PM on weekdays

## API Integration

The application integrates with ConnectWise PSA API v4.6 for:

- **Time Entries**: Creates and manages time entries
- **Service Tickets**: Retrieves daily differential/dispatch tickets
- **Schedule Entries**: Marks resource entries as complete
- **Members**: Fetches active team members

## Database Schema

### Users Table
- User settings and preferences
- Start/stop times
- Auto-submit preferences
- Authentication mapping

### Alerts Table
- System notifications
- User-specific messages
- Acknowledgment tracking

## Time Calculation Logic

- Automatically adds 1-hour lunch break to calculations
- Rounds time entries to nearest quarter hour
- Validates against existing entries to prevent duplicates
- Handles timezone conversions (Pacific Time to UTC)

## Security Features

- Environment variable-based configuration
- API key authentication with ConnectWise
- Header-based user authentication
- Request logging with IP tracking

## Monitoring & Logging

- Comprehensive request logging
- Error handling with user-friendly messages
- Alert system for tracking issues
- Timezone-aware timestamps
