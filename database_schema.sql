-- EducateTrade Database Schema
-- Complete SQL schema for UK stock market trading simulator

-- Drop existing tables if they exist
DROP TABLE IF EXISTS portfolio_holdings CASCADE;
DROP TABLE IF EXISTS trades CASCADE;
DROP TABLE IF EXISTS portfolios CASCADE;
DROP TABLE IF EXISTS stocks CASCADE;
DROP TABLE IF EXISTS user_profiles CASCADE;
DROP TABLE IF EXISTS login_attempts CASCADE;
DROP TABLE IF EXISTS password_reset_tokens CASCADE;
DROP TABLE IF EXISTS users CASCADE;

-- Create users table
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    username VARCHAR(150) UNIQUE NOT NULL,
    email VARCHAR(254) UNIQUE NOT NULL,
    password VARCHAR(128) NOT NULL,
    first_name VARCHAR(150) NOT NULL,
    last_name VARCHAR(150) NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    is_staff BOOLEAN DEFAULT FALSE,
    is_superuser BOOLEAN DEFAULT FALSE,
    is_email_verified BOOLEAN DEFAULT FALSE,
    email_verification_token VARCHAR(255),
    email_verification_expires TIMESTAMP,
    status VARCHAR(20) DEFAULT 'pending',
    date_joined TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_login TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create user_profiles table
