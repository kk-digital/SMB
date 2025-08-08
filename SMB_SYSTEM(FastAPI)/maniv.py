import serial
import time


def send_hex_frame(valve_ser,hex_string):
    """发送16进制帧数据到RS232设备"""
    # 将16进制字符串转换为字节
    byte_data = bytes.fromhex(hex_string)
    valve_ser.write(byte_data)  # 发送字节
    print(f"发送: {hex_string}")

def getcommand(target):
    address="00"
    func="A4"
    total = 0
    cnt=0
    command = ""
    connector = " "
    head = "CC"
    tail = "DD"
    t=int(target, 16)-1
    if t>0:
        passby=(hex(t)[2:].upper())[-2:].zfill(2)
    else:
        passby="0A"
    raw_command=[head,address,func,target,passby,tail]
    for hex_str in raw_command:
        # 将每个16进制字符串转换为整数并累加
        total += int(hex_str, 16)
        command=command+hex_str+connector
        if ((int(hex_str, 16))% 2 != 0):
            cnt += 1
    sumcheck = (hex(total)[-2:].upper()).zfill(2)
    paritycheck = (hex(cnt)[2:].upper())[-2:].zfill(2)
    command=command+sumcheck+connector+paritycheck
    return command

def receive_data(valve_ser):
    """接收RS232设备返回的数据包"""
    if valve_ser.in_waiting > 0:  # 检查是否有数据可读
        data = valve_ser.read(valve_ser.in_waiting)  # 读取所有可用数据
        return data.hex().upper()  # 转换为16进制字符串
    return None
#pump_ser.write(b'A\n')
#time.sleep(5)
# 示例：发送16进制帧数据
# c=getcommand("02")
# send_hex_frame(c)
# # 等待一段时间以接收响应
# time.sleep(3)
#
# c=getcommand("07")
# send_hex_frame(c)
# # 等待一段时间以接收响应
# time.sleep(3)
#
# c=getcommand("0A")
# send_hex_frame(c)
# # 等待一段时间以接收响应
# time.sleep(3)
# # 示例：接收数据包
# response = receive_data()
# if response:
#     print(f"接收到: {response}")
# else:
#     print("没有接收到数据")
#
# message='S'
# #run_pump()
# time.sleep(2)
#
# # 关闭串行端口

