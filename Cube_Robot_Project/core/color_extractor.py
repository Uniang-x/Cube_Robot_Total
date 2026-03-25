import cv2
import numpy as np

class CubeColorExtractor:
    def __init__(self):
        self.calibration = {
            'U': {
                'view': 'up',
                'points': [
                    (574, 462), (706, 462), (838, 468),
                    (588, 542), (712, 546), (830, 546),
                    (600, 608), (712, 608), (822, 606)
                ]
            },
            'R': {
                'view': 'right',
                'points': [
                    (688, 588), (594, 512), (512, 448),
                    (718, 506), (664, 434), (582, 362),
                    (826, 422), (710, 362), (658, 284)
                ]
            },
            'F': {
                'view': 'down',
                'points': [
                    (566, 436), (568, 348), (574, 256),
                    (628, 462), (634, 350), (630, 234),
                    (712, 478), (714, 356), (714, 220)
                ]
            },
            'D': {
                'view': 'down',
                'points': [
                    (814, 480), (814, 354), (812, 222),
                    (890, 468), (890, 350), (888, 230),
                    (946, 438), (948, 348), (946, 244)
                ]
            },
            'L': {
                'view': 'left',
                'points': [
                    (810, 446), (720, 532), (634, 624),
                    (724, 350), (626, 444), (580, 526),
                    (636, 258), (548, 390), (450, 446)
                ]
            },
            'B': {
                'view': 'up',
                'points': [
                    (848, 372), (708, 370), (576, 362),
                    (836, 290), (716, 286), (594, 288),
                    (826, 226), (716, 216), (610, 214)
                ]
            }
        }
            
        # Kociemba 要求的标准面序
        self.standard_order = ['U', 'R', 'F', 'D', 'L', 'B']

    def get_hsv_median(self, hsv_img, x, y, roi_size=10):
        """提取中心点周围 roi_size x roi_size 区域的 HSV 中值"""
        h, w = hsv_img.shape[:2]
        half = roi_size // 2

        # 边界防溢出保护
        y1, y2 = max(0, y - half), min(h, y + half)
        x1, x2 = max(0, x - half), min(w, x + half)

        roi = hsv_img[y1:y2, x1:x2]

        # 如果区域为空（极端越界情况），返回黑色兜底
        if roi.size == 0:
            return [0, 0, 0]

        # 分别计算 H, S, V 的中值
        h_med = np.median(roi[:, :, 0])
        s_med = np.median(roi[:, :, 1])
        v_med = np.median(roi[:, :, 2])

        return [h_med, s_med, v_med]

    def extract_54_colors(self, frames_dict):
        """
        传入 4 个摄像头的最新高清画面，输出 54 个 HSV 数据列表。
        """
        hsv_frames = {}
        
        # 1. 图像预处理：高斯滤波降噪 + BGR转HSV + V通道均衡化 (抗反光/阴影)
        for view, frame in frames_dict.items():
            if frame is None or frame.size == 0:
                print(f"警告: 摄像头 {view} 画面无效")
                continue
            
            # 高斯滤波平滑
            blurred = cv2.GaussianBlur(frame, (3, 3), 0)
            hsv = cv2.cvtColor(blurred, cv2.COLOR_BGR2HSV)
            
            h, s, v = cv2.split(hsv)
            
            v = np.clip(v.astype(np.int16) * 1.0, 0, 255).astype(np.uint8)#调节亮度1.0
            s = np.clip(s.astype(np.int16) * 1.0, 0, 255).astype(np.uint8)#调节饱和度1.0
            
            clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
            v_eq = clahe.apply(v)
            hsv_eq = cv2.merge([h, s, v_eq])
            # ------------------------------
            
            hsv_frames[view] = hsv_eq

        total_hsv_list = []

        # 2. 严格按 U-R-F-D-L-B 的顺序提取颜色
        for face in self.standard_order:
            face_config = self.calibration[face]
            view = face_config['view']      
            points = face_config['points']  

            if view not in hsv_frames:
                print(f"错误: 找不到 {view} 摄像头的画面，无法提取 {face} 面。")
                total_hsv_list.extend([[0, 0, 0]] * 9)
                continue

            hsv_img = hsv_frames[view]

            for (x, y) in points:
                hsv_val = self.get_hsv_median(hsv_img, int(x), int(y))
                total_hsv_list.append(hsv_val)

        return total_hsv_list