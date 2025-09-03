# Import libraries
import MetaTrader5 as mt5
import numpy as np
import time
import requests
import json

# Initialize MetaTrader 5
if not mt5.initialize():
    print("Failed to initialize MetaTrader 5")
    quit()

# Constants
PAIR = "BTCUSDm"
LOT = 0.01
PROFIT_TARGET = 50000  # Profit target in rupiah
STOP_TRADING = 5000000  # Stop trading after reaching this profit
REFRESH_RATE = 0.5  # Refresh rate in seconds
MAX_ORDERS = 3
MODEL_API_URL = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent"
API_KEY = "AIzaSyD4lzwuWUbQN1NUC544wRamb6C7mMy8QnY"

# Global variables
current_profit = 0
orders = []

# Function to get trend using AI Gemini
def get_trend(data):
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {API_KEY}"
    }
    payload = {
        "prompt": f"Analyze the following market data and determine if the trend is upward or downward: {data}",
        "temperature": 0.7,
        "maxOutputTokens": 50
    }
    response = requests.post(MODEL_API_URL, headers=headers, data=json.dumps(payload))
    if response.status_code == 200:
        result = response.json()
        return result.get("candidates")[0].get("output")
    else:
        print("Failed to get trend from AI Gemini")
        return None

# Function to calculate trend based on probability and physics
def calculate_trend(prices):
    # Example of using velocity and acceleration (physics concepts)
    velocity = np.gradient(prices)
    acceleration = np.gradient(velocity)
    
    # Example of probability: Calculate the likelihood of an upward or downward trend
    upward_prob = np.mean(velocity > 0)
    downward_prob = np.mean(velocity < 0)

    if upward_prob > downward_prob:
        return "buy"
    else:
        return "sell"

# Function to place an order
def place_order(order_type):
    symbol_info = mt5.symbol_info(PAIR)
    if not symbol_info:
        print(f"Symbol {PAIR} not found")
        return False

    if order_type == "buy":
        order = mt5.order_send({
            "action": mt5.TRADE_ACTION_DEAL,
            "symbol": PAIR,
            "volume": LOT,
            "type": mt5.ORDER_TYPE_BUY,
            "price": mt5.symbol_info_tick(PAIR).ask,
            "deviation": 10,
            "magic": 234000,
            "comment": "Scalping bot buy",
            "type_time": mt5.ORDER_TIME_GTC,
            "type_filling": mt5.ORDER_FILLING_IOC,
        })
    else:
        order = mt5.order_send({
            "action": mt5.TRADE_ACTION_DEAL,
            "symbol": PAIR,
            "volume": LOT,
            "type": mt5.ORDER_TYPE_SELL,
            "price": mt5.symbol_info_tick(PAIR).bid,
            "deviation": 10,
            "magic": 234000,
            "comment": "Scalping bot sell",
            "type_time": mt5.ORDER_TIME_GTC,
            "type_filling": mt5.ORDER_FILLING_IOC,
        })

    if order.retcode != mt5.TRADE_RETCODE_DONE:
        print(f"Failed to send order: {order_type}")
        return False
    
    print(f"Order sent: {order_type}")
    orders.append(order)
    return True

# Function to check and close orders based on reversal signal
def check_and_close_orders():
    global orders
    for order in orders:
        # Check reversal signal (example with tight condition)
        prices = [tick.ask for tick in mt5.copy_ticks_from(PAIR, time.time() - 60, 60)]
        trend = calculate_trend(prices)
        if (order.type == mt5.ORDER_TYPE_BUY and trend == "sell") or \
           (order.type == mt5.ORDER_TYPE_SELL and trend == "buy"):
            mt5.order_close(order.ticket, order.volume, mt5.symbol_info_tick(PAIR).bid, 10)
            orders.remove(order)
            print("Order closed due to reversal signal")

# Main trading loop
def main():
    global current_profit

    while current_profit < STOP_TRADING:
        # Get market data
        ticks = mt5.copy_ticks_from(PAIR, time.time() - 86400, 1000)  # 1 day of data
        prices = [tick.ask for tick in ticks]
        
        # Analyze trend
        trend = calculate_trend(prices)
        ai_trend = get_trend(prices)

        # Confirm trend
        if trend == ai_trend:
            # Place orders if fewer than MAX_ORDERS
            if len(orders) < MAX_ORDERS:
                place_order(trend)

        # Monitor orders
        check_and_close_orders()

        # Calculate profit
        current_profit = sum([order.profit for order in orders])

        # Refresh monitoring
        print(f"Current profit: {current_profit}, Open orders: {len(orders)}")
        time.sleep(REFRESH_RATE)

    print("Trading stopped. Target profit reached.")

if __name__ == "__main__":
    main()

# Shutdown MetaTrader 5
mt5.shutdown()