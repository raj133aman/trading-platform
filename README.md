# EducateTrade Simulator

An educational trading platform designed for students and learners to practice trading with virtual capital in a risk-free environment.

## Project Overview

EducateTrade Simulator is a web-based trading simulation platform that enables users to:
- Register and authenticate securely
- Practice trading with virtual capital (£100,000 starting balance)
- Access real-time market data from LSE (London Stock Exchange)
- Manage portfolios and track performance
- Access educational content and tutorials
- Participate in social competitions and leaderboards

## Technology Stack

### Frontend
- **React.js** - User interface and components
- **Tailwind CSS** - Styling and responsive design
- **React Router** - Navigation and routing
- **Chart.js** - Performance charts and analytics
- **React Hook Form** - Form handling and validation

### Backend
- **Django** - Web framework
- **Django REST Framework** - API development
- **PostgreSQL** - Primary database
- **Redis** - Caching and session management
- **Celery** - Background task processing
- **JWT** - Authentication and authorization

### Infrastructure
- **Docker** - Containerization
- **AWS** - Cloud deployment (EC2, RDS, S3)
- **Kubernetes** - Orchestration (future enhancement)

## Project Structure

```
educatetrade-simulator/
├── frontend/                 # React.js frontend application
│   ├── public/
│   │   └── README.md
│   ├── src/
│   │   ├── components/       # Reusable UI components
│   │   ├── pages/           # Page components
│   │   ├── services/        # API services
│   │   ├── hooks/           # Custom React hooks
│   │   ├── utils/           # Utility functions
│   │   └── styles/          # CSS and styling
│   ├── package.json
│   └── README.md
├── backend/                  # Django backend application
│   ├── educatetrade/        # Main Django project
│   ├── apps/                # Django applications
│   │   ├── authentication/  # User auth and registration
│   │   ├── trading/         # Trading engine and orders
│   │   ├── portfolio/       # Portfolio management
│   │   ├── market_data/     # Market data integration
│   │   └── analytics/       # Performance analytics
│   ├── requirements.txt
│   └── README.md
├── docker-compose.yml       # Development environment
├── docker-compose.prod.yml  # Production environment
└── README.md
```

## Development Stages

### ✅ Stage 1: Foundation & Core Infrastructure (COMPLETED)
**Date**: Current
**Status**: ✅ COMPLETED

**What was accomplished:**
- ✅ Complete project structure setup with Django backend and React frontend
- ✅ User authentication system with email verification
- ✅ Basic portfolio management functionality
- ✅ Market data integration with London Stock Exchange
- ✅ Trading simulation engine
- ✅ Analytics and performance tracking
- ✅ Docker containerization setup
- ✅ Database schema and migrations
- ✅ Frontend routing and component structure
- ✅ API services and communication layer
- ✅ Basic UI components and styling with Tailwind CSS

**Current State:**
- Backend: Django with 5 core apps (authentication, portfolio, trading, market_data, analytics)
- Frontend: React with 6 main pages (Dashboard, Portfolio, Research, Trading, Analytics, Profile)
- Database: SQLite for development, PostgreSQL ready for production
- Authentication: JWT-based with email verification
- Market Data: LSE integration with CSV data import functionality

### ✅ Stage 2: Complete Trading System Implementation (COMPLETED)
**Date**: Current
**Status**: ✅ COMPLETED

**What was accomplished:**
- ✅ **Enhanced Database Models**: Added Account, Transaction, and improved Portfolio/Holding models
- ✅ **Mathematical Calculations**: Implemented complete P&L calculations (realized/unrealized)
- ✅ **Account Value Tracking**: Real-time account value, today's change, total P&L calculations
- ✅ **Buy/Sell Transactions**: Full transaction execution with proper cash balance management
- ✅ **Portfolio Management**: Average cost basis calculation, holding updates
- ✅ **Transaction History**: Complete audit trail of all buy/sell operations
- ✅ **Real-time Updates**: Frontend automatically updates after transactions
- ✅ **Success Messages**: "Stock bought successfully" / "Stock sold successfully" notifications
- ✅ **Sample Data**: 12 UK stocks populated with realistic pricing data
- ✅ **API Endpoints**: Complete REST API for trading operations
- ✅ **Frontend Integration**: Full React trading interface with real-time updates

