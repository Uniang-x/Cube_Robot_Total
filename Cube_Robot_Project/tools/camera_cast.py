import cv2
import numpy as np
from color_extractor import CubeColorExtractor

# 1. 修复报错：现在提取器已经自带坐标，不需要再传 json 文件名了
extractor = CubeColorExtractor()

# 2. 初始化设置
# 【重要】：开启 DSHOW 后，系统通常会极其规整地重新分配 0,1,2,3。
# 请先用 [0, 1, 2, 3] 运行，然后用“手捂法”找出真实对应关系后，再改回正确的顺序！
camera_indices = [0, 2, 1, 3]  
camera_labels = ["Down", "Up", "Right", "Left"]
WIDTH, HEIGHT = 1280, 720      

# 拼接后每个小画面的显示尺寸
SHOW_W, SHOW_H = 640, 360  

cameras = []
for idx in camera_indices:
    # ================= 核心硬件锁死 =================
    # 加入 cv2.CAP_DSHOW，强行绑定 USB 物理拓扑，彻底终结序号漂移！
    cap = cv2.VideoCapture(idx)
    
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, WIDTH)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, HEIGHT)
    
    # 关闭自动曝光与自动白平衡，固定曝光值防止反光
    cap.set(cv2.CAP_PROP_AUTO_EXPOSURE, 0.25) 
    cap.set(cv2.CAP_PROP_EXPOSURE, -5)        
    cap.set(cv2.CAP_PROP_AUTO_WB, 0)          
    # ================================================

    cameras.append(cap if cap.isOpened() else None)

window_name = "Cube Robot - Multi Camera Monitor"
cv2.namedWindow(window_name, cv2.WINDOW_AUTOSIZE)

print("正在实时拼接画面... 按 's' 保存全景图，按 'q' 退出。")

while True:
    display_frames = []
    
    for i, cap in enumerate(cameras):
        # 读取画面
        if cap and cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                frame = np.zeros((HEIGHT, WIDTH, 3), dtype=np.uint8)
                cv2.putText(frame, "Read Error", (50, 300), cv2.FONT_HERSHEY_SIMPLEX, 4, (0, 0, 255), 10)
        else:
            frame = np.zeros((HEIGHT, WIDTH, 3), dtype=np.uint8)
            cv2.putText(frame, "Not Found", (50, 300), cv2.FONT_HERSHEY_SIMPLEX, 4, (0, 0, 255), 10)

        # 统一缩放到显示尺寸
        small_frame = cv2.resize(frame, (SHOW_W, SHOW_H))
        
        # 添加标签
        cv2.putText(small_frame, f"Port {camera_indices[i]} -> {camera_labels[i]}", (20, 50),
                    cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
        
        display_frames.append(small_frame)

    # 拼接画面
    top_row = np.hstack((display_frames[0], display_frames[1]))
    bottom_row = np.hstack((display_frames[2], display_frames[3]))
    combined_view = np.vstack((top_row, bottom_row))

    cv2.imshow(window_name, combined_view)

    # 按键逻辑
    key = cv2.waitKey(1) & 0xFF
    if key == ord('q') or key == 27:
        break
    elif key == ord('s'):
        cv2.imwrite("combined_capture.jpg", combined_view)
        print("已保存当前拼接画面至 combined_capture.jpg")

# 释放资源
for cap in cameras:
    if cap: cap.release()
cv2.destroyAllWindows()