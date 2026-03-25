import cv2
import numpy as np
from core.color_extractor import CubeColorExtractor
from core.color_classifier import CubeColorClassifier

# ====================== 1. 初始化硬件与算法组件 ======================
camera_indices = [1, 0, 3, 4]  
# 注意：键名必须和标定工具、提取器中的 view 保持完全一致！
camera_labels = ["down", "up", "right", "left"] 
WIDTH, HEIGHT = 1280, 720      
SHOW_W, SHOW_H = 640, 360      

# 实例化我们之前写的提取器和分类器
try:
    extractor = CubeColorExtractor()
    classifier = CubeColorClassifier()
    print("✅ 算法组件加载成功！")
except Exception as e:
    print(f"❌ 启动失败: {e}\n请确保已运行标定工具生成 cube_calibration.json")
    exit()

# 用于可视化的 BGR 颜色字典 (OpenCV 是 BGR 格式)
DRAW_COLORS = {
    'white': (255, 255, 255),
    'red': (0, 0, 255),
    'orange': (0, 165, 255),
    'yellow': (0, 255, 255),
    'green': (0, 255, 0),
    'blue': (255, 0, 0),
    'unknown': (128, 128, 128)
}

# ====================== 2. 启动摄像头 ======================
cameras = []
for idx in camera_indices:
    cap = cv2.VideoCapture(idx)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, WIDTH)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, HEIGHT)
    cameras.append(cap if cap.isOpened() else None)

cv2.namedWindow("Live View", cv2.WINDOW_AUTOSIZE)
print("\n=== 魔方识别测试系统 ===")
print("按 'r' 键进行颜色识别并核对")
print("按 'q' 键退出程序")

# ====================== 3. 主循环 ======================
while True:
    frames_dict = {}       # 存放高清原图 (用于算法提取)
    display_frames = []    # 存放缩放图 (用于实时预览)
    
    for i, cap in enumerate(cameras):
        view_name = camera_labels[i]
        if cap and cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                frame = np.zeros((HEIGHT, WIDTH, 3), dtype=np.uint8)
        else:
            frame = np.zeros((HEIGHT, WIDTH, 3), dtype=np.uint8)

        # 存入字典供算法使用
        frames_dict[view_name] = frame.copy()

        # 缩放供实时显示
        small_frame = cv2.resize(frame, (SHOW_W, SHOW_H))
        cv2.putText(small_frame, f"{view_name} Cam", (20, 40),
                    cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
        display_frames.append(small_frame)

    # 拼接实时画面
    top_row = np.hstack((display_frames[0], display_frames[1]))
    bottom_row = np.hstack((display_frames[2], display_frames[3]))
    live_view = np.vstack((top_row, bottom_row))

    cv2.imshow("Live View", live_view)

    # ====================== 4. 按键触发识别逻辑 ======================
    key = cv2.waitKey(1) & 0xFF
    if key == ord('q') or key == 27:
        break
    elif key == ord('r'):
        print("\n⏳ 正在提取颜色并聚类...")
        try:
            # 步骤 A: 提取 54 个色块的 HSV
            hsv_list = extractor.extract_54_colors(frames_dict)
            
            # ======== 新增：核心数据透视调试代码 ========
            print("\n--- 原始 HSV 数据观测 (前 9 个块为 U 面) ---")
            for i in range(9):
                print(f"U面块 {i+1}: H={int(hsv_list[i][0])}, S={int(hsv_list[i][1])}, V={int(hsv_list[i][2])}")
            # ============================================

            # 步骤 B: 运行底层分类算法 (S值剥离 + 红橙纠偏)
            color_labels = classifier.classify_54_colors(hsv_list)
            
            # 步骤 C: 生成算法使用的字符串 (顺便验证映射是否正确)
            cube_string = classifier.generate_kociemba_string(color_labels)
            print(f"🎯 Kociemba 字符串: {cube_string}")

            # ---------------------------------------------------------
            # 步骤 D: 将识别结果画回高清图片上，用于人工比对
            # ---------------------------------------------------------
            annotated_frames = {k: v.copy() for k, v in frames_dict.items()}
            
            # 由于 color_labels 是按 U-R-F-D-L-B 顺序的，我们需要遍历标定配置来对号入座
            label_index = 0
            for face in extractor.standard_order:  # ['U', 'R', 'F', 'D', 'L', 'B']
                face_config = extractor.calibration[face]
                view = face_config['view']
                points = face_config['points']
                
                for (x, y) in points:
                    detected_color = color_labels[label_index]
                    bgr_color = DRAW_COLORS.get(detected_color, (128,128,128))
                    
                    # 在原图上画一个实心圆和文字说明
                    cv2.circle(annotated_frames[view], (int(x), int(y)), 15, bgr_color, -1)
                    cv2.circle(annotated_frames[view], (int(x), int(y)), 15, (255,255,255), 2) # 白边
                    
                    # 黑色底框，让文字更清晰
                    cv2.rectangle(annotated_frames[view], (int(x)-20, int(y)-40), (int(x)+50, int(y)-15), (0,0,0), -1)
                    cv2.putText(annotated_frames[view], detected_color[0].upper(), (int(x)-10, int(y)-20), 
                                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255,255,255), 2)
                    
                    label_index += 1

            # 将画好标注的画面缩放并拼接成结果图
            res_disp = []
            for view_name in camera_labels:
                res_disp.append(cv2.resize(annotated_frames[view_name], (SHOW_W, SHOW_H)))
            
            res_top = np.hstack((res_disp[0], res_disp[1]))
            res_bottom = np.hstack((res_disp[2], res_disp[3]))
            result_view = np.vstack((res_top, res_bottom))
            
            # 弹出静止的识别结果窗口
            cv2.imshow("Recognition Result (Press any key on this window to close)", result_view)
            
        except Exception as e:
            print(f"❌ 识别过程中发生错误: {e}")

# 清理资源
for cap in cameras:
    if cap: cap.release()
cv2.destroyAllWindows()