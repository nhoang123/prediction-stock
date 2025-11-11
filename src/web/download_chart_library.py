"""Download TradingView Lightweight Charts library to local"""
import requests
import os

# Create static/js directory if not exists
os.makedirs('static/js', exist_ok=True)

# Download TradingView library
url = 'https://unpkg.com/lightweight-charts/dist/lightweight-charts.standalone.production.js'
print(f'Downloading from: {url}')

response = requests.get(url)
if response.status_code == 200:
    with open('static/js/lightweight-charts.js', 'w', encoding='utf-8') as f:
        f.write(response.text)
    print('✓ Downloaded successfully!')
    print(f'File size: {len(response.text)} bytes')
else:
    print(f'✗ Download failed: {response.status_code}')
