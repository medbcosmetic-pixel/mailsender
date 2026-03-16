import smtplib, json, base64, os
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
from http.server import HTTPServer, SimpleHTTPRequestHandler
from urllib.parse import urlparse

PORT = int(os.environ.get('PORT', 8025))

class Handler(SimpleHTTPRequestHandler):
    def do_OPTIONS(self):
        self.send_response(200)
        self._cors()
        self.end_headers()

    def do_GET(self):
        # index.html 서빙
        if self.path == '/' or self.path == '':
            self.path = '/index.html'
        return SimpleHTTPRequestHandler.do_GET(self)

    def do_POST(self):
        if self.path != '/send':
            self.send_response(404); self.end_headers(); return
        try:
            data = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
            msg = MIMEMultipart('mixed')
            from_name = data.get('from_name', '')
            from_email = data['from_email']
            msg['From'] = f"{from_name} <{from_email}>" if from_name else from_email
            msg['To'] = data['to_email']
            msg['Subject'] = data['subject']
            msg.attach(MIMEText(data['html_body'], 'html', 'utf-8'))
            for a in data.get('attachments', []):
                part = MIMEBase('application', 'octet-stream')
                part.set_payload(base64.b64decode(a['data']))
                encoders.encode_base64(part)
                part.add_header('Content-Disposition', f"attachment; filename={a['name']}")
                msg.attach(part)
            with smtplib.SMTP('smtp.gmail.com', 587) as s:
                s.starttls()
                s.login(from_email, data['app_password'])
                s.send_message(msg)
            self.send_response(200)
            self._cors()
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(b'{"ok":true}')
        except Exception as e:
            self.send_response(500)
            self._cors()
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({"error": str(e)}).encode())

    def _cors(self):
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.send_header('Access-Control-Allow-Methods', 'POST, GET, OPTIONS')

    def log_message(self, *a): pass

print(f"서버 실행 중: http://localhost:{PORT}")
HTTPServer(('0.0.0.0', PORT), Handler).serve_forever()
