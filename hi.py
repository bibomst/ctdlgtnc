import pandas as pd
import numpy as np
import os 
import glob
from alns import ALNS
from alns.accept import HillClimbing
from alns.select import RouletteWheel
from alns.stop import MaxIterations
import copy

# --- BƯỚC 2: ĐỌC DỮ LIỆU ---
def load_data(file_path):
    with open(file_path, 'r') as f:
        lines = f.readlines()
    capacity = int(lines[4].strip().split()[-1])
    data = []
    for line in lines[9:]:
        parts = line.split()
        if len(parts) >= 7:
            data.append([float(x) for x in parts])
    df = pd.DataFrame(data, columns=['ID', 'X', 'Y', 'Demand', 'Ready', 'Due', 'Service'])
    return df, capacity

# --- ĐỊNH NGHĨA TRẠNG THÁI (STATE) ---
class VrptwState:
    def __init__(self, routes, unassigned, data, dist_matrix):
        self.routes = routes
        self.unassigned = unassigned
        self.data = data
        self.dist_matrix = dist_matrix

    def copy(self):
        return copy.deepcopy(self)

    def objective(self):
        # Ưu tiên giảm số xe (như trong bảng nghiên cứu)
        num_vehicles = len(self.routes)
        total_dist = 0
        for route in self.routes:
            for i in range(len(route) - 1):
                total_dist += self.dist_matrix[int(route[i]), int(route[i+1])]
        return num_vehicles * 100000 + total_dist

# --- TOÁN TỬ PHÁ HỦY & PHỤC HỒI (DESTROY & REPAIR) ---
def random_removal(state, rnd_state):
    new_state = state.copy()
    if len(new_state.routes) > 0:
        route_idx = rnd_state.randint(len(new_state.routes))
        if len(new_state.routes[route_idx]) > 2:
            idx = rnd_state.randint(1, len(new_state.routes[route_idx]) - 1)
            customer = new_state.routes[route_idx].pop(idx)
            new_state.unassigned.append(customer)
    return new_state
def is_feasible(route, new_node, df, capacity, dist_matrix):
    """Check if new_node can be inserted into route (Capacity & Time Window)"""
    # 1. Kiểm tra tải trọng (Capacity)
    total_demand = sum(df.iloc[int(node)]['Demand'] for node in route if node != 0)
    if total_demand + df.iloc[int(new_node)]['Demand'] > capacity:
        return False
    
    # 2. Kiểm tra khung thời gian (Time Window)
    current_time = 0
    temp_route = route[:-1] + [new_node] + [route[-1]]
    
    for k in range(len(temp_route) - 1):
        u, v = int(temp_route[k]), int(temp_route[k+1])
        
        # Lấy thông tin từ DataFrame
        service_time_u = df.iloc[u]['Service']
        ready_time_v = df.iloc[v]['Ready']
        due_time_v = df.iloc[v]['Due']
        
        # Tính thời gian đến v
        arrival_v = current_time + service_time_u + dist_matrix[u, v]
        # Thời gian bắt đầu phục vụ (phải đợi nếu đến sớm)
        current_time = max(arrival_v, ready_time_v)
        
        # Nếu bắt đầu phục vụ sau giờ đóng cửa -> Không khả thi
        if current_time > due_time_v:
            return False
            
    return True

def greedy_insertion(state, rnd_state):
    """Repair operator: Insert unassigned customers into routes using greedy approach"""
    new_state = state.copy()
    rnd_state.shuffle(new_state.unassigned)
    
    # Calculate vehicle capacity (average demand based on total)
    total_demand = new_state.data['Demand'].sum()
    avg_capacity = 200  # Default capacity value
    
    while len(new_state.unassigned) > 0:
        customer = new_state.unassigned.pop()
        inserted = False
        
        for route in new_state.routes:
            if is_feasible(route, customer, new_state.data, avg_capacity, new_state.dist_matrix):
                route.insert(len(route) - 1, customer)  # Insert before depot (0)
                inserted = True
                break
        
        if not inserted:
            # Create new route if customer cannot fit in existing routes
            new_state.routes.append([0, customer, 0])
    
    return new_state
# --- CHƯƠNG TRÌNH CHÍNH ---

# 1. Khởi tạo danh sách kết quả TRƯỚC vòng lặp
results = []
folder = 'homberger_200_customer_instances'

# 2. Tự động lấy và sắp xếp danh sách các file dữ liệu
if os.path.exists(folder):
    # Read all .txt files from folder
    instances = sorted(glob.glob(os.path.join(folder, '*.TXT')))
    
    if instances:
        print(f"✓ Tìm thấy {len(instances)} file(s) .txt:")
        for idx, filepath in enumerate(instances, 1):
            filename = os.path.basename(filepath)
            print(f"  {idx}. {filename}")
    else:
        print(f"⚠ Không tìm thấy file .txt nào trong thư mục '{folder}'")
else:
    instances = []
    print(f"✗ Lỗi: Thư mục '{folder}' không tồn tại.")

# 3. Vòng lặp xử lý từng file
for filepath in instances:
    filename = os.path.basename(filepath)  # Extract filename from path
    
    # Đọc dữ liệu
    df, cap = load_data(filepath)
    
    # Tính ma trận khoảng cách để dùng trong is_feasible và objective
    coords = df[['X', 'Y']].values
    dist_matrix = np.sqrt(((coords[:, None, :] - coords[None, :, :]) ** 2).sum(-1))

    # Khởi tạo initial_state: Mỗi khách hàng 1 xe (bắt đầu từ 1, vì 0 là kho)
    num_customers = len(df) - 1  # Trừ 1 nút kho (depot)
    initial_routes = [[0, i, 0] for i in range(1, num_customers + 1)]
    initial_state = VrptwState(initial_routes, [], df, dist_matrix)

    # Cấu hình thuật toán ALNS
    alns = ALNS(np.random.RandomState(42))
    alns.add_destroy_operator(random_removal)
    alns.add_repair_operator(greedy_insertion)

    select = RouletteWheel([2, 1, 1, 1], 0.5, 1, 1)
    accept = HillClimbing()
    
    # MaxIterations: 100 để test nhanh, 25000 cho kết quả chính thức
    stop = MaxIterations(100) 
    
    print(f"Đang xử lý: {filename}...")
    result = alns.iterate(initial_state, select, accept, stop)
    best = result.best_state
    
    # 4. Thêm dữ liệu vào list results sau mỗi lần chạy xong 1 file
    results.append({
        'Instance': filename,
        'Vehicles': len(best.routes),
        'Distance': round(best.objective() % 100000, 2)
    })

# 5. Sau khi kết thúc vòng lặp, tạo DataFrame và in bảng tổng hợp
print("\n" + "="*30)
print("--- BẢNG TỔNG HỢP KẾT QUẢ ---")
print("="*30)
if results:
    final_report = pd.DataFrame(results)
    print(final_report.to_string(index=False))
else:
    print("Không có dữ liệu để hiển thị.")