CREATE TABLE user_profiles (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    phone_number VARCHAR(20),
    date_of_birth DATE,
    address TEXT,
    city VARCHAR(100),
    country VARCHAR(100) DEFAULT 'United Kingdom',
    postal_code VARCHAR(20),
    risk_tolerance VARCHAR(20) DEFAULT 'moderate',
    investment_goals TEXT,
    experience_level VARCHAR(20) DEFAULT 'beginner',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create login_attempts table for security
CREATE TABLE login_attempts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    ip_address INET,
    user_agent TEXT,
    success BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create password_reset_tokens table
CREATE TABLE password_reset_tokens (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    token VARCHAR(255) UNIQUE NOT NULL,
    expires_at TIMESTAMP NOT NULL,
    used BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create stocks table (UK stocks from LSE)
CREATE TABLE stocks (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    symbol VARCHAR(10) UNIQUE NOT NULL,
    company_name VARCHAR(255) NOT NULL,
    sector VARCHAR(100),
    industry VARCHAR(100),
    market_cap DECIMAL(20,2),
    current_price DECIMAL(10,2) NOT NULL,
    previous_close DECIMAL(10,2),
    change_amount DECIMAL(10,2),
    change_percentage DECIMAL(5,2),
    volume BIGINT,
    avg_volume BIGINT,
    day_high DECIMAL(10,2),
    day_low DECIMAL(10,2),
    year_high DECIMAL(10,2),
    year_low DECIMAL(10,2),
    pe_ratio DECIMAL(10,2),
    dividend_yield DECIMAL(5,2),
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create portfolios table
CREATE TABLE portfolios (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    name VARCHAR(100) NOT NULL,
    description TEXT,
    initial_balance DECIMAL(15,2) NOT NULL DEFAULT 10000.00,
    current_balance DECIMAL(15,2) NOT NULL DEFAULT 10000.00,
    used_capital DECIMAL(15,2) DEFAULT 0.00,
    total_value DECIMAL(15,2) DEFAULT 10000.00,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create trades table
CREATE TABLE trades (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    portfolio_id UUID REFERENCES portfolios(id) ON DELETE CASCADE,
    stock_id UUID REFERENCES stocks(id) ON DELETE CASCADE,
    trade_type VARCHAR(4) NOT NULL CHECK (trade_type IN ('BUY', 'SELL')),
    quantity INTEGER NOT NULL,
    price_per_share DECIMAL(10,2) NOT NULL,
    total_amount DECIMAL(15,2) NOT NULL,
    trade_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    status VARCHAR(20) DEFAULT 'completed',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create portfolio_holdings table
CREATE TABLE portfolio_holdings (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    portfolio_id UUID REFERENCES portfolios(id) ON DELETE CASCADE,
    stock_id UUID REFERENCES stocks(id) ON DELETE CASCADE,
    quantity INTEGER NOT NULL DEFAULT 0,
    average_price DECIMAL(10,2) NOT NULL DEFAULT 0.00,
    total_invested DECIMAL(15,2) NOT NULL DEFAULT 0.00,
    current_value DECIMAL(15,2) DEFAULT 0.00,
    unrealized_pnl DECIMAL(15,2) DEFAULT 0.00,
    unrealized_pnl_percentage DECIMAL(5,2) DEFAULT 0.00,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(portfolio_id, stock_id)
);

-- Create indexes for better performance
CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_users_username ON users(username);
CREATE INDEX idx_user_profiles_user_id ON user_profiles(user_id);
CREATE INDEX idx_portfolios_user_id ON portfolios(user_id);
CREATE INDEX idx_trades_portfolio_id ON trades(portfolio_id);
CREATE INDEX idx_trades_stock_id ON trades(stock_id);
CREATE INDEX idx_portfolio_holdings_portfolio_id ON portfolio_holdings(portfolio_id);
CREATE INDEX idx_portfolio_holdings_stock_id ON portfolio_holdings(stock_id);
CREATE INDEX idx_stocks_symbol ON stocks(symbol);
CREATE INDEX idx_stocks_active ON stocks(is_active);

-- Create function to update portfolio holdings when trades are placed
CREATE OR REPLACE FUNCTION update_portfolio_holdings()
RETURNS TRIGGER AS $$
DECLARE
    existing_holding RECORD;
    new_quantity INTEGER;
    new_total_invested DECIMAL(15,2);
    new_average_price DECIMAL(10,2);
    portfolio_record RECORD;
    stock_record RECORD;
BEGIN
    -- Get portfolio and stock information
    SELECT * INTO portfolio_record FROM portfolios WHERE id = NEW.portfolio_id;
    SELECT * INTO stock_record FROM stocks WHERE id = NEW.stock_id;
    
    -- Check if holding already exists
    SELECT * INTO existing_holding FROM portfolio_holdings 
    WHERE portfolio_id = NEW.portfolio_id AND stock_id = NEW.stock_id;
    
    IF NEW.trade_type = 'BUY' THEN
        -- Update portfolio balance
        UPDATE portfolios 
        SET current_balance = current_balance - NEW.total_amount,
            used_capital = used_capital + NEW.total_amount,
            updated_at = CURRENT_TIMESTAMP
        WHERE id = NEW.portfolio_id;
        
        -- Update or create holding
        IF existing_holding IS NOT NULL THEN
            -- Update existing holding
            new_quantity := existing_holding.quantity + NEW.quantity;
            new_total_invested := existing_holding.total_invested + NEW.total_amount;
            new_average_price := new_total_invested / new_quantity;
            
            UPDATE portfolio_holdings 
            SET quantity = new_quantity,
                average_price = new_average_price,
                total_invested = new_total_invested,
                current_value = new_quantity * stock_record.current_price,
                unrealized_pnl = (new_quantity * stock_record.current_price) - new_total_invested,
                unrealized_pnl_percentage = CASE 
                    WHEN new_total_invested > 0 THEN 
                        ((new_quantity * stock_record.current_price) - new_total_invested) / new_total_invested * 100
                    ELSE 0 
                END,
                updated_at = CURRENT_TIMESTAMP
            WHERE portfolio_id = NEW.portfolio_id AND stock_id = NEW.stock_id;
        ELSE
            -- Create new holding
            INSERT INTO portfolio_holdings (
                portfolio_id, stock_id, quantity, average_price, total_invested,
                current_value, unrealized_pnl, unrealized_pnl_percentage
            ) VALUES (
                NEW.portfolio_id, NEW.stock_id, NEW.quantity, NEW.price_per_share,
                NEW.total_amount, NEW.quantity * stock_record.current_price,
                (NEW.quantity * stock_record.current_price) - NEW.total_amount,
                CASE 
                    WHEN NEW.total_amount > 0 THEN 
                        ((NEW.quantity * stock_record.current_price) - NEW.total_amount) / NEW.total_amount * 100
                    ELSE 0 
                END
            );
        END IF;
        
    ELSIF NEW.trade_type = 'SELL' THEN
        -- Check if user has enough shares to sell
        IF existing_holding IS NULL OR existing_holding.quantity < NEW.quantity THEN
            RAISE EXCEPTION 'Insufficient shares to sell';
        END IF;
        
        -- Update portfolio balance
        UPDATE portfolios 
        SET current_balance = current_balance + NEW.total_amount,
            used_capital = used_capital - (existing_holding.average_price * NEW.quantity),
            updated_at = CURRENT_TIMESTAMP
        WHERE id = NEW.portfolio_id;
        
        -- Update holding
        new_quantity := existing_holding.quantity - NEW.quantity;
        
        IF new_quantity = 0 THEN
            -- Remove holding if quantity becomes 0
            DELETE FROM portfolio_holdings 
            WHERE portfolio_id = NEW.portfolio_id AND stock_id = NEW.stock_id;
        ELSE
            -- Update holding
            UPDATE portfolio_holdings 
            SET quantity = new_quantity,
                total_invested = existing_holding.average_price * new_quantity,
                current_value = new_quantity * stock_record.current_price,
                unrealized_pnl = (new_quantity * stock_record.current_price) - (existing_holding.average_price * new_quantity),
                unrealized_pnl_percentage = CASE 
                    WHEN (existing_holding.average_price * new_quantity) > 0 THEN 
                        ((new_quantity * stock_record.current_price) - (existing_holding.average_price * new_quantity)) / (existing_holding.average_price * new_quantity) * 100
                    ELSE 0 
                END,
                updated_at = CURRENT_TIMESTAMP
            WHERE portfolio_id = NEW.portfolio_id AND stock_id = NEW.stock_id;
        END IF;
    END IF;
    
    -- Update portfolio total value
    UPDATE portfolios 
    SET total_value = current_balance + used_capital,
        updated_at = CURRENT_TIMESTAMP
    WHERE id = NEW.portfolio_id;
    
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Create trigger to automatically update holdings when trades are placed
CREATE TRIGGER trade_trigger
    AFTER INSERT ON trades
    FOR EACH ROW
    EXECUTE FUNCTION update_portfolio_holdings();

-- Insert UK stocks from London Stock Exchange (LSE)
INSERT INTO stocks (symbol, company_name, sector, industry, current_price, previous_close, change_amount, change_percentage, volume, market_cap) VALUES
('HSBA', 'HSBC Holdings plc', 'Financial Services', 'Banks', 6.85, 6.80, 0.05, 0.74, 45000000, 130000000000),
('BP', 'BP plc', 'Energy', 'Oil & Gas', 4.95, 4.90, 0.05, 1.02, 35000000, 95000000000),
('GSK', 'GlaxoSmithKline plc', 'Healthcare', 'Pharmaceuticals', 14.20, 14.15, 0.05, 0.35, 25000000, 72000000000),
('ULVR', 'Unilever plc', 'Consumer Defensive', 'Household & Personal Products', 38.50, 38.30, 0.20, 0.52, 15000000, 98000000000),
('RIO', 'Rio Tinto Group', 'Basic Materials', 'Metals & Mining', 52.80, 52.50, 0.30, 0.57, 20000000, 85000000000),
('BARC', 'Barclays plc', 'Financial Services', 'Banks', 1.65, 1.62, 0.03, 1.85, 60000000, 28000000000),
('VOD', 'Vodafone Group plc', 'Communication Services', 'Telecom Services', 0.85, 0.84, 0.01, 1.19, 80000000, 23000000000),
('LLOY', 'Lloyds Banking Group plc', 'Financial Services', 'Banks', 0.45, 0.44, 0.01, 2.27, 120000000, 32000000000),
('PRU', 'Prudential plc', 'Financial Services', 'Insurance', 8.20, 8.15, 0.05, 0.61, 18000000, 22000000000),
('CRH', 'CRH plc', 'Basic Materials', 'Building Materials', 48.50, 48.20, 0.30, 0.62, 12000000, 34000000000),
('REL', 'RELX plc', 'Industrials', 'Business Services', 32.80, 32.60, 0.20, 0.61, 8000000, 62000000000),
('IMB', 'Imperial Brands plc', 'Consumer Defensive', 'Tobacco', 18.40, 18.30, 0.10, 0.55, 12000000, 17000000000),
('SHEL', 'Shell plc', 'Energy', 'Oil & Gas', 25.80, 25.60, 0.20, 0.78, 25000000, 165000000000),
('DGE', 'Diageo plc', 'Consumer Defensive', 'Beverages', 32.50, 32.30, 0.20, 0.62, 15000000, 75000000000),
('AAL', 'Anglo American plc', 'Basic Materials', 'Metals & Mining', 22.40, 22.20, 0.20, 0.90, 18000000, 30000000000),
('RKT', 'Reckitt Benckiser Group plc', 'Consumer Defensive', 'Household & Personal Products', 58.20, 58.00, 0.20, 0.34, 8000000, 42000000000),
('BHP', 'BHP Group plc', 'Basic Materials', 'Metals & Mining', 24.80, 24.60, 0.20, 0.81, 20000000, 125000000000),
('NXT', 'Next plc', 'Consumer Cyclical', 'Apparel Retail', 68.50, 68.20, 0.30, 0.44, 5000000, 8500000000),
('SBRY', 'J Sainsbury plc', 'Consumer Defensive', 'Grocery Stores', 2.85, 2.82, 0.03, 1.06, 25000000, 6500000000),
('TSCO', 'Tesco plc', 'Consumer Defensive', 'Grocery Stores', 2.95, 2.92, 0.03, 1.03, 30000000, 22000000000);

-- Grant permissions
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO educatetrade_user;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO educatetrade_user;
GRANT EXECUTE ON ALL FUNCTIONS IN SCHEMA public TO educatetrade_user; 