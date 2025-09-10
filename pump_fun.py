import requests
import time

# Your Telegram Bot info
TELEGRAM_API_URL = f"https://api.telegram.org/bot8044241362:AAHmK3OXb4ZHue2_hAuD0G7wAQnbkQUpdDU/sendMessage"
CHAT_ID = "-1002491658941"

# API URL for fetching the latest tokens
url = 'https://frontend-api.pump.fun/coins/latest'

# Function to send message via Telegram bot
def send_telegram_message(message):
    payload = {'chat_id': CHAT_ID, 'text': message}
    response = requests.post(TELEGRAM_API_URL, data=payload)
    return response

# Function to format market cap into readable format
def format_market_cap(market_cap):
    if market_cap >= 1_000_000_000:
        return f"{market_cap / 1_000_000_000:.2f}B"
    elif market_cap >= 1_000_000:
        return f"{market_cap / 1_000_000:.2f}M"
    elif market_cap >= 1_000:
        return f"{market_cap / 1_000:.2f}k"
    return f"{market_cap:.2f}"

# Function to process the token data
def process_token_data(token_data):
    # Extract specific fields
    name = token_data.get('name', 'N/A')
    symbol = token_data.get('symbol', 'N/A')
    market_cap = token_data.get('market_cap', 'N/A')
    contract_address = token_data.get('mint', 'N/A')
    
    # Format market cap
    if market_cap != 'N/A':
        market_cap = format_market_cap(market_cap)
    
    # Check if contract address ends with 'pump' (always send an alert for these tokens)
    if contract_address.endswith('pump'):
        formatted_message = f"""
        Token Name: {name}
        Symbol: {symbol}
        Market Cap: {market_cap}
        Contract Address (CA): {contract_address}
        """
        return formatted_message
    else:
        return None  # If contract address does not end with 'pump', we don't send the message

# Function to get data from API
def fetch_token_data():
    try:
        response = requests.get(url)
        if response.status_code == 200:
            print("API is accessible!")
            data = response.json()  # This should be the JSON response
            if isinstance(data, list):
                # If the API returns a list of tokens
                for token in data:
                    formatted_message = process_token_data(token)
                    if formatted_message:  # Only send message if CA ends with 'pump'
                        print(formatted_message)  # Display the formatted data
                        send_telegram_message(formatted_message)  # Send via Telegram
            else:
                # If the API returns only a single token (based on your sample)
                formatted_message = process_token_data(data)
                if formatted_message:  # Only send message if CA ends with 'pump'
                    print(formatted_message)  # Display the formatted data
                    send_telegram_message(formatted_message)  # Send via Telegram
        else:
            print(f"Failed to connect. Status code: {response.status_code}")
    except Exception as e:
        print(f"An error occurred: {e}")

# Run the function every 10 seconds
while True:
    fetch_token_data()
    time.sleep(10)  # Wait for 10 seconds before running again






