import csv
import sys
from pathlib import Path
from datetime import date
from html import escape
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import parse_qs, urlsplit, urlencode

file = Path(__file__).with_name('2602858_Data.csv')
fields = ['request_id', 'student_name', 'student_id', 'title',
          'description', 'category', 'date', 'status']
statuses = ['Pending', 'In Progress', 'Resolved']
categories = ['Academic', 'Timetable', 'Classroom / Office Location',
              'Electrical Engineering', 'IT Support', 'Administration', 'Other']

def load():
    if not file.exists():
        return []
    with file.open(newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))

def save(records):
    with file.open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(records)

def submit(records, data):
    if not all(data.get(k, '').strip() for k in fields[1:5]):
        return 'All request fields are required.'
    if data.get('category') not in categories:
        return 'Invalid category.'
    highest = max((int(r['request_id'][4:]) for r in records), default=0)
    r = {k: data[k].strip() for k in fields[1:6]}
    r.update(request_id=f'REQ-{highest+1:03d}', status='Pending',
             date=date.today().strftime('%d-%m-%Y'))
    records.append(r)
    save(records)
    return 'Registered: ' + r['request_id']

def update(records, request_id, status):
    if status not in statuses:
        return 'Invalid status.'
    for r in records:
        if r['request_id'] == request_id.upper():
            r['status'] = status
            save(records)
            return 'Updated: ' + r['request_id']
    return 'Request ID not found.'

def search(records, query='', category='', status=''):
    return [r for r in records if query.lower() in r['request_id'].lower()
            and (not category or r['category'] == category)
            and (not status or r['status'] == status)]

def summary(records, key, choices):
    return {v: sum(r[key] == v for r in records) for v in choices}

def options(values, selected=''):
    return ''.join(f'<option {"selected" if v == selected else ""}>'
                   f'{escape(v)}</option>' for v in values)

STYLE = '''<style>
*{box-sizing:border-box}body{margin:0;background:#f4f6f9;color:#182c43;
font:15px Arial,sans-serif}header{background:#173451;color:white;padding:22px 5%}
header p{margin:5px 0;color:#cbd9e7}h1{margin:0;font-size:28px}h2{font-size:19px}
main{max-width:1150px;margin:auto;padding:20px}.stats,.grid{display:grid;gap:14px}
.stats{grid-template-columns:repeat(4,1fr);margin-bottom:14px}
.grid{grid-template-columns:1fr 1.65fr}section,.stat{background:white;
border:1px solid #dce3eb;border-radius:10px;padding:16px;margin-bottom:14px}
.stat b{display:block;font-size:26px;margin-top:7px}label{display:block;margin:9px 0}
input,select,textarea,button{font:inherit;border:1px solid #becbd8;border-radius:5px;
padding:9px;width:100%;margin-top:4px}button{background:#176b79;color:white;
border:0;cursor:pointer}textarea{min-height:70px}.filters{display:flex;gap:6px}
.filters>*{min-width:0}.record{border-top:1px solid #dce3eb;padding:12px 0}
.record p{margin:6px 0;overflow-wrap:anywhere}.record form{display:flex;gap:8px}
small{color:#536779}.notice{padding:12px;background:#e0f2ed;border-radius:6px}
@media(max-width:720px){.grid{grid-template-columns:1fr}.stats{
grid-template-columns:1fr 1fr}.filters{flex-wrap:wrap}}
</style>'''

