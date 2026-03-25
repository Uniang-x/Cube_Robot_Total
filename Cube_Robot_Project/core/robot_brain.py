import kociemba
from collections import deque

class CubeBrain:
    def __init__(self):
        # 初始物理姿态：前臂夹 F (index 2), 后臂夹 D (index 1)
        self.state = ('U', 'D', 'F', 'B', 'L', 'R')

    def _get_kociemba_string(self, color_labels):
        """将颜色列表转换为 Kociemba 字符串"""
        center_indices = {'U': 4, 'R': 13, 'F': 22, 'D': 31, 'L': 40, 'B': 49}
        color_to_face = {color_labels[idx]: face for face, idx in center_indices.items()}
        return "".join([color_to_face.get(c, '?') for c in color_labels])

    def _get_transitions(self, state):
        """定义双臂配合翻滚魔方的基础姿态转移"""
        u, d, f, b, l, r = state
        return {
            'ROLL_CW':  (l, r, f, b, d, u), # 前臂转，后臂松
            'ROLL_CCW': (r, l, f, b, u, d),
            'ROLL_180': (d, u, f, b, r, l),
            'YAW_CW':   (u, d, r, l, f, b), # 后臂转，前臂松
            'YAW_CCW':  (u, d, l, r, b, f),
            'YAW_180':  (u, d, b, f, r, l)
        }

    def _bfs_path_to_face(self, target_face):
        """BFS广度搜索：寻找把目标面翻转到前臂(F)或后臂(D)的最短路径"""
        queue = deque([(self.state, [])])
        visited = {self.state}

        while queue:
            current_state, path = queue.popleft()
            if current_state[1] == target_face or current_state[2] == target_face:
                self.state = current_state 
                return current_state, path

            for action_name, next_state in self._get_transitions(current_state).items():
                if next_state not in visited:
                    visited.add(next_state)
                    queue.append((next_state, path + [action_name]))
        return self.state, []

    def solve_to_robot_moves(self, color_labels):
        """核心主函数1：输入颜色列表，输出下位机机械动作指令集合"""
        k_string = self._get_kociemba_string(color_labels)
        return self.solve_from_string(k_string)

    def solve_from_string(self, k_string):
        """核心主函数2：直接传入已知 54 位 Kociemba 字符串进行解算"""
        try:
            # 获取数学解
            k_solution = kociemba.solve(k_string).split()
            print(f"🎯 成功求得 Kociemba 数学解: {k_solution}")
        except ValueError as e:
            print(f"❌ Kociemba 解算失败，请检查字符串是否合法: {e}")
            return []

        # ==================== STM32 单字符指令映射字典 ====================
        cmd_map = {
            'ARM1_HOLD': 'LC', 'ARM1_FREE': 'LO', # 左臂 (Front) 张合
            'ARM2_HOLD': 'RC', 'ARM2_FREE': 'RO', # 右臂 (Down)  张合
            'ARM2_CCW':  "R'", 'ARM2_CW':  'R', 'ARM2_180': 'R2', # 右臂旋转
            'ARM1_CCW':  "L'", 'ARM1_CW':  'L', 'ARM1_180': 'L2'  # 左臂旋转
        }

        # BFS 转换为双臂机械步骤
        robot_commands = []
        for move in k_solution:
            target_face = move[0]
            twist_type = move[1:] if len(move) > 1 else ''
            
            final_state, path = self._bfs_path_to_face(target_face)
            
            # 1. 翻译翻转路径
            for p in path:
                if p.startswith('ROLL'):
                    arm1_action = f"ARM1_{p.split('_')[1]}"
                    # 右臂松 -> 左臂转 -> 右臂紧
                    robot_commands.extend([cmd_map['ARM2_FREE'], cmd_map[arm1_action], cmd_map['ARM2_HOLD']])
                elif p.startswith('YAW'):
                    arm2_action = f"ARM2_{p.split('_')[1]}"
                    # 左臂松 -> 右臂转 -> 左臂紧
                    robot_commands.extend([cmd_map['ARM1_FREE'], cmd_map[arm2_action], cmd_map['ARM1_HOLD']])
            
            # 2. 翻译目标拧面动作
            twist_dir = {'': 'CW', "'": 'CCW', '2': '180'}[twist_type]
            
            if final_state[2] == target_face:
                # 目标在前臂 (ARM1)。必须先松开后臂 (ARM2) 才能拧！
                robot_commands.extend([
                    cmd_map['ARM2_FREE'],        # 释放对相邻面的干涉
                    cmd_map[f'ARM1_{twist_dir}'],# 单夹持安全旋转
                    cmd_map['ARM2_HOLD']         # 重新抓紧
                ])
            elif final_state[1] == target_face:
                # 目标在后臂 (ARM2)。必须先松开前臂 (ARM1) 才能拧！
                robot_commands.extend([
                    cmd_map['ARM1_FREE'],        # 释放对相邻面的干涉
                    cmd_map[f'ARM2_{twist_dir}'],# 单夹持安全旋转
                    cmd_map['ARM1_HOLD']         # 重新抓紧
                ])

        return robot_commands