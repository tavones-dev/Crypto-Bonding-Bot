import requests
import time
import logging

# Set up logging for full debugging
logging.basicConfig(level=logging.DEBUG, format="%(asctime)s - %(levelname)s - %(message)s")

# Solana JSON RPC API URL to fetch transfer data
SOLANA_API = "https://api.mainnet-beta.solana.com"

# Add a User-Agent to mimic a real browser request
headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
    'Content-Type': 'application/json',
}

# Telegram Bot Config
TELEGRAM_BOT_TOKEN = 
TELEGRAM_CHAT_ID = 

# Define specific addresses for monitoring
PUMP_FUN_ADDRESS = "39azUYFWPz3VHgKCf3VChUwbpURdCHRxjWVowf5jUJjg"
RAYDIUM_AUTHORITY_ADDRESS = "5Q544fKrFoe6tsEbD7S8EmxGTJYAKtTVhAW5Q5pge4j1"

# Store seen transactions
seen_transactions = set()

def send_telegram_message(message):
    """Send a message to your Telegram bot with a clickable token address link."""
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    
    # Markdown formatted message with a clickable token address
    payload = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": message,
        "parse_mode": "Markdown"  # Enable Markdown parsing to format the link
    }
    
    try:
        response = requests.post(url, json=payload, timeout=10)
        response.raise_for_status()  # Raise error if request fails
        logging.info("📨 Message sent successfully.")
    except requests.exceptions.RequestException as e:
        logging.error(f"❌ Failed to send Telegram message: {e}")

def fetch_transaction_details(signature):
    """Fetch full transaction details to extract the token's mint address."""
    payload = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "getTransaction",
        "params": [signature, {"encoding": "json", "maxSupportedTransactionVersion": 0}]  # Adding maxSupportedTransactionVersion
    }
    
    try:
        logging.debug(f"Fetching details for transaction: {signature}")
        response = requests.post(SOLANA_API, json=payload, headers=headers, timeout=10)
        
        # If rate-limited (429), backoff and retry
        if response.status_code == 429:
            retry_after = int(response.headers.get('Retry-After', 5))  # default to 5 seconds if not specified
            logging.warning(f"Rate-limited. Retrying after {retry_after} seconds...")
            time.sleep(retry_after)
            return fetch_transaction_details(signature)  # Retry after backoff
        
        response.raise_for_status()  # Raise error if request fails

        # Log the full response for debugging purposes
        logging.debug(f"Transaction Details: {response.json()}")

        # Extract token contract address (mint address) from the transaction data
        transaction_data = response.json().get('result', None)
        
        # Ensure transaction_data is not None
        if transaction_data is None:
            logging.warning(f"Transaction details for {signature} are empty or unavailable.")
            return "Unknown Token Address"

        # Make sure we have transaction meta and postTokenBalances
        if 'meta' in transaction_data and 'postTokenBalances' in transaction_data['meta']:
            for token_balance in transaction_data['meta']['postTokenBalances']:
                # Extract the mint address (token contract address)
                mint_address = token_balance.get('mint', "Unknown Token Address")
                return mint_address
        return "Unknown Token Address"

    except requests.exceptions.RequestException as e:
        logging.error(f"❌ Error fetching transaction details: {e}")
        return "Unknown Token Address"

def fetch_transfers():
    """Fetch the latest transfers from the Solana API."""
    payload = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "getSignaturesForAddress",  # Correct method for signatures
        "params": [
            PUMP_FUN_ADDRESS,
            {"limit": 20}  # Increase the limit to fetch more transfers (20 latest transfers)
        ]
    }

    try:
        logging.debug("Sending request to Solana API...")
        response = requests.post(SOLANA_API, json=payload, headers=headers, timeout=10)
        
        # If rate-limited (429), backoff and retry
        if response.status_code == 429:
            retry_after = int(response.headers.get('Retry-After', 5))  # default to 5 seconds if not specified
            logging.warning(f"Rate-limited. Retrying after {retry_after} seconds...")
            time.sleep(retry_after)
            return fetch_transfers()  # Retry after backoff
        
        response.raise_for_status()  # Raise error if request fails

        # Log the full response for debugging purposes
        logging.debug(f"API Response: {response.json()}")

        data = response.json().get('result', [])
        logging.debug(f"Fetched {len(data)} transfers.")
        return data

    except requests.exceptions.RequestException as e:
        logging.error(f"❌ Error fetching transfers: {e}")
        return []

def monitor_transfers():
    """Monitor the address for new transfers to and from Pump.fun."""
    global seen_transactions

    logging.info("🔍 Monitoring started...")

    while True:
        transfers = fetch_transfers()
        if not transfers:
            logging.warning("⚠️ No transfers received, retrying...")
            time.sleep(30)  # Check every 30 seconds
            continue

        # Filter transfers that match the addresses of interest
        new_transfers = [
            t for t in transfers
            if t['signature'] not in seen_transactions
        ]

        logging.debug(f"Found {len(new_transfers)} new transfers.")

        for transfer in new_transfers:
            signature = transfer['signature']
            # Fetch the mint (token address) for this transaction
            mint_address = fetch_transaction_details(signature)

            # Log the transfer and mint address for debugging
            logging.debug(f"Transfer found: Signature: {signature}, Mint Address: {mint_address}")

            # Only process if it's a valid token address and matches the migration addresses
            if mint_address != "Unknown Token Address" and mint_address.endswith("pump"):
                logging.info(f"🚀 New Migration Transfer Detected: Signature: {signature}, Token Mint Address: {mint_address}")

                # Create a clickable link to the Solana explorer
                solana_link = f"[{mint_address}](https://solscan.io/token/{mint_address})"
                
                # Send Telegram alert with the clickable token address link
                send_telegram_message(f"🚀 New Migration Detected: Signature: {signature}, Token Mint Address: {solana_link}")
                
                # Add to seen transactions list to avoid re-alerting
                seen_transactions.add(signature)

        time.sleep(30)  # Check every 30 seconds for new transfers

if __name__ == "__main__":
    monitor_transfers()












