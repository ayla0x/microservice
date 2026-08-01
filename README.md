A complete e-commerce platform built with microservices architecture using FastAPI, PostgreSQL, RabbitMQ, and Stripe payment integration.

## 📋 Table of Contents

- [Overview](#overview)
- [Architecture](#architecture)
- [Features](#features)
- [Tech Stack](#tech-stack)
- [Services](#services)
- [Getting Started](#getting-started)
- [API Documentation](#api-documentation)
- [Database Schema](#database-schema)
- [Configuration](#configuration)
- [Payment Integration](#payment-integration)
- [Security](#security)
- [Testing](#testing)
- [License](#license)

## 🎯 Overview

This project is a production-ready e-commerce platform built using microservices architecture. It demonstrates best practices in:
- Service isolation and independence
- Inter-service communication (REST + Message Queue)
- Authentication and authorization with JWT
- Payment processing with Stripe
- Inventory reservation system
- Event-driven notifications
- Database per service pattern

## 🏗️ Architecture

### Microservices Diagram

![Microservice Architecture](docs/Microservice_Diagram.jpg)

The platform consists of 5 independent services:
- **User Service**: Authentication, authorization, and user management
- **Product Service**: Product catalog and inventory management with reservation system
- **Order Service**: Order processing and orchestration
- **Payment Service**: Payment processing with Stripe integration
- **Notification Service**: Email notifications via RabbitMQ events

### Database Schema

![Database ERD](docs/Microservice_ERD.jpg)

Each service has its own PostgreSQL database:
- **User DB**: Users table with authentication and profile data
- **Product DB**: Products and reservations tables
- **Order DB**: Orders and order_items tables
- **Payment DB**: Payment transactions table

## ✨ Features

### User Management
- ✅ User registration with email validation
- ✅ JWT-based authentication (30-minute access tokens)
- ✅ Profile management (name, phone, address, postal code)
- ✅ Password change functionality
- ✅ Admin role support
- ✅ Account deletion

### Product Management
- ✅ Product CRUD operations (admin only)
- ✅ Public product listing and search
- ✅ Inventory management with stock tracking
- ✅ Advanced reservation system with TTL
- ✅ Automatic cleanup of expired reservations

### Order Management
- ✅ Multi-item order creation
- ✅ Shopping cart functionality (add/update/remove items)
- ✅ Real-time price synchronization
- ✅ Order checkout with inventory reservation
- ✅ Order status tracking (pending → pending_payment → confirmed → processing)
- ✅ Admin order management

### Payment Processing
- ✅ Stripe Checkout Session integration
- ✅ Payment verification
- ✅ Webhook support for real-time updates
- ✅ Payment transaction logging
- ✅ Automatic inventory commitment on success

### Notifications
- ✅ Email notifications for order confirmation
- ✅ Payment failure notifications
- ✅ Event-driven architecture with RabbitMQ
- ✅ HTML email templates

## 🛠️ Tech Stack

### Backend
- **FastAPI**: Modern, fast web framework for building APIs
- **Python 3.10**: Programming language
- **SQLAlchemy**: ORM for database operations
- **PostgreSQL 16**: Relational database
- **Pydantic**: Data validation

### Authentication & Security
- **python-jose**: JWT token generation and validation
- **passlib + bcrypt**: Password hashing
- **HTTPBearer**: Authorization scheme

### Payment
- **Stripe API**: Payment processing
- **Stripe Webhooks**: Real-time payment events

### Messaging
- **RabbitMQ**: Message broker for event-driven communication
- **Pika**: Python RabbitMQ client

### Email
- **SMTP (Mailtrap)**: Email delivery for testing
- **MIMEText**: HTML email formatting

### DevOps
- **Docker & Docker Compose**: Containerization
- **pgAdmin**: Database management UI

### Inter-Service Communication
- **httpx**: Async HTTP client for service-to-service calls
- **Internal API Keys**: Service authentication

## 📦 Services

### 1. User Service (Port 8000)

Handles all user-related operations.

**Endpoints:**
```
POST   /api/v1/register          - Register new user
POST   /api/v1/login             - Login and get JWT token
GET    /api/v1/users/me          - Get current user profile
PUT    /api/v1/users/me          - Update profile
PUT    /api/v1/users/me/password - Change password
DELETE /api/v1/users/me          - Delete account

# Admin endpoints
GET    /api/v1/admin/users       - List all users
DELETE /api/v1/admin/users/{id}  - Delete user by ID
```

**Database**: `user_db`
**Models**: User (id, email, password, full_name, phone_number, address, postal_code, is_admin)

### 2. Product Service (Port 8001)

Manages product catalog and inventory with advanced reservation system.

**Public Endpoints:**
```
GET /api/v1/products              - List all products
GET /api/v1/products/{id}         - Get product by ID
GET /api/v1/products/by-name/{name} - Get product by name
```

**Admin Endpoints:**
```
POST   /api/v1/products           - Create product
PUT    /api/v1/products/{id}      - Update product
DELETE /api/v1/products/{id}      - Delete product
```

**Internal Endpoints** (require `X-Internal-Token`):
```
GET  /api/v1/internal/products/{id}     - Get product info with available stock
POST /api/v1/internal/inventory/reserve - Reserve inventory for order
POST /api/v1/internal/inventory/commit  - Commit reservation (reduce stock)
POST /api/v1/internal/inventory/release - Release reservation
```

**Database**: `product_db`
**Models**: 
- Product (id, name, price, stock, category)
- Reservation (id, order_id, product_id, quantity, status, expires_at)

**Reservation System:**
- TTL: 1 minute (configurable)
- Background task cleans expired reservations every 10 seconds
- Notifies Order Service when reservations expire
- Available stock = stock - active_reservations

### 3. Order Service (Port 8002)

Orchestrates the order lifecycle and coordinates with other services.

**User Endpoints:**
```
POST   /api/v1/orders                    - Create order with initial item
GET    /api/v1/orders                    - List my orders
GET    /api/v1/orders/{id}               - Get order details
POST   /api/v1/orders/{id}/items         - Add item to order
PUT    /api/v1/orders/{id}/items/{pid}   - Update item quantity
DELETE /api/v1/orders/{id}/items/{pid}   - Remove item from order
DELETE /api/v1/orders/{id}               - Delete order
POST   /api/v1/orders/{id}/checkout      - Checkout (reserve inventory)
```

**Admin Endpoints:**
```
GET /api/v1/admin/orders              - List all orders
GET /api/v1/admin/orders/{id}         - Get order by ID
GET /api/v1/admin/users/{uid}/orders  - Get user's orders
GET /api/v1/admin/orders/{id}/payment-status - Check payment status
```

**Internal Endpoints:**
```
GET  /api/v1/internal/orders/{id}                    - Get order info
POST /api/v1/internal/orders/{id}/payment-succeeded  - Mark payment success
POST /api/v1/internal/orders/{id}/payment-failed     - Mark payment failed
POST /api/v1/internal/orders/{id}/reservation-expired - Revert to pending
```

**Database**: `order_db`
**Models**: 
- Order (id, user_id, full_name, phone_number, address, postal_code, payment_status, order_status, total_price)
- OrderItem (id, order_id, product_id, product_name, product_category, unit_price, quantity)

**Order States:**
- `pending`: Initial state, items can be modified
- `pending_payment`: After checkout, inventory reserved
- `confirmed`: Payment successful, inventory committed
- `processing`: Final state, notification sent
- `failed`: Payment failed or error occurred

### 4. Payment Service (Port 8003)

Handles payment processing with Stripe.

**Endpoints:**
```
POST /api/v1/payments/create-checkout  - Create Stripe Checkout Session
POST /api/v1/payments/verify           - Verify payment status
POST /api/v1/payments/webhook          - Stripe webhook handler

# Admin
GET  /api/v1/payments/admin/all        - List all payments
```

**Database**: `payment_db`
**Models**: Payment (id, order_id, total_price, transaction_time, is_successful, tracking_code, stripe_session_id)

**Stripe Integration:**
- Checkout Session for secure payments
- Webhook for real-time payment events
- Session verification for payment confirmation

### 5. Notification Service

Consumes events from RabbitMQ and sends emails.

**Events Consumed:**
- `order.processing`: Sends order confirmation email
- `payment.failed`: Sends payment failure email

**Email Provider**: Mailtrap (testing) / SMTP

## 🚀 Getting Started

### Prerequisites

- Docker & Docker Compose
- Stripe account (for payment processing)
- Mailtrap account (for email testing)

### Installation

1. **Clone the repository**
```bash
git clone https://github.com/MohammadMahdiZandesh/microservice.git
cd microservice
```

2. **Configure environment variables**

Create a `services/.env` file:
```env
# Stripe Configuration
STRIPE_SECRET_KEY=sk_test_xxxxx
STRIPE_PUBLISHABLE_KEY=pk_test_xxxxx
STRIPE_WEBHOOK_SECRET=whsec_xxxxx

# Mailtrap Configuration
MAILTRAP_USER=your_mailtrap_user
MAILTRAP_PASSWORD=your_mailtrap_password
```

3. **Start the services**
```bash
docker-compose up -d
```

4. **Verify services are running**
```bash
docker-compose ps
```

## 📖 Usage Example

### 1. Register a User
```bash
curl -X POST http://localhost:8000/api/v1/register \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "email=user@example.com&password=password123"
```

### 2. Login
```bash
curl -X POST http://localhost:8000/api/v1/login \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "email=user@example.com&password=password123"
```

Response:
```json
{
  "access_token": "eyJ0eXAiOiJKV1QiLCJhbGc...",
  "token_type": "bearer",
  "expires_in": 1800,
  "is_admin": false
}
```

### 3. Complete Profile
```bash
curl -X PUT http://localhost:8000/api/v1/users/me \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "full_name=John Doe&phone_number=1234567890&address=123 Main St&postal_code=12345"
```

### 4. Create Product (Admin)
```bash
# First, login as admin and get token
curl -X POST http://localhost:8001/api/v1/products \
  -H "Authorization: Bearer ADMIN_TOKEN" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "name=Laptop&price=999.99&stock=10&category=Electronics"
```

### 5. List Products (Public)
```bash
curl http://localhost:8001/api/v1/products
```

### 6. Create Order
```bash
curl -X POST http://localhost:8002/api/v1/orders \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "product_id=1&quantity=2"
```

### 7. Checkout Order
```bash
curl -X POST http://localhost:8002/api/v1/orders/1/checkout \
  -H "Authorization: Bearer YOUR_TOKEN"
```

### 8. Create Payment
```bash
curl -X POST http://localhost:8003/api/v1/payments/create-checkout \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"order_id": 1}'
```

Response:
```json
{
  "session_id": "cs_test_xxxxx",
  "url": "https://checkout.stripe.com/xxxxx"
}
```

### 9. Verify Payment
```bash
curl -X POST http://localhost:8003/api/v1/payments/verify \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"session_id": "cs_test_xxxxx"}'
```

## 🔐 Security

### Authentication
- JWT tokens with 30-minute expiration
- Secure password hashing with bcrypt
- Token validation on every protected endpoint

### Authorization
- User-level access control
- Admin-only endpoints for sensitive operations
- Service-to-service authentication with internal API keys

### API Security
- Internal API endpoints protected with `X-Internal-Token` header
- User can only access their own orders
- Admin access verified via JWT claims

## 🔄 Workflows

### Complete Order Flow

1. **User Registration & Login**
   - User registers → receives JWT token
   - User completes profile (required for checkout)

2. **Product Selection**
   - User browses products
   - Views available stock (real-time calculation)

3. **Order Creation**
   - User creates order with initial product
   - Order status: `pending`
   - User can add/remove items, update quantities

4. **Checkout**
   - User initiates checkout
   - System refreshes product prices
   - Inventory is reserved (1-minute TTL)
   - Order status: `pending_payment`

5. **Payment**
   - User creates Stripe Checkout Session
   - Completes payment in Stripe
   - Payment Service receives webhook
   - Payment Service notifies Order Service

6. **Order Confirmation**
   - Order Service commits inventory
   - Inventory is reduced permanently
   - Order status: `confirmed` → `processing`
   - RabbitMQ event published

7. **Notification**
   - Notification Service receives event
   - Sends confirmation email to user

### Reservation Expiry Flow

1. Background task runs every 10 seconds
2. Finds reservations older than TTL
3. Marks them as expired
4. Notifies Order Service
5. Order reverts to `pending` status
6. User can modify and checkout again

## 🙏 Acknowledgments

- FastAPI for the excellent framework
- Stripe for payment processing
- PostgreSQL for reliable data storage
- RabbitMQ for message queuing
- Docker for containerization
