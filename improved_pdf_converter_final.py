import logging
import os
import re
from pathlib import Path
import PyPDF2
import io

# 导入OCR库
from PIL import Image
import pytesseract

# 设置tesseract路径（根据实际安装位置调整）
tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'  # 默认安装路径，根据实际调整
# 如果是Linux系统，使用以下路径：
# tesseract_cmd = '/usr/bin/tesseract'
# 如果是Mac系统，使用以下路径：
# tesseract_cmd = '/usr/local/bin/tesseract'
pytesseract.pytesseract.tesseract_cmd = tesseract_cmd

# 确保tesseract已安装
if not os.path.exists(tesseract_cmd):
    logging.warning(f"Tesseract OCR未找到，将无法处理图片PDF。请安装Tesseract或修改tesseract_cmd路径。")
    logging.info("Windows安装: https://github.com/tesseract-ocr/tesseract/wiki/Downloads")
    logging.info("Linux安装: sudo apt install tesseract-ocr")
    logging.info("Mac安装: brew install tesseract")

# 检查必要的依赖
pymupdf_available = True
markdownify_available = True

try:
    import fitz  # PyMuPDF
except ImportError:
    pymupdf_available = False
    logging.warning("PyMuPDF库未安装，无法处理图片PDF。安装命令: pip install pymupdf")

try:
    import markdownify
except ImportError:
    markdownify_available = False
    logging.warning("markdownify库未安装，无法生成Markdown文件。安装命令: pip install markdownify")

def clean_text(text):
    """清理文本，移除多余的空格和换行"""
    # 合并多个换行
    text = re.sub(r'\n\s*\n', '\n\n', text)
    # 移除多余的空格
    text = re.sub(r'[ \t]+', ' ', text)
    # 移除行首尾空格
    text = '\n'.join(line.strip() for line in text.split('\n'))
    return text.strip()


def pdf_to_markdown_simple(pdf_path, output_dir):
    """使用PyPDF2将PDF转换为Markdown格式（简单可靠的方法）"""
    pdf_path = Path(pdf_path)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    logging.info(f"使用简单方法处理: {pdf_path.name}")
    
    try:
        with open(pdf_path, 'rb') as file:
            pdf_reader = PyPDF2.PdfReader(file)
            total_pages = len(pdf_reader.pages)
            
            logging.info(f"PDF页数: {total_pages}")
            
            # 提取所有页面的文本
            all_text = ''
            for page_num in range(total_pages):
                page = pdf_reader.pages[page_num]
                text = page.extract_text()
                all_text += text + '\n\n'
            
            # 检查是否是图片PDF（文本很少）
            cleaned_text = clean_text(all_text)
            text_length = len(cleaned_text)
            
            if text_length < 100:  # 如果文本很少，可能是图片PDF
                logging.warning(f"检测到图片PDF（文本长度: {text_length}），简单方法可能无法提取内容")
                logging.info("建议使用OCR方法处理图片PDF")
                return False, None  # 返回失败，让上层逻辑使用OCR方法
            
            # 转换为Markdown格式
            markdown_content = f"# {pdf_path.stem}\n\n"
            
            # 按段落分割
            paragraphs = cleaned_text.split('\n\n')
            for para in paragraphs:
                if para.strip():
                    # 检查是否是标题（包含冒号或较短的行）
                    if '：' in para or len(para) < 50:
                        markdown_content += f"## {para}\n\n"
                    else:
                        markdown_content += f"{para}\n\n"
            
            # 保存Markdown文件
            md_file = output_dir / f"{pdf_path.stem}_content.md"
            with open(md_file, 'w', encoding='utf-8') as f:
                f.write(markdown_content)
            
            logging.info(f"Markdown转换完成，结果已保存到: {md_file}")
            
            # 同时保存HTML版本以便兼容
            html_content = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>{pdf_path.stem}</title>
</head>
<body>
    <pre>{cleaned_text}</pre>
