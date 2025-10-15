# Script để khôi phục stock_crawler.py

with open('src/crawl/stock_crawler.py.backup', 'r', encoding='utf-8', errors='ignore') as f:
    lines = f.readlines()

# Tìm và sửa dòng có lỗi
fixed_lines = []
skip_next = False

for i, line in enumerate(lines):
    # Skip các dòng bị hỏng ở đầu file
    if i < 15 and ('Vi    def get' in line or ']l dữ liệu' in line):
        continue
    
    # Sửa danh sách popular_stocks
    if "'VCB', ''" in line:
        line = line.replace("'VCB', ''", "'VCB', 'VIC'")
    if "            '', 'VHM'" in line:
        line = line.replace("            '', 'VHM'", "            'VHM'")
    
    fixed_lines.append(line)

# Thêm header đúng nếu bị mất
if not fixed_lines[0].startswith('"""'):
    header = '''"""
Stock Data Crawler cho thị trường chứng khoán Việt Nam
Crawl dữ liệu từ các nguồn và lưu vào SQLite database
"""

'''
    fixed_lines = [header] + fixed_lines[15:]  # Skip 15 dòng đầu bị hỏng

with open('src/crawl/stock_crawler.py', 'w', encoding='utf-8') as f:
    f.writelines(fixed_lines)

print("✅ File restored!")
