# 🛍️ ShopSphere – Online Shopping Platform

ShopSphere is a full-stack e-commerce web application designed to provide customers with a smooth online shopping experience and sellers with an easy-to-use product management dashboard.

## 🌐 Live Demo

**Live Application:** https://shopsphere-8y73.onrender.com

## 📌 Project Overview

ShopSphere is an online shopping platform where customers can browse products, explore offers, add items to their cart, and manage their orders. Sellers can manage products and monitor their store through a dedicated Seller Portal.

## ✨ Features

### 👤 Customer Features
- User registration and login
- Browse and explore products
- Search and product categories
- Attractive offers and deals
- Shopping cart management
- Wishlist management
- Order placement and order history
- Order tracking
- User profile management

### 🏪 Seller Portal
- Dedicated seller dashboard
- Add new products
- Update product details
- Delete products
- Manage product inventory
- View and manage orders
- Seller account management

### 🔐 Authentication
- User authentication
- Role-based access for customers, sellers, and administrators
- Sign-in and sign-out functionality
- Protected dashboard access

## 🛠️ Technologies Used

### Frontend
- HTML5
- CSS3
- JavaScript
- Bootstrap

### Backend
- Python
- FastAPI
- REST API

### Tools
- Visual Studio Code
- Git
- GitHub
- Render

## 📂 Project Structure

```text
ShopSphere/
│
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── routes/
│   │   ├── models/
│   │   └── ...
│   └── requirements.txt
│
├── frontend/
│   ├── index.html
│   ├── login.html
│   ├── js/
│   ├── css/
│   └── seller/
│       └── index.html
│
├── README.md
└── ...
```

*Note: Adjust the folder structure above to match your actual repository.*

## 🚀 Run Locally

### 1. Clone the Repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
```

### 2. Navigate to the Project

```bash
cd ShopSphere
```

### 3. Create a Virtual Environment

```bash
python -m venv venv
```

### 4. Activate the Virtual Environment

**Windows:**

```bash
venv\Scripts\activate
```

### 5. Install Dependencies

```bash
pip install -r requirements.txt
```

### 6. Start the FastAPI Server

```bash
uvicorn app.main:app --reload
```

### 7. Open the Application

Visit:

```text
http://127.0.0.1:8000
```

## ☁️ Deployment

ShopSphere is deployed using **Render**.

🔗 **Live Website:** https://shopsphere-8y73.onrender.com

## 🎯 Project Objective

The main objective of ShopSphere is to develop a practical full-stack e-commerce application that demonstrates frontend development, backend API development, authentication, database integration, and deployment.

## 👨‍💻 Developer

Developed as a full-stack Python project using FastAPI, HTML, CSS, and JavaScript.

---

⭐ If you like this project, consider giving the repository a star!
