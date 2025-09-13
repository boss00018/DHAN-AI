watchlist_db = []

def add_to_watchlist(data):
    watchlist_db.append(data)
    return {"status": "Added to watchlist", "stock": data}

def get_watchlist():
    return {"watchlist": watchlist_db}

def monitor_watchlist():
    # Placeholder for monitoring logic
    return {"alerts": ["Tata Steel up 5%", "Reliance down 3%"]}
