import serial
import time

class SerialCommander:
    def __init__(self, port='COM3', baudrate=115200):
        # =========================================================
        # 核心映射：将 BFS 解算出的逻辑动作，完美映射到 STM32 的字符指令
        # =========================================================
        self.cmd_map = {
            'LC': b'1',  # 左臂(Front) 夹爪闭合
            'LO': b'2',  # 左臂(Front) 夹爪张开
            'RC': b'3',  # 右臂(Back)  夹爪闭合
            'RO': b'4',  # 右臂(Back)  夹爪张开
            
            "R'": b'5',  # 右臂(Back)  逆时针转动90度
            'R2': b'8',  # 右臂(Back)  顺时针转动180度 (注: 选8或6均可还原)
            'R':  b'7',  # 右臂(Back)  顺时针转动90度
            
            "L'": b'9',  # 左臂(Front) 逆时针转动90度
            'L2': b'C',  # 左臂(Front) 顺时针转动180度 (注: 选C或A均可还原)
            'L':  b'B'   # 左臂(Front) 顺时针转动90度
        }
        
        try:
            # 初始化串口 (注意在实际运行时核对 COM 口号)
            self.ser = serial.Serial(port, baudrate, timeout=1)
            print(f"✅ 串口 {port} 连接成功！采用单字符指令协议。")
        except serial.SerialException:
            print(f"❌ 串口 {port} 打开失败，请检查连线或端口号是否被占用。")
            self.ser = None

    def send_moves(self, robot_commands):
        """将 BFS 拆解的动作列表，转化为字符下发给 STM32"""
        if not self.ser or not self.ser.is_open:
            print("⚠️ 串口未打开，仅打印输出指令：")
            print(robot_commands)
            return

        print(f"\n🚀 开始下发 {len(robot_commands)} 个机械指令...")
        
        for cmd_string in robot_commands:
            # 1. 从字典中查出对应的单个字符（字节形式）
            char_cmd = self.cmd_map.get(cmd_string)
            
            if char_cmd:
                # 2. 直接发送该字符给 STM32
                self.ser.write(char_cmd)
                print(f"发送动作: {cmd_string:<4} -> 串口下发字符: '{char_cmd.decode()}'")
            else:
                print(f"⚠️ 遇到未知动作指令: {cmd_string}，已跳过。")
            
            # 3. 延时等待 STM32 执行完毕 
            # (注意：这里的延时需要根据你步进电机的实际转动时间进行微调)
            if 'O' in cmd_string or 'C' in cmd_string:
                time.sleep(0.15) # 气缸张合耗时较短 (约 150ms)
            elif '2' in cmd_string:
                time.sleep(0.5)  # 180度旋转耗时最长
            else:
                time.sleep(0.3)  # 90度旋转耗时
                
        print("\n🎉 全部指令下发完毕！魔方已还原！")