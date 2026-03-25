import cv2
import numpy as np
import json

# ====================== 1. 基础与摄像头配置 ======================
camera_indices = [1, 0, 3, 4]  # 你的摄像头索引
camera_labels = ["Down", "Up", "Right", "Left"]
WIDTH, HEIGHT = 1280, 720      # 原始采集分辨率
SHOW_W, SHOW_H = 640, 360      # 拼接画面的单格分辨率

# Kociemba 标准面序
FACES = ['U', 'R', 'F', 'D', 'L', 'B']
FACE_NAMES = {'U': '顶面(Up)', 'R': '右面(Right)', 'F': '前面(Front)', 
              'D': '底面(Down)', 'L': '左面(Left)', 'B': '后面(Back)'}

# 全局状态变量
collected_points = []  # 存储已采集的点
current_step = 0       # 当前采集到第几个点 (0 - 53)
TOTAL_STEPS = 54

# ====================== 2. 坐标映射逻辑 ======================
def map_click_to_original(cx, cy):
    """将拼图上(1280x720)的点击坐标，映射回原始摄像头(1280x720)的坐标及归属"""
    scale_x = WIDTH / SHOW_W
    scale_y = HEIGHT / SHOW_H
    
    if cy < SHOW_H and cx < SHOW_W:
        view = 'down'
        orig_x, orig_y = cx * scale_x, cy * scale_y
    elif cy < SHOW_H and cx >= SHOW_W:
        view = 'up'
        orig_x, orig_y = (cx - SHOW_W) * scale_x, cy * scale_y
    elif cy >= SHOW_H and cx < SHOW_W:
        view = 'right'
        orig_x, orig_y = cx * scale_x, (cy - SHOW_H) * scale_y
    else:
        view = 'left'
        orig_x, orig_y = (cx - SHOW_W) * scale_x, (cy - SHOW_H) * scale_y
        
    return view, int(orig_x), int(orig_y)

# ====================== 3. 鼠标回调事件 ======================
def mouse_callback(event, x, y, flags, param):
    global current_step, collected_points
    
    # 标定完成就不再接收点击
    if current_step >= TOTAL_STEPS:
        return

    # 左键点击：记录点位
    if event == cv2.EVENT_LBUTTONDOWN:
        view, orig_x, orig_y = map_click_to_original(x, y)
        face = FACES[current_step // 9]
        block_idx = (current_step % 9) + 1
        
        point_data = {
            'face': face,
            'block': block_idx,
            'view': view,
            'orig_x': orig_x,
            'orig_y': orig_y,
            'display_x': x,
            'display_y': y
        }
        collected_points.append(point_data)
        current_step += 1
        print(f"✅ 记录 {face}{block_idx} -> 摄像头: {view}, 原始坐标: ({orig_x}, {orig_y})")

        if current_step == TOTAL_STEPS:
            save_calibration()

    # 右键点击：撤销上一步
    elif event == cv2.EVENT_RBUTTONDOWN:
        if current_step > 0:
            removed = collected_points.pop()
            current_step -= 1
            print(f"撤销: 移除了 {removed['face']}{removed['block']}")

# ====================== 4. 保存标定数据 ======================
def save_calibration():
    # 将线性列表重组为按面归类的字典，方便后续解算直接读取
    config = {face: {'view': '', 'points': []} for face in FACES}
    
    for pt in collected_points:
        face = pt['face']
        # 记录该面属于哪个摄像头（以该面第1个点的点击位置为准）
        if not config[face]['view']:
            config[face]['view'] = pt['view']
        # 存入坐标
        config[face]['points'].append((pt['orig_x'], pt['orig_y']))
        
    with open('cube_calibration.json', 'w', encoding='utf-8') as f:
        json.dump(config, f, indent=4, ensure_ascii=False)
    print("\n🎉 54 个点位标定完成！数据已保存至 'cube_calibration.json'")

# ====================== 5. 主循环 ======================
cameras = []
for idx in camera_indices:
    cap = cv2.VideoCapture(idx)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, WIDTH)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, HEIGHT)
    cameras.append(cap if cap.isOpened() else None)

window_name = "Cube Calibration Tool"
cv2.namedWindow(window_name, cv2.WINDOW_AUTOSIZE)
cv2.setMouseCallback(window_name, mouse_callback)

print("=== 魔方标定工具已启动 ===")
print("请严格按照屏幕顶部的提示，依次点击色块中心。右键可撤销。")

while True:
    display_frames = []
    
    for i, cap in enumerate(cameras):
        if cap and cap.isOpened():
            ret, frame = cap.read()
            if not ret: frame = np.zeros((HEIGHT, WIDTH, 3), dtype=np.uint8)
        else:
            frame = np.zeros((HEIGHT, WIDTH, 3), dtype=np.uint8)

        small_frame = cv2.resize(frame, (SHOW_W, SHOW_H))
        cv2.putText(small_frame, f"{camera_labels[i]} Cam", (20, 40),
                    cv2.FONT_HERSHEY_SIMPLEX, 1, (200, 200, 200), 2)
        display_frames.append(small_frame)

    top_row = np.hstack((display_frames[0], display_frames[1]))
    bottom_row = np.hstack((display_frames[2], display_frames[3]))
    combined_view = np.vstack((top_row, bottom_row))

    # --- 绘制已捕捉的点位 ---
    for pt in collected_points:
        cx, cy = pt['display_x'], pt['display_y']
        cv2.circle(combined_view, (cx, cy), 6, (0, 255, 0), -1)
        cv2.putText(combined_view, f"{pt['face']}{pt['block']}", (cx+10, cy-10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)

    # --- 绘制当前操作提示栏 ---
    if current_step < TOTAL_STEPS:
        face = FACES[current_step // 9]
        block_idx = (current_step % 9) + 1
        prompt_text = f"TARGET: {face}{block_idx} | {FACE_NAMES[face]} -> Point {block_idx}/9 (Z-Scan)"
        
        # 顶部画一个半透明黑色背景框让文字更清晰
        overlay = combined_view.copy()
        cv2.rectangle(overlay, (0, 0), (1280, 60), (0, 0, 0), -1)
        combined_view = cv2.addWeighted(overlay, 0.7, combined_view, 0.3, 0)
        
        cv2.putText(combined_view, prompt_text, (50, 40),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 0, 255), 3)
        cv2.putText(combined_view, "Left Click: Select | Right Click: Undo | ESC: Quit", (50, 80),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
    else:
        cv2.putText(combined_view, "CALIBRATION COMPLETE! Saved to JSON.", (200, 360),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.5, (0, 255, 0), 4)

    cv2.imshow(window_name, combined_view)

    key = cv2.waitKey(1) & 0xFF
    if key == ord('q') or key == 27:
        break

for cap in cameras:
    if cap: cap.release()
cv2.destroyAllWindows()
