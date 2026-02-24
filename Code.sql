## Database Schema (SQL)

```sql
-- Users table (for both user and admin)
CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    email VARCHAR(255) UNIQUE NOT NULL,
    password VARCHAR(255) NOT NULL,
    name VARCHAR(255) NOT NULL,
    address TEXT,
    role VARCHAR(50) DEFAULT 'user' CHECK (role IN ('user', 'admin'))
);

-- Donors table
CREATE TABLE donors (
    id SERIAL PRIMARY KEY,
    full_name VARCHAR(255) NOT NULL,
    age INTEGER,
    blood_group VARCHAR(10) NOT NULL,
    address TEXT,
    contact_number VARCHAR(20),
    donation_date DATE,
    donation_time TIME,
    user_id INTEGER REFERENCES users(id),
    created_at TIMESTAMP DEFAULT NOW()
);

-- Blood requests table
CREATE TABLE blood_requests (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    age INTEGER,
    blood_group VARCHAR(10) NOT NULL,
    address TEXT,
    contact_number VARCHAR(20),
    priority VARCHAR(20) DEFAULT 'normal' CHECK (priority IN ('normal', 'emergency')),
    user_id INTEGER REFERENCES users(id),
    status VARCHAR(50) DEFAULT 'pending',
    created_at TIMESTAMP DEFAULT NOW()
);

-- Emergency table
CREATE TABLE emergency (
    id SERIAL PRIMARY KEY,
    blood_bank_name VARCHAR(255) NOT NULL,
    hospital_address TEXT NOT NULL,
    blood_group VARCHAR(10) NOT NULL,
    units_needed INTEGER,
    request_id INTEGER REFERENCES blood_requests(id),
    status VARCHAR(50) DEFAULT 'pending',
    created_at TIMESTAMP DEFAULT NOW()
);

-- Blood stock table
CREATE TABLE blood_stock (
    id SERIAL PRIMARY KEY,
    blood_group VARCHAR(10) NOT NULL,
    units_available INTEGER DEFAULT 0,
    expiry_date DATE,
    donation_date DATE,
    donor_id INTEGER REFERENCES donors(id),
    last_updated TIMESTAMP DEFAULT NOW()
);

-- Blood transactions table
CREATE TABLE blood_transactions (
    id SERIAL PRIMARY KEY,
    blood_group VARCHAR(10) NOT NULL,
    blood_units INTEGER,
    donor_request_id INTEGER,
    transaction_type VARCHAR(50) CHECK (transaction_type IN ('donation', 'request')),
    date_time TIMESTAMP DEFAULT NOW()
);

-- Insert default admin (CHANGE PASSWORD IMMEDIATELY IN PRODUCTION)
INSERT INTO users (email, password, name, address, role) 
VALUES ('admin@gmail.com', 'admin12345', 'Admin', 'Blood Bank Head Office', 'admin');
