import uvicorn
import os

if __name__ == "__main__":
    # 确保工作目录在项目根目录，以便能正确加载 DLL 文件
    # 这对于依赖相对路径加载动态链接库的程序至关重要
    project_root = os.path.dirname(os.path.abspath(__file__))
    os.chdir(project_root)
    print(f"Current working directory set to: {os.getcwd()}")

    # 启动应用
    # host='0.0.0.0' 允许从网络中的任何设备访问
    # reload=True 会在代码更改时自动重启服务器，方便开发
    uvicorn.run("orchestration_server.main:app", host="0.0.0.0", port=5000, reload=True)