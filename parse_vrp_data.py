import glob

import os
import pandas as pd

def parse_vrp_file(filepath):
    """Parse VRP data file and extract vehicle info and customer data"""
    
    with open(filepath, 'r') as f:
        lines = f.readlines()
    
    # --- EXTRACT VEHICLE INFO ---
    vehicle_info = {}
    for i, line in enumerate(lines):
        if 'NUMBER' in line and 'CAPACITY' in line:
            if i + 1 < len(lines):
                next_line = lines[i + 1].split()
                vehicle_info['num_vehicles'] = int(next_line[0])
                vehicle_info['capacity'] = int(next_line[1])
            break
    
    # --- EXTRACT CUSTOMER DATA ---
    customers = []
    in_customer_section = False
    
    for line in lines:
        if 'CUST NO.' in line:
            in_customer_section = True
            continue
        
        if in_customer_section and line.strip() and not line.startswith('VEHICLE'):
            parts = line.split()
            
            # Filter out header lines and empty lines
            if len(parts) >= 7 and parts[0].isdigit():
                try:
                    customer = {
                        'ID': int(parts[0]),
                        'X': float(parts[1]),
                        'Y': float(parts[2]),
                        'Demand': int(parts[3]),
                        'Ready': int(parts[4]),
                        'Due': int(parts[5]),
                        'Service': int(parts[6])
                    }
                    customers.append(customer)
                except (ValueError, IndexError):
                    continue
    
    return vehicle_info, customers

def main():
    folder = 'homberger_200_customer_instances'
    
    if os.path.exists(folder):
        # Get all .TXT files
        files = sorted(glob.glob(os.path.join(folder, '*.TXT')))
        
        print(f"✓ Tìm thấy {len(files)} file(s) .txt\n")
        
        for filepath in files:
            filename = os.path.basename(filepath)
            print(f"{'='*60}")
            print(f"📄 File: {filename}")
            print(f"{'='*60}")
            
            vehicle_info, customers = parse_vrp_file(filepath)
            
            # Display vehicle info
            print(f"🚗 Thông tin xe:")
            print(f"   - Số lượng xe: {vehicle_info.get('num_vehicles', 'N/A')}")
            print(f"   - Tải trọng: {vehicle_info.get('capacity', 'N/A')}")
            
            # Display customer info
            print(f"\n📦 Thông tin khách hàng:")
            print(f"   - Tổng số khách hàng: {len(customers)}")
            
            # Create DataFrame for better visualization
            df = pd.DataFrame(customers)
            print(f"\n   Dữ liệu chi tiết (10 khách hàng đầu tiên):")
            print(df.head(10).to_string(index=False))
            
            # Summary statistics
            print(f"\n   📊 Thống kê:")
            print(f"   - Tổng nhu cầu: {df['Demand'].sum()}")
            print(f"   - Nhu cầu trung bình: {df['Demand'].mean():.2f}")
            print(f"   - Khoảng thời gian làm việc: {df['Ready'].min()}-{df['Due'].max()}")
            print()

if __name__ == '__main__':
    main()
