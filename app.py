from flask import Flask, render_template, request, redirect, url_for, jsonify
from werkzeug.utils import secure_filename
import os
from pathlib import Path
import logging
from improved_pdf_converter_final import process_single_pdf

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = './temp_uploads'
app.config['OUTPUT_FOLDER'] = './output'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024 * 1024  # 16GB

# 确保文件夹存在
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(app.config['OUTPUT_FOLDER'], exist_ok=True)

ALLOWED_EXTENSIONS = {'pdf'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/convert', methods=['POST'])
def convert():
    try:
        # 检查是否有文件上传
        if 'files' not in request.files and 'directory' not in request.files:
            return jsonify({'error': 'No files or directory selected'}), 400
        
        files_to_process = []
        
        # 处理单文件或多文件上传
        if 'files' in request.files:
            files = request.files.getlist('files')
            for file in files:
                if file and allowed_file(file.filename):
                    filename = secure_filename(file.filename)
                    filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                    file.save(filepath)
                    files_to_process.append(filepath)
        
        # 处理目录上传
        if 'directory' in request.files:
            directory = request.files['directory']
            # HTML5 directory upload returns a file list
            if hasattr(directory, 'filename') and directory.filename:
                # 保存目录下的所有文件
                import zipfile
                import tempfile
                
                with tempfile.NamedTemporaryFile(delete=False, suffix='.zip') as tmp:
                    tmp.write(directory.read())
                    tmp_path = tmp.name
                
                # 解压并获取所有PDF文件
                with zipfile.ZipFile(tmp_path, 'r') as zip_ref:
                    for member in zip_ref.namelist():
                        if member.lower().endswith('.pdf'):
                            # 提取文件名
                            filename = os.path.basename(member)
                            filepath = os.path.join(app.config['UPLOAD_FOLDER'], secure_filename(filename))
                            # 检查是否已存在同名文件
                            counter = 1
                            while os.path.exists(filepath):
                                name, ext = os.path.splitext(filename)
                                filepath = os.path.join(app.config['UPLOAD_FOLDER'], f"{secure_filename(name)}_copy{counter}{ext}")
                                counter += 1
                            # 提取文件
                            with open(filepath, 'wb') as f:
                                f.write(zip_ref.read(member))
                            files_to_process.append(filepath)
                
                # 删除临时zip文件
                os.unlink(tmp_path)
        
        if not files_to_process:
            return jsonify({'error': 'No valid PDF files found'}), 400
        
        # 开始转换
        results = []
        for filepath in files_to_process:
            try:
                pdf_path = Path(filepath)
                output_dir = Path(app.config['OUTPUT_FOLDER'])
                success, output_file = process_single_pdf(pdf_path, output_dir)
                
                results.append({
                    'filename': pdf_path.name,
                    'success': success,
                    'output_file': str(output_file) if success else None
                })
                
                # 删除临时文件
                os.remove(filepath)
            except Exception as e:
                logging.error(f"Error processing {filepath}: {e}")
                results.append({
                    'filename': os.path.basename(filepath),
                    'success': False,
                    'error': str(e)
                })
                # 删除临时文件
                try:
                    os.remove(filepath)
                except:
                    pass
        
        return jsonify({
            'success': True,
            'results': results,
            'total': len(results),
            'success_count': sum(1 for r in results if r['success']),
            'output_folder': app.config['OUTPUT_FOLDER']
        })
    except Exception as e:
        logging.error(f"Conversion error: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/get_output_files')
def get_output_files():
    try:
        output_dir = Path(app.config['OUTPUT_FOLDER'])
        files = []
        for file in output_dir.glob('*'):
            if file.is_file():
                files.append({
                    'name': file.name,
                    'size': file.stat().st_size,
                    'modified': file.stat().st_mtime
                })
        
        # 按修改时间倒序排列
        files.sort(key=lambda x: x['modified'], reverse=True)
        
        return jsonify({'files': files})
    except Exception as e:
        logging.error(f"Error getting output files: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/download/<filename>')
def download(filename):
    from flask import send_from_directory
    try:
        return send_from_directory(app.config['OUTPUT_FOLDER'], filename, as_attachment=True)
    except Exception as e:
        logging.error(f"Error downloading {filename}: {e}")
        return jsonify({'error': str(e)}), 404

@app.route('/delete_output/<filename>')
def delete_output(filename):
    try:
        filepath = os.path.join(app.config['OUTPUT_FOLDER'], filename)
        if os.path.exists(filepath):
            os.remove(filepath)
            return jsonify({'success': True})
        else:
            return jsonify({'error': 'File not found'}), 404
    except Exception as e:
        logging.error(f"Error deleting {filename}: {e}")
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
