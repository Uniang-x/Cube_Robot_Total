from robot_brain import CubeBrain

if __name__ == '__main__':
    # 1. 交互式输入：让程序等待你在终端粘贴字符串
    print("================ 魔方解算核心测试 ================")
    user_input = input("👇 请在此处粘贴 54 位的 Kociemba 字符串并按回车:\n> ").strip()
    
    # 兜底机制：如果你直接按了回车没输入，就用默认的合法打乱状态测试
    if not user_input:
        print("⚠️ 未检测到输入，将使用默认测试字符串...")
        test_string = "DRLUUBFBRBLURRLRUBLRDDFDLFUFUFFDBRDUBRUFLLFDDBFLUBLRBD"
    else:
        test_string = user_input
    
    # 基本长度校验
    if len(test_string) != 54:
        print(f"⚠️ 严重警告: 字符串长度不对！当前长度为 {len(test_string)}，标准必须是 54 位。")

    print(f"\n🔍 正在解算字符串: {test_string}")

    # 2. 实例化大脑并进行解算
    brain = CubeBrain()
    robot_moves = brain.solve_from_string(test_string)
    
    if robot_moves:
        print(f"\n🧠 BFS 引擎拆解完毕！共生成 {len(robot_moves)} 个机械原子动作:")
        
        # 打印出所有的动作，方便你一行行核对物理逻辑
        print("动作流: ", robot_moves)
        print("\n✅ 测试完成。")
        
    else:
        print("\n❌ 解算提前终止。")