# RetailPulse - Retail Sales Performance Analytics System

A comprehensive retail management system with inventory tracking, billing, and weighted average cost calculation for accurate profit analysis.

![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)
![Flask](https://img.shields.io/badge/Flask-3.0-green.svg)
![MySQL](https://img.shields.io/badge/MySQL-8.0-orange.svg)

## 🚀 Features

### Inventory Management
- **Product Management** - Add, edit, and manage products with cost and selling prices
- **Real-time Stock Tracking** - Monitor inventory levels with low stock alerts
- **Weighted Average Cost (WAC)** - Automatic cost calculation when purchasing at different prices
- **Bulk Stock Entry** - Add multiple products at once with supplier information
- **Stock Adjustments** - Track additions, removals, and corrections

### Billing System
- **Quick Billing** - Fast checkout with product search and barcode scanning
- **Historical Price Locking** - Bills lock prices at sale time for accurate profit tracking
- **Bill History** - View and search past transactions
- **Profit Calculation** - Automatic profit calculation using historical costs

### Analytics & Reports
- **Sales Dashboard** - Real-time analytics with interactive charts
- **Profit Analysis** - Track profits by product, category, and time period
- **Inventory Insights** - Stock movement and turnover analysis
- **Low Stock Alerts** - Automatic notifications for reorder levels

### Access Control
- **Role-Based Access** - Owner and Employee roles with different permissions
- **Approval Workflow** - Employee stock adjustments require owner approval
- **Activity Logs** - Complete audit trail of all operations
- **User Management** - Add/remove employees with access control

### Additional Features
- **OCR Invoice Scanning** - Upload and extract data from invoice images
- **Price History** - Track all price changes with reasons and timestamps
- **Purchase Tracking** - Record supplier information and invoice numbers
- **Responsive Design** - Works on desktop, tablet, and mobile

## 🛠️ Tech Stack

**Backend:**
- Flask 3.0
- SQLAlchemy ORM
- Flask-Login (Authentication)
- Flask-Migrate (Database migrations)
- PyMySQL (MySQL connector)

**Database:**
- MySQL 8.0+

**Frontend:**
- Bootstrap 5
- JavaScript (Vanilla)
- Chart.js (Analytics)
- Font Awesome Icons

## 📋 Prerequisites

- Python 3.8 or higher
- MySQL 8.0 or higher
- pip (Python package manager)
- Git

## 🔧 Installation

### 1. Clone the Repository

```bash
git clone https://github.com/SujalThakkar/RetailPulse-Retail-Sales-Performance-Analytics-System.git
cd RetailPulse-Retail-Sales-Performance-Analytics-System
2. Create Virtual Environment
Windows:

bash
python -m venv venv
venv\Scripts\activate
Linux/Mac:

bash
python3 -m venv venv
source venv/bin/activate
3. Install Dependencies
bash
pip install -r requirements.txt
4. Configure Environment Variables
Copy the example environment file and update with your settings:

Windows:

bash
copy .env.example .env
Linux/Mac:

bash
cp .env.example .env
Edit .env file with your configuration:

text
# Flask Configuration
SECRET_KEY=your-super-secret-key-here-change-this

# Database Configuration
DB_HOST=localhost
DB_PORT=3306
DB_USER=root
DB_PASSWORD=your-mysql-password
DB_NAME=retail_analytics

# Application Settings
ITEMS_PER_PAGE=20
LOW_STOCK_THRESHOLD=10
Generate a secure SECRET_KEY:

bash
python -c "import secrets; print(secrets.token_hex(32))"
5. Create Database
Open MySQL and run:

sql
CREATE DATABASE retail_analytics CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
6. Initialize Database Tables
Option A: Using Flask Shell

bash
flask shell
Then in the shell:

python
from app.extensions import db
db.create_all()
exit()
Option B: Using Flask-Migrate (Recommended)

bash
flask db upgrade
7. Create Admin User
bash
flask shell
Then run:

python
from app.models.user import User
from app.extensions import db

# Create owner account
owner = User(username='admin', email='admin@example.com', role='owner')
owner.set_password('admin123')
db.session.add(owner)
db.session.commit()
print("Owner account created!")
exit()
8. Run the Application
bash
python run.py
Visit: http://localhost:5000

🔐 Default Login Credentials
Username: admin
Password: admin123

⚠️ Important: Change the password immediately after first login!

📁 Project Structure
text
RetailPulse/
├── app/
│   ├── __init__.py              # App factory
│   ├── extensions.py            # Flask extensions
│   ├── models/                  # Database models
│   │   ├── user.py
│   │   ├── product.py
│   │   ├── inventory.py
│   │   ├── bill.py
│   │   ├── bill_item.py
│   │   ├── purchase.py
│   │   ├── stock_adjustment.py
│   │   ├── stock_approval.py
│   │   ├── price_history.py
│   │   └── activity_log.py
│   ├── routes/                  # Route handlers
│   │   ├── auth.py
│   │   ├── products.py
│   │   ├── inventory.py
│   │   ├── billing.py
│   │   ├── analytics.py
│   │   └── ...
│   ├── templates/               # Jinja2 templates
│   ├── static/                  # CSS, JS, images
│   ├── services/                # Business logic
│   └── utils/                   # Helper functions
├── migrations/                  # Database migrations
├── .env                         # Environment variables (not in repo)
├── .env.example                 # Environment template
├── .gitignore
├── requirements.txt
├── run.py                       # Application entry point
└── README.md
💡 How It Works
Weighted Average Cost (WAC) Method
When you purchase stock at different prices, RetailPulse automatically calculates the weighted average cost:

Example:

text
Current Stock: 100 units @ ₹50 = ₹5,000
New Purchase:  50 units @ ₹60 = ₹3,000
───────────────────────────────────────
Total:         150 units = ₹8,000
Weighted Avg:  ₹8,000 ÷ 150 = ₹53.33 per unit
This ensures accurate profit calculation regardless of purchase price fluctuations.

Historical Price Locking
When you create a bill:

Cost price and selling price are locked at the time of sale

Future price changes don't affect past profits

Complete financial accuracy for accounting

Approval Workflow
Employee Actions:

✅ View products and inventory

✅ Create bills and sales

⚠️ Stock adjustments → Requires owner approval

⚠️ Bulk purchases → Requires owner approval

Owner Actions:

✅ Full access to all features

✅ Approve/reject employee requests

✅ View all activity logs

🎯 Usage
Adding Products
Go to Products → Add Product

Enter product details (name, category, cost, selling price)

Click Save

Recording Purchases
Go to Inventory → Bulk Add Stock

Select products and enter quantities

Enter purchase cost for each product

Add supplier info (optional)

Click Record Purchase

The system automatically:

Updates stock quantities

Calculates weighted average cost

Creates purchase records

Logs the activity

Creating Bills
Go to Billing → Create Bill

Search and add products

Enter quantities

System calculates total automatically

Click Complete Sale

Viewing Analytics
Go to Dashboard or Analytics

View charts for:

Daily/Weekly/Monthly sales

Profit trends

Top products

Stock levels

Low stock alerts

🔒 Security Features
Password hashing with Werkzeug

Session-based authentication

Role-based access control

SQL injection prevention (SQLAlchemy ORM)

CSRF protection

Environment variable configuration

Activity logging for audit trail

🤝 Contributing
Contributions are welcome! Please follow these steps:

Fork the repository

Create a feature branch (git checkout -b feature/AmazingFeature)

Commit your changes (git commit -m 'Add some AmazingFeature')

Push to the branch (git push origin feature/AmazingFeature)

Open a Pull Request

👤 Author
Sujal Thakkar

GitHub: @SujalThakkar

Project Link: RetailPulse

🙏 Acknowledgments
Flask Documentation

Bootstrap Team

Chart.js Contributors
