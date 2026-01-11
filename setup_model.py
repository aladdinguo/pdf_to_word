# setup_model.py
import os
import shutil
from pathlib import Path

def setup_model():
    # 你的下载文件路径
    downloaded_files = Path(r"你的下载目录")  # 修改为实际路径
    
    # 目标目录（Windows）
    target_dir = Path.home() / ".cache" / "huggingface" / "hub" / "models--docling-project--docling-layout-heron" / "snapshots" / "main"
    
    # 创建目录
    target_dir.mkdir(parents=True, exist_ok=True)
    
    # 复制文件
    for file in downloaded_files.glob("*"):
        if file.is_file():
            shutil.copy(file, target_dir / file.name)
            print(f"已复制: {file.name}")
    
    # 设置环境变量
    os.environ['HF_HOME'] = str(Path.home() / ".cache" / "huggingface")
    os.environ['HF_HUB_OFFLINE'] = '1'  # 离线模式
    
    print(f"模型已放置在: {target_dir}")
    print("\n现在可以运行: docling .\\PDF_20251204_195014.pdf")

if __name__ == "__main__":
    setup_model()