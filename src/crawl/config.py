"""
Configuration settings cho stock crawler
"""

# VietStock API settings
VIETSTOCK_BASE_URL = "https://finance.vietstock.vn"
VIETSTOCK_API_TIMEOUT = 10  # seconds

# CafeF fallback settings  
CAFEF_BASE_URL = "https://s.cafef.vn"
CAFEF_TIMEOUT = 10

# Popular Vietnamese stocks by market cap
TOP_VIETNAM_STOCKS = [
    # Banking sector
    'VCB',  # Vietcombank
    'BID',  # BIDV  
    'CTG',  # VietinBank
    'TCB',  # Techcombank
    'ACB',  # ACB
    'HDB',  # HDBank
    'TPB',  # TPBank
    'STB',  # Sacombank
    
    # Real Estate
    'VIC',  # Vingroup
    'VHM',  # Vinhomes
    'VRE',  # Vincom Retail
    'KDH',  # Khang Dien House
    'VPI',  # Vapico
    
    # Consumer goods
    'VNM',  # Vinamilk
    'SAB',  # Sabeco
    'MSN',  # Masan Group
    'MWG',  # Mobile World
    
    # Industrial  
    'HPG',  # Hoa Phat Group
    'GAS',  # PetroVietnam Gas
    'PLX',  # Petrolimex
    'POW',  # PetroVietnam Power
    
    # Technology & Services
    'FPT',  # FPT Corporation  
    'VJC',  # VietJet Air
    'SSI',  # SSI Securities
]

# Crawling settings
DEFAULT_CRAWL_DAYS = 30
MAX_CRAWL_DAYS = 365
REQUEST_DELAY = 1.0  # seconds between requests
MAX_RETRIES = 3

# Database settings
RAW_DATA_TABLE = "stock_raw"
CLEAN_DATA_TABLE = "stock_clean" 
PREDICTIONS_TABLE = "stock_predictions"