# ASUKA OCPP v2.0.1 - Web Interface

A modern, web-based OCPP operator interface built with Flask for managing charging stations, transactions, and OCPP operations. This application provides a comprehensive dashboard for OCPP 2.0.1 charging station management.

## 🚀 Features

- **Modern Web Interface**: Clean, responsive Bootstrap 5 UI
- **JWT Authentication**: Secure login system with configurable credentials
- **Comprehensive OCPP Operations**: Full support for OCPP 2.0.1 operations
- **Real-time Data**: Live meter values, transaction status, and station monitoring
- **Modular Architecture**: Clean separation of concerns with proper code organization
- **Database Integration**: PostgreSQL integration with connection pooling
- **RESTful API**: JSON-based API endpoints for external integrations

## 🏗️ Architecture

The application follows a modern Flask application factory pattern with proper separation of concerns:

```
OCPP201_UI/
├── app/
│   ├── __init__.py              # Application factory
│   ├── config.py               # Configuration management
│   ├── database.py             # Database connection pooling
│   ├── auth.py                 # JWT authentication
│   ├── logging.py              # Logging configuration
│   ├── exceptions.py           # Custom exceptions
│   ├── validators.py           # Input validation
│   ├── routes/                 # Route blueprints
│   │   ├── main_routes.py      # Dashboard routes
│   │   ├── auth_routes.py      # Authentication routes
│   │   ├── api_routes.py       # REST API endpoints
│   │   └── operation_routes.py # OCPP operation routes
│   ├── services/               # Business logic
│   │   └── ocpp_service.py     # OCPP service layer
│   ├── templates/              # Jinja2 templates
│   │   ├── base.html           # Base template
│   │   ├── dashboard.html      # Main dashboard
│   │   └── tabs/               # Individual tab templates
│   └── static/                 # Static assets
│       └── js/
│           └── dashboard.js    # Client-side JavaScript
├── config.json                 # Application configuration
├── run.py                      # Application entry point
└── README.md                   # This file
```

## 📋 Requirements

- **Python**: 3.8+
- **Database**: PostgreSQL 12+
- **Dependencies**:
  - Flask 2.3+
  - psycopg2-binary
  - PyJWT
  - requests

## 🛠️ Installation

1. **Clone the repository**:

   ```bash
   git clone <repository-url>
   cd OCPP201_UI
   ```

2. **Install dependencies**:

   ```bash
   pip install -r requirements.txt
   ```

3. **Configure the application**:
   Edit `config.json` with your settings:

   ```json
   {
     "database": {
       "host": "localhost",
       "port": 5432,
       "name": "your_database",
       "user": "your_username",
       "password": "your_password"
     },
     "core": {
       "base_url": "http://localhost:8080",
       "tenant_id": "your_tenant_id"
     },
     "auth": {
       "username": "asuka",
       "password": "asuka123",
       "jwt_secret": "your-secret-key",
       "jwt_timeout_hours": 24
     },
     "flask": {
       "host": "0.0.0.0",
       "port": 8089
     }
   }
   ```

4. **Run the application**:

   ```bash
   python run.py
   ```

5. **Access the web interface**:
   Open your browser and navigate to `http://localhost:8089`

## 🔐 Authentication

The application uses JWT (JSON Web Tokens) for authentication:

- **Default Credentials**: `asuka` / `asuka123`
- **Configurable**: Update credentials in `config.json`
- **Session Management**: Automatic token refresh and timeout handling
- **Security**: Password hashing and secure token storage

## 📊 Dashboard Features

### 1. Remote Operations

- **Remote Start/Stop**: Control charging sessions remotely
- **Real-time Status**: Live charger status monitoring
- **Transaction Management**: View and manage active transactions

### 2. Station Management

- **Add/Delete Stations**: Manage charging station registration
- **Status Monitoring**: Real-time station status updates
- **Configuration**: Station-specific settings

### 3. ID Token Management

- **Token Creation**: Add new ID tokens for authorization
- **Token Deletion**: Remove expired or unused tokens
- **Status Tracking**: Monitor token usage and status

### 4. Transaction Monitoring

- **Active Transactions**: View all active charging sessions
- **Transaction History**: Historical transaction data
- **Status Updates**: Real-time transaction status

### 5. Reservation Management

- **Create Reservations**: Schedule charging sessions
- **Reservation History**: View and manage reservations
- **Expiry Management**: Automatic reservation expiry handling

### 6. Meter Values

- **Real-time Monitoring**: Live energy, power, and voltage data
- **Historical Data**: Meter value history and trends
- **Data Visualization**: Clean, organized data presentation

### 7. Charging Profiles

- **Profile Management**: Create and manage charging profiles
- **Schedule Control**: Time-based charging schedules
- **Rate Limiting**: Power and current limiting profiles

### 8. Composite Schedule

- **Schedule Requests**: Request composite charging schedules
- **Schedule Display**: Visual schedule representation
- **Period Management**: Manage charging periods

### 9. Advanced Operations

- **Reset Operations**: Reset charging stations
- **Connector Management**: Unlock connectors remotely
- **Message Triggering**: Trigger specific OCPP messages
- **Availability Control**: Change station availability

### 10. Firmware Management

- **Firmware Updates**: Deploy firmware updates to stations
- **Update Scheduling**: Schedule firmware installations
- **Retry Management**: Configure update retry policies

## 🔧 Configuration

### Database Configuration

The application supports PostgreSQL with connection pooling:

```json
{
  "database": {
    "host": "localhost",
    "port": 5432,
    "name": "ocpp_database",
    "user": "ocpp_user",
    "password": "secure_password"
  }
}
```

### Core Server Configuration

Configure the citrineOS core server connection:

```json
{
  "core": {
    "base_url": "http://localhost:8080",
    "tenant_id": "your_tenant_id"
  }
}
```

### Authentication Configuration

Customize authentication settings:

```json
{
  "auth": {
    "username": "admin",
    "password": "secure_password",
    "jwt_secret": "your-256-bit-secret",
    "jwt_timeout_hours": 24
  }
}
```

## 🗄️ Database Schema

The application works with the following PostgreSQL tables:

### IdTokens Table

```sql
CREATE TABLE "IdTokens" (
    id SERIAL PRIMARY KEY,
    "idToken" VARCHAR NOT NULL,
    "type" VARCHAR NOT NULL,
    "createdAt" TIMESTAMP DEFAULT NOW(),
    "updatedAt" TIMESTAMP DEFAULT NOW()
);
```

### IdTokenInfos Table

```sql
CREATE TABLE "IdTokenInfos" (
    id SERIAL PRIMARY KEY,
    "status" VARCHAR NOT NULL DEFAULT 'Accepted',
    "cacheExpiryDateTime" TIMESTAMP,
    "chargingPriority" INTEGER,
    "language1" VARCHAR,
    "groupIdTokenId" INTEGER,
    "language2" VARCHAR,
    "personalMessage" VARCHAR,
    "createdAt" TIMESTAMP DEFAULT NOW(),
    "updatedAt" TIMESTAMP DEFAULT NOW(),
    "tenantId" VARCHAR
);
```

### Authorizations Table

```sql
CREATE TABLE "Authorizations" (
    id SERIAL PRIMARY KEY,
    "allowedConnectorTypes" VARCHAR,
    "disallowedEvseIdPrefixes" VARCHAR,
    "idTokenId" INTEGER REFERENCES "IdTokens"(id),
    "idTokenInfoId" INTEGER REFERENCES "IdTokenInfos"(id),
    "createdAt" TIMESTAMP DEFAULT NOW(),
    "updatedAt" TIMESTAMP DEFAULT NOW(),
    "tenantId" VARCHAR,
    "concurrentTransaction" BOOLEAN DEFAULT false
);
```

### ChargingStations Table

```sql
CREATE TABLE "ChargingStations" (
    id VARCHAR PRIMARY KEY,
    "isOnline" BOOLEAN DEFAULT false,
    "protocol" VARCHAR DEFAULT 'OCPP201',
    "createdAt" TIMESTAMP DEFAULT NOW(),
    "updatedAt" TIMESTAMP DEFAULT NOW()
);
```

## 🔌 API Endpoints

The application provides RESTful API endpoints for external integrations:

### Authentication

- `POST /login` - User authentication
- `POST /logout` - User logout

### OCPP Operations

- `POST /op/remote-start` - Remote start transaction
- `POST /op/remote-stop` - Remote stop transaction
- `POST /op/add-station` - Add charging station
- `POST /op/delete-station` - Delete charging station
- `POST /op/create-reservation` - Create reservation
- `POST /op/cancel-reservation` - Cancel reservation
- `POST /op/set-charging-profile` - Set charging profile
- `POST /op/clear-charging-profile` - Clear charging profile
- `POST /op/start-transaction-with-profile` - Start transaction with profile
- `POST /op/get-composite-schedule` - Get composite schedule
- `POST /op/reset-charger` - Reset charger
- `POST /op/unlock-connector` - Unlock connector
- `POST /op/trigger-message` - Trigger OCPP message
- `POST /op/change-availability` - Change availability
- `POST /op/update-firmware` - Update firmware

### API Data Endpoints

- `GET /api/transactions/<station_id>` - Get transactions for station
- `GET /api/charger-status/<station_id>` - Get charger status
- `GET /api/meter-values/<station_id>` - Get meter values
- `GET /api/composite-schedule/<station_id>` - Get composite schedule

## 🚨 Troubleshooting

### Common Issues

1. **Database Connection Errors**

   - Verify PostgreSQL is running
   - Check database credentials in `config.json`
   - Ensure database tables exist

2. **Authentication Issues**

   - Verify credentials in `config.json`
   - Check JWT secret configuration
   - Clear browser cookies if needed

3. **Core Server Connection**

   - Verify citrineOS core server is running
   - Check core server URL and tenant ID
   - Ensure network connectivity

4. **Template Errors**
   - Verify all template files exist in `app/templates/`
   - Check Jinja2 syntax in templates
   - Ensure proper template inheritance

### Logging

The application uses structured logging. Check logs for detailed error information:

```bash
tail -f flask_log.txt
```

## 🔄 Development

### Code Structure

The application follows clean architecture principles:

- **Routes**: Handle HTTP requests and responses
- **Services**: Contain business logic
- **Templates**: Handle presentation logic
- **Static Files**: Client-side assets
- **Configuration**: Centralized configuration management

### Adding New Features

1. Create route handlers in `app/routes/`
2. Add business logic in `app/services/`
3. Create templates in `app/templates/`
4. Add client-side code in `app/static/js/`
5. Update configuration as needed

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## 📞 Support

For support and questions:

- Create an issue in the repository
- Check the troubleshooting section
- Review the configuration documentation

---

**ASUKA OCPP v2.0.1** - Modern OCPP Management Interface
