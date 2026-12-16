"""Run the project locally with python app.py. Binds to localhost only."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from audit import Router, FIELDS, FORMULAS, calculate

router = Router()
page = Path(__file__).with_name('index.html').read_bytes()

class Handler(BaseHTTPRequestHandler):
    def send_payload(self, data, mime='application/json'):
        self.send_response(200)
        self.send_header('Content-Type',mime+'; charset=utf-8')
        self.send_header('Content-Length',str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path=='/':
            self.send_payload(page,'text/html')
        else:
            self.send_error(404)

    def do_POST(self):
        if self.path!='/audit' or self.headers.get_content_type()!='application/json':
            return self.send_error(400)
        try:
            size = int(self.headers.get('Content-Length','0'))
            if not 0<size<20000:
                raise ValueError('Request size out of bounds.')
            case = json.loads(self.rfile.read(size))
            label,score = router.predict(case['question'])
            chosen = case.get('override') or label
            response = dict(suggestion=label,score=round(score,4),fields=FIELDS,formulas=FORMULAS)
            if chosen and 'values' in case and (score>=.5 or case.get('override')):
                response['audit'] = calculate(chosen,case['values'],case.get('claim'))
        except (ValueError,KeyError,TypeError,AttributeError) as error:
            response = {'error':str(error)}
        self.send_payload(json.dumps(response).encode())

if __name__=='__main__':
    print('Open http://127.0.0.1:8864',flush=True)
    ThreadingHTTPServer(('127.0.0.1',8864),Handler).serve_forever()