**Mathematical Implementation:**
- **Account Value** = Portfolio Value + Cash Balance
- **Today's Change** = Σ(current_price - previous_close) × quantity for each holding
- **Unrealized P&L** = Σ(current_value - cost_basis) for each holding
- **Realized P&L** = Σ(realized_gain) from all sell transactions
- **Total P&L** = Unrealized P&L + Realized P&L
- **Average Cost Basis** = (old_quantity × old_avg_price + new_quantity × new_price) / total_quantity

**Database Tables:**
- **Account**: Cash balance, account summary (value, P&L, changes)
- **Portfolio**: User portfolio with cash balance
- **Holding**: Stock positions with quantity, average price, current values
- **Transaction**: Complete buy/sell history with realized gains
- **Stock**: Market data with current/previous prices

**Trading Features:**
- ✅ Buy stocks with cash balance validation
- ✅ Sell stocks with quantity validation
- ✅ Real-time portfolio updates
- ✅ Transaction history tracking
- ✅ Success/error message display
- ✅ Account summary updates
- ✅ UK stock market integration (LSE)

**Next Stage**: Ready for Stage 3 - Advanced Features & Real Market Integration

## Features

### Core Functionality
- **User Authentication**: Secure registration with email OTP verification
- **Virtual Trading**: Buy/sell stocks with virtual capital
- **Portfolio Management**: Track holdings, performance, and transactions
- **Real-time Market Data**: Live stock prices and market information
- **Educational Content**: Tutorials, guides, and learning resources
- **Performance Analytics**: Charts, reports, and performance tracking
- **Social Features**: Leaderboards, competitions, and community features

### Security Features
- JWT-based authentication
- HTTPS encryption
- Rate limiting and API protection
- Input validation and sanitization
- Secure password hashing

## Quick Start

### Prerequisites
- Node.js 14.x or higher
- Python 3.8 or higher
- PostgreSQL 12 or higher
- Redis (optional for caching)

### Development Setup

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd educatetrade-simulator
   ```

2. **Backend Setup**
   ```bash
   cd backend
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   pip install -r requirements.txt
   python manage.py migrate
   python manage.py runserver
   ```

3. **Frontend Setup**
   ```bash
   cd frontend
   npm install
   npm start
   ```

4. **Database Setup**
   ```bash
   # Create PostgreSQL database
   createdb educatrade_db
   
   # Run migrations
   python manage.py migrate
   
   # Create superuser
   python manage.py createsuperuser
   ```

### Docker Setup

1. **Build and run with Docker Compose**
   ```bash
   docker-compose up --build
   ```

2. **Access the application**
   - Frontend: http://localhost:3000
   - Backend API: http://localhost:8000
   - Admin Panel: http://localhost:8000/admin

## API Documentation

The backend provides RESTful APIs for:
- User authentication and registration
- Portfolio management
- Trading operations
- Market data retrieval
- Performance analytics

API documentation is available at `/api/docs/` when running the development server.

## Configuration

### Environment Variables

Create `.env` files in both frontend and backend directories:

**Backend (.env)**
```
DEBUG=True
SECRET_KEY=your-secret-key
DATABASE_URL=postgresql://user:password@localhost:5432/educatrade_db
REDIS_URL=redis://localhost:6379
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_HOST_USER=your-email@gmail.com
EMAIL_HOST_PASSWORD=your-app-password
```

**Frontend (.env)**
```
REACT_APP_API_URL=http://localhost:8000/api
REACT_APP_WS_URL=ws://localhost:8000/ws
```

## Testing

### Backend Tests
```bash
cd backend
python manage.py test
```

### Frontend Tests
```bash
cd frontend
npm test
```

## Deployment

### Production Deployment
1. Set up production environment variables
2. Build frontend for production
3. Configure production database
4. Set up reverse proxy (nginx)
5. Deploy using Docker or cloud platform

### AWS Deployment
- Use AWS EC2 for application servers
- RDS for PostgreSQL database
- S3 for static file storage
- CloudFront for CDN
- Route 53 for domain management

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests for new functionality
5. Submit a pull request

## License

This project is proprietary software developed by Crestaerospace Technologies.

## Support

For technical support or questions, please contact the development team.

---

**Note**: This is an educational simulation platform. No real money is involved in trading activities. 