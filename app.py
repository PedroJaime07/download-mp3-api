from flask import Flask, request, send_file, jsonify
from yt_dlp import YoutubeDL
from flask_cors import CORS
import os
import re

app = Flask(__name__)

# CORS (restrito em produção via FRONTEND_ORIGIN)
frontend_origin = os.environ.get("FRONTEND_ORIGIN")
if frontend_origin:
    CORS(
        app,
        resources={r"/*": {"origins": frontend_origin}},
        expose_headers=["Content-Disposition"],
    )
else:
    # Fallback para não quebrar execução sem variável.
    # Em produção, defina FRONTEND_ORIGIN com a URL do front (ex.: https://seu-front.up.railway.app)
    CORS(app, resources={r"/*": {"origins": "*"}}, expose_headers=["Content-Disposition"])

# Para deploy
if os.environ.get('RAILWAY_ENVIRONMENT'):
    DOWNLOADS_DIR = '/tmp/downloads_yt'
else:
    DESKTOP = os.path.join(os.path.expanduser("~"), "Desktop")
    DOWNLOADS_DIR = os.path.join(DESKTOP, "downloads_yt")

os.makedirs(DOWNLOADS_DIR, exist_ok=True)

def extract_video_id(url):
    patterns = [
        r'(?:v=|\/)([0-9A-Za-z_-]{11}).*',
        r'youtu\.be\/([0-9A-Za-z_-]{11})',
    ]
    
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)
    
    return None

@app.get("/health")
def health():
    return jsonify({"ok": True})

@app.route('/download', methods=['POST'])
def download():
    data = request.get_json(silent=True) or {}
    url = data.get('url')

    if not url:
        return jsonify({'error': 'URL não fornecida'}), 400

    video_id = extract_video_id(url)
    
    if not video_id:
        return jsonify({'error': 'URL inválida do YouTube'}), 400
    
    clean_url = f'https://www.youtube.com/watch?v={video_id}'

    ydl_opts = {
        'format': 'bestaudio/best',
        'outtmpl': os.path.join(DOWNLOADS_DIR, '%(title)s.%(ext)s'),
        'postprocessors': [{
            'key': 'FFmpegExtractAudio',
            'preferredcodec': 'mp3',
            'preferredquality': '192',
        }],
        'noplaylist': True,
    }

    try:
        with YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(clean_url, download=True)
            filename = ydl.prepare_filename(info)
            filename = os.path.splitext(filename)[0] + '.mp3'

        return send_file(
            filename,
            as_attachment=True,
            download_name=os.path.basename(filename),
            mimetype="audio/mpeg",
        )

    except Exception as e:
        error_msg = str(e).lower()

        if 'copyright' in error_msg:
            return jsonify({'error': 'Vídeo bloqueado por direitos autorais'}), 400
        elif 'unavailable' in error_msg:
            return jsonify({'error': 'Vídeo indisponível ou privado'}), 400
        else:
            return jsonify({'error': f'Erro ao baixar: {str(e)}'}), 400

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)