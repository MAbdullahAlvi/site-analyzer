from flask import Flask, render_template, request, jsonify, send_file
import threading
import uuid
import os
from crawler import SEOCrawler
from report_generator import generate_pdf_report
import json

app = Flask(__name__)

# Store crawl jobs in memory
crawl_jobs = {}

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/crawl/start', methods=['POST'])
def start_crawl():
    data = request.get_json()
    url = data.get('url', '').strip()
    max_pages = int(data.get('max_pages', 50))
    max_depth = int(data.get('max_depth', 3))

    if not url:
        return jsonify({'error': 'URL is required'}), 400

    if not url.startswith(('http://', 'https://')):
        url = 'https://' + url

    job_id = str(uuid.uuid4())
    crawl_jobs[job_id] = {
        'status': 'running',
        'progress': 0,
        'message': 'Starting crawl...',
        'result': None,
        'error': None
    }

    def run_crawl():
        try:
            crawler = SEOCrawler(url, max_pages=max_pages, max_depth=max_depth)
            crawler.crawl(progress_callback=lambda p, m: update_progress(job_id, p, m))
            result = crawler.get_report()
            crawl_jobs[job_id]['result'] = result
            crawl_jobs[job_id]['status'] = 'completed'
            crawl_jobs[job_id]['progress'] = 100
            crawl_jobs[job_id]['message'] = 'Crawl completed!'
        except Exception as e:
            crawl_jobs[job_id]['status'] = 'error'
            crawl_jobs[job_id]['error'] = str(e)

    thread = threading.Thread(target=run_crawl)
    thread.daemon = True
    thread.start()

    return jsonify({'job_id': job_id})

def update_progress(job_id, progress, message):
    if job_id in crawl_jobs:
        crawl_jobs[job_id]['progress'] = progress
        crawl_jobs[job_id]['message'] = message

@app.route('/api/crawl/status/<job_id>')
def crawl_status(job_id):
    if job_id not in crawl_jobs:
        return jsonify({'error': 'Job not found'}), 404
    job = crawl_jobs[job_id]
    response = {
        'status': job['status'],
        'progress': job['progress'],
        'message': job['message'],
        'error': job['error']
    }
    if job['status'] == 'completed':
        response['result'] = job['result']
    return jsonify(response)

@app.route('/api/crawl/report/<job_id>/pdf')
def download_pdf(job_id):
    if job_id not in crawl_jobs:
        return jsonify({'error': 'Job not found'}), 404
    job = crawl_jobs[job_id]
    if job['status'] != 'completed':
        return jsonify({'error': 'Crawl not completed'}), 400

    pdf_path = generate_pdf_report(job['result'], job_id)
    return send_file(pdf_path, as_attachment=True, download_name='seo_report.pdf')

@app.route('/api/crawl/report/<job_id>/json')
def download_json(job_id):
    if job_id not in crawl_jobs:
        return jsonify({'error': 'Job not found'}), 404
    job = crawl_jobs[job_id]
    if job['status'] != 'completed':
        return jsonify({'error': 'Crawl not completed'}), 400

    result_json = json.dumps(job['result'], indent=2)
    tmp_path = f'/tmp/{job_id}_report.json'
    with open(tmp_path, 'w') as f:
        f.write(result_json)
    return send_file(tmp_path, as_attachment=True, download_name='seo_report.json')

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
