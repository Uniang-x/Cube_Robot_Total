import serial
import time

# 请修改为您实际的 COM 口
PORT = 'COM4' 
BAUDRATE = 115200

try:
    ser = serial.Serial(PORT, BAUDRATE, timeout=1)
    print(f"✅ 已连接至 {PORT}。可以开始发送指令测试！")
    print("可用指令示例: 1(左闭合), 2(左张开), B(左转90度), 7(右转90度)...")
    print("输入 'quit' 退出。")
    
    while True:
        # 在控制台等待您手动输入
        user_cmd = input("\n请输入测试字符指令: ").strip()
        
        if user_cmd.lower() == 'quit':
            break
            
        if user_cmd:
            # 将输入的字符转为字节并下发
            ser.write(user_cmd.encode('utf-8'))
            print(f"-> 已发送: {user_cmd}")
            
            # 可选：读取下位机是否回传了确认信息
            time.sleep(0.1)
            if ser.in_waiting:
                print(f"<- STM32 返回: {ser.read(ser.in_waiting)}")

except Exception as e:
    print(f"串口错误: {e}")
finally:
    if 'ser' in locals() and ser.is_open:
        ser.close()