</body>
</html>"""
            
            html_file = output_dir / f"{pdf_path.stem}_content.html"
            with open(html_file, 'w', encoding='utf-8') as f:
                f.write(html_content)
            
            logging.info(f"HTML版本已保存到: {html_file}")
            
            return True, md_file
            
    except Exception as e:
        logging.error(f"简单方法处理 {pdf_path.name} 时出错: {e}")
        return False, None


def process_single_pdf_ocr(pdf_path: Path, output_dir: Path):
    """使用OCR处理单个图片PDF文件"""
    logging.info(f"使用OCR处理: {pdf_path.name}")
    
    output_dir.mkdir(parents=True, exist_ok=True)
    
    try:
        # 检查tesseract是否可用
        if not os.path.exists(tesseract_cmd):
            logging.error(f"Tesseract OCR未安装或路径错误，无法处理图片PDF")
            return False, None
        
        # 检查PyMuPDF是否可用
        if not pymupdf_available:
            logging.error(f"PyMuPDF库未安装，无法处理图片PDF")
            return False, None
        
        # 导入PyMuPDF用于图片提取
        import fitz  # PyMuPDF
        
        # 打开PDF文件
        pdf_document = fitz.open(pdf_path)
        total_pages = len(pdf_document)
        logging.info(f"PDF总页数: {total_pages}")
        
        all_ocr_text = ''
        
        # 逐页处理
        for page_num in range(total_pages):
            logging.info(f"OCR处理第 {page_num + 1}/{total_pages} 页")
            
            # 获取当前页面
            page = pdf_document.load_page(page_num)
            
            # 将页面转换为图片
            pix = page.get_pixmap(dpi=300)  # 高DPI确保识别质量
            
            # 将图片数据转换为PIL Image对象
            img = Image.open(io.BytesIO(pix.tobytes()))
            
            # 使用Tesseract进行OCR识别，支持中文
            ocr_text = pytesseract.image_to_string(img, lang='chi_sim+eng')
            
            # 添加页面分隔标记
            all_ocr_text += f"# 第 {page_num + 1} 页\n\n"
            all_ocr_text += ocr_text + '\n\n'
        
        # 关闭PDF文档
        pdf_document.close()
        
        # 清理OCR结果
        cleaned_text = clean_text(all_ocr_text)
        
        # 转换为Markdown格式
        markdown_content = f"# {pdf_path.stem}\n\n{cleaned_text}"
        
        # 保存Markdown文件
        md_file = output_dir / f"{pdf_path.stem}_content_ocr.md"
        with open(md_file, 'w', encoding='utf-8') as f:
            f.write(markdown_content)
        
        logging.info(f"OCR Markdown转换完成，结果已保存到: {md_file}")
        
        # 同时保存HTML版本
        html_content = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>{pdf_path.stem} - OCR结果</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 20px; }}
        h1 {{ color: #333; }}
        pre {{ white-space: pre-wrap; word-wrap: break-word; }}
        .page {{ margin-bottom: 40px; padding-bottom: 20px; border-bottom: 1px solid #ddd; }}
    </style>
</head>
<body>
    <h1>{pdf_path.stem}</h1>
    <pre>{cleaned_text}</pre>
</body>
</html>"""
        
        html_file = output_dir / f"{pdf_path.stem}_content_ocr.html"
        with open(html_file, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        logging.info(f"OCR HTML转换完成，结果已保存到: {html_file}")
        
        return True, md_file
        
    except Exception as e:
        logging.error(f"OCR处理 {pdf_path.name} 时出错: {e}")
        return False, None


def process_single_pdf(pdf_path: Path, output_dir: Path, model_name: str = "", use_vlm=True, fallback_to_simple=True):
    """处理单个PDF文件（自动选择最佳方法）"""
    
    # 首先尝试简单方法（对于文本PDF）
    if fallback_to_simple:
        logging.info(f"首先尝试简单方法: {pdf_path.name}")
        success, output_file = pdf_to_markdown_simple(pdf_path, output_dir)
        
        if success:
            # 简单方法成功，返回结果
            return success, output_file
        else:
            # 简单方法失败，可能是图片PDF
            logging.info(f"简单方法失败，可能是图片PDF，尝试OCR解析: {pdf_path.name}")
    
    # 尝试OCR解析（对于图片PDF）
    logging.info(f"尝试OCR解析: {pdf_path.name}")
    success, output_file = process_single_pdf_ocr(pdf_path, output_dir)
    if success:
        return success, output_file
    else:
        logging.warning(f"OCR解析失败: {pdf_path.name}")
    
    # 两种方法都失败
    logging.error(f"所有方法都失败: {pdf_path.name}")
    return False, None


def process_pdf_folder(input_folder: str, output_folder: str = "./output", model_name: str = "", force_simple=False):
    """处理指定文件夹中的所有PDF文件"""

    # 设置日志
    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

    # 检查输入文件夹
    input_path = Path(input_folder)
    if not input_path.exists():
        logging.error(f"输入文件夹不存在: {input_folder}")
        return

    # 创建输出文件夹
    output_path = Path(output_folder)
    output_path.mkdir(parents=True, exist_ok=True)

    # 检查是否使用OCR
    use_ocr = True
    if force_simple:
        use_ocr = False
        logging.info("强制使用简单方法，不使用OCR")
    else:
        # 检查tesseract是否可用
        if not os.path.exists(tesseract_cmd):
            logging.warning("Tesseract OCR不可用，将仅使用简单方法")
            use_ocr = False
        else:
            logging.info("OCR可用，将使用智能处理模式（文本PDF用简单方法，图片PDF用OCR）")

    # 查找所有PDF文件
    pdf_files = list(input_path.glob("*.pdf"))
    if not pdf_files:
        logging.warning(f"在 {input_folder} 中未找到PDF文件")
        return

    logging.info(f"找到 {len(pdf_files)} 个PDF文件")

    # 处理每个PDF文件
    success_count = 0
    failed_files = []
    text_pdf_count = 0
    image_pdf_count = 0

    for i, pdf_file in enumerate(pdf_files, 1):
        logging.info(f"\n=== 处理第 {i}/{len(pdf_files)} 个文件 ===")
        # 使用简化的参数调用
        success, output_file = process_single_pdf(pdf_file, output_path)

        if success:
            success_count += 1
            # 显示部分内容预览
            with open(output_file, 'r', encoding='utf-8') as f:
                content = f.read()
                print(f"\n--- {pdf_file.name} 转换结果预览 ---")
                print(content[:500] + "..." if len(content) > 500 else content)
                
                # 判断是文本PDF还是图片PDF
                if "_ocr" in str(output_file):
                    image_pdf_count += 1
                    print(f"（使用OCR处理的图片PDF）")
                else:
                    text_pdf_count += 1
                    print(f"（使用简单方法处理的文本PDF）")
        else:
            failed_files.append(pdf_file.name)

    # 输出处理结果统计
    logging.info(f"\n=== 处理完成 ===")
    logging.info(f"成功处理: {success_count}/{len(pdf_files)} 个文件")
    if text_pdf_count > 0:
        logging.info(f"文本PDF: {text_pdf_count} 个（使用简单方法）")
    if image_pdf_count > 0:
        logging.info(f"图片PDF: {image_pdf_count} 个（使用OCR方法）")
    if failed_files:
        logging.warning(f"失败文件: {', '.join(failed_files)}")

    if use_ocr and (image_pdf_count > 0 or success_count > 0):
        logging.info("本次使用了智能处理模式（文本PDF用简单方法，图片PDF用OCR）")
    else:
        logging.info("本次仅使用简单解析模式")


def main():
    """主函数"""
    # 设置输入文件夹
    input_folder = "./pdf"
    
    # 设置输出文件夹
    output_folder = "./output_final"
    
    # 是否强制使用简单方法（设为False以启用智能处理）
    # True: 仅使用简单方法（适合文本PDF）
    # False: 智能处理（文本PDF用简单方法，图片PDF用OCR）
    force_simple = False
    
    # 处理指定文件夹中的所有PDF
    process_pdf_folder(input_folder, output_folder, force_simple=force_simple)


if __name__ == "__main__":
    main()