def page(records, q):
    get = lambda k: q.get(k, '')
    counts = summary(records, 'status', statuses)
    cards = ''.join(f'<div class="stat">{k}<b>{v}</b></div>'
                    for k, v in {'Total': len(records), **counts}.items())
    rows = ''
    for r in search(records, get('id'), get('category'), get('status')):
        a = {k: escape(v) for k, v in r.items()}
        rows += f'''<article class="record"><b>{a['request_id']} | {a['title']}</b>
        <p>{a['description']}</p><small>{a['student_name']} ({a['student_id']}) |
        {a['category']} | {a['date']}</small><form method="post" action="/update">
        <input type="hidden" name="id" value="{a['request_id']}">
        <select name="status" aria-label="Status">{options(statuses,r['status'])}</select>
        <button>Update status</button></form></article>'''
    breakdown = ''.join(f'<p>{escape(k)}: <b>{v}</b></p>' for k,v in
                        summary(records, 'category', categories).items())
    message = f'<p class="notice">{escape(get("message"))}</p>' if get('message') else ''
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8">
    <meta name="viewport" content="width=device-width,initial-scale=1">
    <title>Student Helpdesk Tracker</title>{STYLE}</head><body><header>
    <h1>Student Helpdesk Tracker</h1><p>Air University | ICT Lab | T11</p>
    </header><main>{message}<div class="stats">{cards}</div><div class="grid">
    <div><section><h2>Submit request</h2><form method="post" action="/submit">
    <label>Student name<input name="student_name" required></label>
    <label>Student ID<input name="student_id" required></label>
    <label>Title<input name="title" required></label>
    <label>Description<textarea name="description" required></textarea></label>
    <label>Category<select name="category">{options(categories)}</select></label>
    <button>Register request</button></form></section>
    <section><h2>Requests by category</h2>{breakdown}</section></div>
    <section><h2>View and filter requests</h2><form class="filters" method="get">
    <input name="id" placeholder="Request ID" aria-label="Request ID"
    value="{escape(get('id'))}"><select name="category" aria-label="Category">
    <option value="">All categories</option>{options(categories,get('category'))}</select>
    <select name="status" aria-label="Status"><option value="">All statuses</option>
    {options(statuses,get('status'))}</select><button>Filter</button></form>
    <p><a href="/">Clear filters</a></p>{rows or '<p>No requests found.</p>'}
    </section></div><small>Local prototype | Use fictional student data only.</small>
    </main></body></html>'''

class Web(BaseHTTPRequestHandler):
    def do_GET(self):
        url = urlsplit(self.path)
        if url.path != '/':
            self.send_error(404)
            return
        q = {k: v[0] for k,v in parse_qs(url.query).items()}
        body = page(load(), q).encode('utf-8')
        self.send_response(200)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if self.path not in ['/submit', '/update']:
            self.send_error(404)
            return
        n = int(self.headers.get('Content-Length', '0'))
        if not 0 < n <= 65536:
            self.send_error(400)
            return
        data = {k: v[0] for k,v in parse_qs(self.rfile.read(n).decode()).items()}
        records = load()
        if self.path == '/submit':
            message = submit(records, data)
        else:
            message = update(records, data.get('id',''), data.get('status',''))
        self.send_response(303)
        self.send_header('Location', '/?' + urlencode({'message': message}))
        self.end_headers()

def choose(values):
    for i,v in enumerate(values,1):
        print(i,v)
    while True:
        n = input('Choice: ')
        if n.isdigit() and 1 <= int(n) <= len(values):
            return values[int(n)-1]
        print('Invalid choice.')

def cli():
    while True:
        records = load()
        action = choose(['Submit', 'View', 'Search', 'Update', 'Summary', 'Exit'])
        if action == 'Exit':
            break
        if action == 'Submit':
            data = {k: input(k + ': ') for k in fields[1:5]}
            data['category'] = choose(categories)
            print(submit(records, data))
        elif action in ['View','Search']:
            if action == 'Search':
                key = choose(['ID','Category','Status'])
                records = search(records, input('ID: ') if key == 'ID' else '',
                                 choose(categories) if key == 'Category' else '',
                                 choose(statuses) if key == 'Status' else '')
            for r in records:
                print('\n' + '\n'.join(f'{k}: {v}' for k,v in r.items()))
            if not records:
                print('No requests found.')
        elif action == 'Update':
            print(update(records, input('ID: '), choose(statuses)))
        else:
            print('Total:', len(records), summary(records,'status',statuses))
            print(summary(records,'category',categories))

if __name__ == '__main__':
    if '--cli' in sys.argv:
        cli()
    else:
        import webbrowser
        from threading import Timer
        try:
            server = HTTPServer(('127.0.0.1', 8000), Web)
        except OSError:
            server = HTTPServer(('127.0.0.1', 0), Web)
        address = f'http://127.0.0.1:{server.server_port}/'
        print(f'Website running: {address}', flush=True)
        print('Keep this terminal open. Ctrl+C to stop.', flush=True)
        Timer(0.5, webbrowser.open, args=(address,)).start()
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print('Server stopped.')
        finally:
            server.server_close()
