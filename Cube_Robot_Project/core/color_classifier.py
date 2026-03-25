import numpy as np
from sklearn.cluster import KMeans

class CubeColorClassifier:
    def __init__(self):
        self.color_names = ['white', 'red', 'orange', 'yellow', 'green', 'blue']

    def classify_54_colors(self, hsv_list):
        hsv_arr = np.array(hsv_list, dtype=np.float64)
        if len(hsv_arr) != 54:
            raise ValueError(f"输入色块数量必须为 54，当前为 {len(hsv_arr)}")

        final_labels = np.array(['unknown'] * 54, dtype=object)

        # =========================================================
        # 第一步：基于 S 值剥离白色
        # =========================================================
        s_values = hsv_arr[:, 1]
        white_indices = np.argsort(s_values)[:9]  # S 值最小的 9 个必定是白色
        final_labels[white_indices] = 'white'

        # 获取剩余的 45 个色块
        non_white_indices = np.array([i for i in range(54) if i not in white_indices])
        non_white_hsv = hsv_arr[non_white_indices]

        # =========================================================
        # 第二步：带“重力锚点”的三角投影 K-means 
        # =========================================================
        h_values = non_white_hsv[:, 0]
        
        # 将 OpenCV 的 H (0-180) 映射为实际的弧度 (0-2π)
        # 投影到二维圆周上，此时红色的 0 和 179 会在空间上完美闭合
        angles = h_values * (np.pi / 90.0)
        x_coords = np.cos(angles)
        y_coords = np.sin(angles)
        circular_features = np.column_stack((x_coords, y_coords))

        # 标准 H 值参考: 红(0), 橙(18), 黄(30), 绿(60), 蓝(110)
        standard_h = np.array([0, 18, 30, 60, 110])
        standard_angles = standard_h * (np.pi / 90.0)
        seed_centers = np.column_stack((np.cos(standard_angles), np.sin(standard_angles)))

        # 强制使用锚点初始化，关闭随机初始化 (init=seed_centers)
        # 这样聚类出来的标签 0, 1, 2, 3, 4 将被死死钉在 红, 橙, 黄, 绿, 蓝 的区域！
        kmeans = KMeans(n_clusters=5, init=seed_centers, n_init=1, random_state=42)
        cluster_labels = kmeans.fit_predict(circular_features)
        
        # 标签直接映射，无需再做危险的相对位置排序
        red_c_id, orange_c_id, yellow_c_id, green_c_id, blue_c_id = 0, 1, 2, 3, 4

        # 先给黄、绿、蓝打上标签
        final_labels[non_white_indices[cluster_labels == yellow_c_id]] = 'yellow'
        final_labels[non_white_indices[cluster_labels == green_c_id]] = 'green'
        final_labels[non_white_indices[cluster_labels == blue_c_id]] = 'blue'

        # =========================================================
        # 第三步：红橙二次排序强制切分 (无阈值相位旋转法)
        # =========================================================
        # 提取被锚点圈定为红(0)和橙(1)的色块集合
        ro_mask = np.isin(cluster_labels, [red_c_id, orange_c_id])
        ro_indices = non_white_indices[ro_mask]
        ro_h_original = non_white_hsv[ro_mask, 0]

        # 将色相环逆时针旋转 90 度，把红色的 0 和 179 缝合到 90 附近
        # 此时红色必在 90 左右，橙色必在 110 左右，实现绝对的单调递增
        ro_h_shifted = (ro_h_original - 90) % 180
        ro_sorted_pairs = sorted(zip(ro_h_shifted, ro_indices))

        # 强制一刀切：较小的一半绝对是红色，较大的一半绝对是橙色
        red_indices = [idx for h, idx in ro_sorted_pairs[:9]]
        orange_indices = [idx for h, idx in ro_sorted_pairs[-9:]]
        
        final_labels[red_indices] = 'red'
        final_labels[orange_indices] = 'orange'

        print("\n--- 色块聚类数量核验 ---")
        for color in self.color_names:
            count = np.sum(final_labels == color)
            if count != 9:
                print(f"警告: {color} 数量为 {count}！Kociemba 可能报错。")
            else:
                print(f"数量正确：{color}: 9 个")

        return final_labels.tolist()

    def generate_kociemba_string(self, labels_54):
        # 中心块索引: U(4), R(13), F(22), D(31), L(40), B(49)
        center_indices = {'U': 4, 'R': 13, 'F': 22, 'D': 31, 'L': 40, 'B': 49}
        color_to_face = {labels_54[idx]: face for face, idx in center_indices.items()}
        
        k_string = "".join([color_to_face.get(c, '?') for c in labels_54])
        return k_string