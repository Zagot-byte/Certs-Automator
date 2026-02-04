from flask import Flask, render_template, request, send_file, jsonify
from PIL import Image, ImageDraw, ImageFont
import io
import base64
import os
import csv
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size
app.config['UPLOAD_FOLDER'] = 'uploads'

# Create uploads folder if it doesn't exist
os.makedirs('uploads', exist_ok=True)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/parse-csv', methods=['POST'])
def parse_csv():
    """Parse CSV file and return participant data"""
    try:
        if 'csvFile' not in request.files:
            return jsonify({'success': False, 'error': 'No file uploaded'}), 400
        
        file = request.files['csvFile']
        
        if file.filename == '':
            return jsonify({'success': False, 'error': 'No file selected'}), 400
        
        # Read CSV file
        stream = io.StringIO(file.stream.read().decode("UTF8"), newline=None)
        csv_reader = csv.reader(stream)
        
        participants = []
        headers = next(csv_reader, None)  # Skip header row if exists
        
        for row in csv_reader:
            if len(row) >= 2 and row[0].strip():  # Ensure we have at least name and department
                participants.append({
                    'name': row[0].strip(),
                    'department': row[1].strip() if len(row) > 1 else ''
                })
        
        return jsonify({
            'success': True,
            'participants': participants,
            'count': len(participants)
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 400

@app.route('/generate', methods=['POST'])
def generate_certificate():
    try:
        # Get form data
        data = request.json
        template_data = data.get('template')
        name = data.get('name')
        department = data.get('department')
        
        # Text settings
        name_x = int(data.get('nameX', 420))
        name_y = int(data.get('nameY', 270))
        name_size = int(data.get('nameFontSize', 38))
        name_color = data.get('nameColor', '#000000')
        name_font_family = data.get('nameFont', 'arial.ttf')
        
        dept_x = int(data.get('deptX', 76))
        dept_y = int(data.get('deptY', 303))
        dept_size = int(data.get('deptFontSize', 32))
        dept_color = data.get('deptColor', '#000000')
        dept_font_family = data.get('deptFont', 'arial.ttf')
        
        # Decode base64 template image
        template_data = template_data.split(',')[1]
        template_bytes = base64.b64decode(template_data)
        template_image = Image.open(io.BytesIO(template_bytes))
        
        # Create a copy to draw on
        certificate = template_image.copy()
        draw = ImageDraw.Draw(certificate)
        
        # Convert hex color to RGB
        def hex_to_rgb(hex_color):
            hex_color = hex_color.lstrip('#')
            return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))
        
        # Font mapping for Linux system fonts
        font_map = {
            'arial.ttf': '/usr/share/fonts/noto/NotoSans-Regular.ttf',
            'georgia.ttf': '/usr/share/fonts/noto/NotoSerif-Regular.ttf',
            'times.ttf': '/usr/share/fonts/noto/NotoSerif-Regular.ttf',
        }
        
        # Load fonts (try to use system fonts, fallback to default with size)
        def load_font(font_family, size):
            font_path = font_map.get(font_family, font_family)
            try:
                return ImageFont.truetype(font_path, size)
            except:
                try:
                    return ImageFont.truetype('/usr/share/fonts/noto/NotoSans-Regular.ttf', size)
                except:
                    return ImageFont.load_default(size=size)
        
        name_font = load_font(name_font_family, name_size)
        dept_font = load_font(dept_font_family, dept_size)
        
        # Draw name
        draw.text((name_x, name_y), name, fill=hex_to_rgb(name_color), font=name_font)
        
        # Draw department
        draw.text((dept_x, dept_y), department, fill=hex_to_rgb(dept_color), font=dept_font)
        
        # Save to bytes
        img_io = io.BytesIO()
        certificate.save(img_io, 'PNG')
        img_io.seek(0)
        
        # Convert to base64 to send back
        img_base64 = base64.b64encode(img_io.getvalue()).decode()
        
        return jsonify({
            'success': True,
            'image': f'data:image/png;base64,{img_base64}'
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 400

@app.route('/generate-batch', methods=['POST'])
def generate_batch():
    try:
        data = request.json
        template_data = data.get('template')
        participants = data.get('participants', [])
        settings = data.get('settings', {})
        
        # Decode template
        template_data = template_data.split(',')[1]
        template_bytes = base64.b64decode(template_data)
        template_image = Image.open(io.BytesIO(template_bytes))
        
        certificates = []
        
        for participant in participants:
            # Create certificate for each participant
            certificate = template_image.copy()
            draw = ImageDraw.Draw(certificate)
            
            # Get settings
            name_x = int(settings.get('nameX', 420))
            name_y = int(settings.get('nameY', 270))
            name_size = int(settings.get('nameFontSize', 38))
            name_color = settings.get('nameColor', '#000000')
            
            dept_x = int(settings.get('deptX', 76))
            dept_y = int(settings.get('deptY', 303))
            dept_size = int(settings.get('deptFontSize', 32))
            dept_color = settings.get('deptColor', '#000000')
            
            # Convert hex to RGB
            def hex_to_rgb(hex_color):
                hex_color = hex_color.lstrip('#')
                return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))
            
            # Font mapping for Linux system fonts
            font_map = {
                'arial.ttf': '/usr/share/fonts/noto/NotoSans-Regular.ttf',
                'georgia.ttf': '/usr/share/fonts/noto/NotoSerif-Regular.ttf',
                'times.ttf': '/usr/share/fonts/noto/NotoSerif-Regular.ttf',
            }
            
            # Load fonts
            def load_font(font_family, size):
                font_path = font_map.get(font_family, font_family)
                try:
                    return ImageFont.truetype(font_path, size)
                except:
                    try:
                        return ImageFont.truetype('/usr/share/fonts/noto/NotoSans-Regular.ttf', size)
                    except:
                        return ImageFont.load_default(size=size)
            
            name_font = load_font('arial.ttf', name_size)
            dept_font = load_font('arial.ttf', dept_size)
            
            # Draw text
            draw.text((name_x, name_y), participant['name'], 
                     fill=hex_to_rgb(name_color), font=name_font)
            draw.text((dept_x, dept_y), participant['department'], 
                     fill=hex_to_rgb(dept_color), font=dept_font)
            
            # Convert to base64
            img_io = io.BytesIO()
            certificate.save(img_io, 'PNG')
            img_io.seek(0)
            img_base64 = base64.b64encode(img_io.getvalue()).decode()
            
            certificates.append({
                'name': participant['name'],
                'image': f'data:image/png;base64,{img_base64}'
            })
        
        return jsonify({
            'success': True,
            'certificates': certificates
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 400

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
