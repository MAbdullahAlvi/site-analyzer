import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
from collections import defaultdict
import time
import re
from datetime import datetime
import concurrent.futures
import threading

class SEOCrawler:
    def __init__(self, base_url, max_pages=50, max_depth=3):
        self.base_url = base_url
        self.base_domain = urlparse(base_url).netloc
        self.max_pages = max_pages
        self.max_depth = max_depth

        self.visited_urls = set()
        self.pages_data = []
        self.broken_links = []
        self.external_links = []
        self.all_links = []
        self.lock = threading.Lock()

        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (compatible; SEOCrawler/1.0)'
        })
        self.session.max_redirects = 5

    def crawl(self, progress_callback=None):
        queue = [(self.base_url, 0)]
        pages_crawled = 0

        while queue and pages_crawled < self.max_pages:
            url, depth = queue.pop(0)

            with self.lock:
                if url in self.visited_urls:
                    continue
                self.visited_urls.add(url)

            if depth > self.max_depth:
                continue

            if progress_callback:
                progress = min(95, int((pages_crawled / self.max_pages) * 100))
                progress_callback(progress, f'Crawling: {url[:60]}...' if len(url) > 60 else f'Crawling: {url}')

            page_data = self._crawl_page(url, depth)
            if page_data:
                self.pages_data.append(page_data)
                pages_crawled += 1

                # Add discovered internal links to queue
                for link in page_data.get('internal_links', []):
                    if link not in self.visited_urls:
                        queue.append((link, depth + 1))

        # Check external links in parallel
        if progress_callback:
            progress_callback(96, 'Checking external links...')
        self._check_external_links_parallel()

        if progress_callback:
            progress_callback(99, 'Generating report...')

    def _crawl_page(self, url, depth):
        try:
            start_time = time.time()
            response = self.session.get(url, timeout=10, allow_redirects=True)
            load_time = round(time.time() - start_time, 3)

            content_type = response.headers.get('Content-Type', '')
            if 'text/html' not in content_type:
                return None

            soup = BeautifulSoup(response.text, 'html.parser')

            # Extract SEO data
            title = self._get_title(soup)
            meta_desc = self._get_meta_description(soup)
            h1_tags = [h.get_text(strip=True) for h in soup.find_all('h1')]
            h2_tags = [h.get_text(strip=True) for h in soup.find_all('h2')]
            h3_tags = [h.get_text(strip=True) for h in soup.find_all('h3')]
            images = self._analyze_images(soup, url)
            canonical = self._get_canonical(soup)
            robots_meta = self._get_robots_meta(soup)
            og_tags = self._get_og_tags(soup)
            schema_markup = self._has_schema(soup)
            word_count = self._get_word_count(soup)
            internal_links, external_links_found = self._extract_links(soup, url)

            # Register external links
            for ext_link in external_links_found:
                with self.lock:
                    if ext_link not in [l['url'] for l in self.external_links]:
                        self.external_links.append({'url': ext_link, 'status': None, 'source': url})

            # SEO issues
            issues = self._detect_issues(
                title, meta_desc, h1_tags, images, word_count, canonical, robots_meta
            )

            # SEO score
            seo_score = self._calculate_seo_score(
                title, meta_desc, h1_tags, h2_tags, images, word_count,
                canonical, schema_markup, og_tags, issues
            )

            return {
                'url': url,
                'status_code': response.status_code,
                'load_time': load_time,
                'depth': depth,
                'title': title,
                'title_length': len(title) if title else 0,
                'meta_description': meta_desc,
                'meta_desc_length': len(meta_desc) if meta_desc else 0,
                'h1_tags': h1_tags,
                'h2_tags': h2_tags,
                'h3_tags': h3_tags,
                'images': images,
                'canonical': canonical,
                'robots_meta': robots_meta,
                'og_tags': og_tags,
                'schema_markup': schema_markup,
                'word_count': word_count,
                'internal_links': internal_links,
                'internal_links_count': len(internal_links),
                'external_links_count': len(external_links_found),
                'issues': issues,
                'seo_score': seo_score,
                'is_broken': False,
                'redirect_chain': [r.url for r in response.history] if response.history else []
            }

        except requests.exceptions.ConnectionError:
            return self._broken_page(url, 0, 'Connection Error')
        except requests.exceptions.Timeout:
            return self._broken_page(url, 0, 'Timeout')
        except requests.exceptions.TooManyRedirects:
            return self._broken_page(url, 0, 'Too Many Redirects')
        except Exception as e:
            return self._broken_page(url, 0, str(e))

    def _broken_page(self, url, status, error):
        page = {
            'url': url,
            'status_code': status,
            'error': error,
            'is_broken': True,
            'load_time': 0,
            'title': None,
            'meta_description': None,
            'h1_tags': [],
            'h2_tags': [],
            'h3_tags': [],
            'images': [],
            'word_count': 0,
            'internal_links': [],
            'internal_links_count': 0,
            'external_links_count': 0,
            'issues': ['Page is unreachable or broken'],
            'seo_score': 0,
            'og_tags': {},
            'schema_markup': False,
            'canonical': None,
            'robots_meta': None,
            'redirect_chain': []
        }
        self.broken_links.append({'url': url, 'error': error})
        return page

    def _get_title(self, soup):
        tag = soup.find('title')
        return tag.get_text(strip=True) if tag else None

    def _get_meta_description(self, soup):
        tag = soup.find('meta', attrs={'name': re.compile(r'^description$', re.I)})
        if tag:
            return tag.get('content', '').strip()
        return None

    def _get_canonical(self, soup):
        tag = soup.find('link', rel='canonical')
        return tag.get('href') if tag else None

    def _get_robots_meta(self, soup):
        tag = soup.find('meta', attrs={'name': re.compile(r'^robots$', re.I)})
        return tag.get('content') if tag else None

    def _get_og_tags(self, soup):
        og = {}
        for tag in soup.find_all('meta', property=re.compile(r'^og:')):
            og[tag.get('property')] = tag.get('content')
        return og

    def _has_schema(self, soup):
        return bool(soup.find('script', type='application/ld+json'))

    def _get_word_count(self, soup):
        for tag in soup(['script', 'style', 'nav', 'header', 'footer']):
            tag.decompose()
        text = soup.get_text(separator=' ')
        words = re.findall(r'\b\w+\b', text)
        return len(words)

    def _analyze_images(self, soup, base_url):
        images = []
        for img in soup.find_all('img'):
            src = img.get('src', '')
            alt = img.get('alt', '')
            if src:
                full_src = urljoin(base_url, src)
                images.append({
                    'src': full_src,
                    'alt': alt,
                    'has_alt': bool(alt.strip()),
                    'width': img.get('width'),
                    'height': img.get('height')
                })
        return images

    def _extract_links(self, soup, base_url):
        internal = []
        external = []
        base_domain = self.base_domain

        for a_tag in soup.find_all('a', href=True):
            href = a_tag.get('href', '').strip()
            if not href or href.startswith(('#', 'mailto:', 'tel:', 'javascript:')):
                continue

            full_url = urljoin(base_url, href)
            parsed = urlparse(full_url)

            if not parsed.scheme in ('http', 'https'):
                continue

            # Normalize
            clean_url = parsed._replace(fragment='').geturl()

            if parsed.netloc == base_domain or parsed.netloc.endswith('.' + base_domain):
                if clean_url not in internal:
                    internal.append(clean_url)
            else:
                if clean_url not in external:
                    external.append(clean_url)

        return internal, external

    def _detect_issues(self, title, meta_desc, h1_tags, images, word_count, canonical, robots_meta):
        issues = []
        if not title:
            issues.append('Missing title tag')
        elif len(title) < 30:
            issues.append(f'Title too short ({len(title)} chars, recommended 30-60)')
        elif len(title) > 60:
            issues.append(f'Title too long ({len(title)} chars, recommended 30-60)')

        if not meta_desc:
            issues.append('Missing meta description')
        elif len(meta_desc) < 70:
            issues.append(f'Meta description too short ({len(meta_desc)} chars, recommended 70-160)')
        elif len(meta_desc) > 160:
            issues.append(f'Meta description too long ({len(meta_desc)} chars, recommended 70-160)')

        if not h1_tags:
            issues.append('Missing H1 tag')
        elif len(h1_tags) > 1:
            issues.append(f'Multiple H1 tags found ({len(h1_tags)})')

        imgs_without_alt = [img for img in images if not img['has_alt']]
        if imgs_without_alt:
            issues.append(f'{len(imgs_without_alt)} image(s) missing alt text')

        if word_count < 300:
            issues.append(f'Low word count ({word_count} words, recommended 300+)')

        if not canonical:
            issues.append('Missing canonical tag')

        if robots_meta and 'noindex' in robots_meta.lower():
            issues.append('Page is set to noindex')

        return issues

    def _calculate_seo_score(self, title, meta_desc, h1_tags, h2_tags, images, word_count, canonical, schema, og_tags, issues):
        score = 100
        deductions = {
            'Missing title tag': 15,
            'Missing meta description': 10,
            'Missing H1 tag': 10,
            'Missing canonical tag': 5,
        }
        for issue in issues:
            for key, val in deductions.items():
                if key in issue:
                    score -= val
                    break
            else:
                score -= 3

        if schema:
            score += 5
        if og_tags.get('og:title'):
            score += 3
        if h2_tags:
            score += 2

        return max(0, min(100, score))

    def _check_external_links_parallel(self):
        def check_link(link_data):
            try:
                resp = self.session.head(link_data['url'], timeout=8, allow_redirects=True)
                link_data['status'] = resp.status_code
                link_data['is_broken'] = resp.status_code >= 400
            except:
                link_data['status'] = 0
                link_data['is_broken'] = True
            return link_data

        with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
            futures = {executor.submit(check_link, link): link for link in self.external_links[:100]}
            for future in concurrent.futures.as_completed(futures):
                try:
                    result = future.result()
                    idx = next(i for i, l in enumerate(self.external_links) if l['url'] == result['url'])
                    self.external_links[idx] = result
                except:
                    pass

    def get_report(self):
        working_pages = [p for p in self.pages_data if not p.get('is_broken')]
        broken_pages = [p for p in self.pages_data if p.get('is_broken')]

        # Link stats
        working_ext = [l for l in self.external_links if not l.get('is_broken')]
        broken_ext = [l for l in self.external_links if l.get('is_broken')]

        # SEO averages
        scores = [p['seo_score'] for p in working_pages]
        avg_score = round(sum(scores) / len(scores), 1) if scores else 0

        load_times = [p['load_time'] for p in working_pages if p['load_time'] > 0]
        avg_load = round(sum(load_times) / len(load_times), 3) if load_times else 0

        # Issue aggregation
        all_issues = defaultdict(list)
        for page in working_pages:
            for issue in page.get('issues', []):
                all_issues[issue].append(page['url'])

        # Pages missing key SEO elements
        pages_no_title = [p for p in working_pages if not p.get('title')]
        pages_no_meta = [p for p in working_pages if not p.get('meta_description')]
        pages_no_h1 = [p for p in working_pages if not p.get('h1_tags')]
        pages_no_canonical = [p for p in working_pages if not p.get('canonical')]

        # Score distribution
        score_dist = {
            'excellent': len([s for s in scores if s >= 80]),
            'good': len([s for s in scores if 60 <= s < 80]),
            'fair': len([s for s in scores if 40 <= s < 60]),
            'poor': len([s for s in scores if s < 40])
        }

        # Top issues
        top_issues = sorted(all_issues.items(), key=lambda x: len(x[1]), reverse=True)[:10]

        # Performance groups
        fast_pages = [p for p in working_pages if p['load_time'] < 1]
        slow_pages = [p for p in working_pages if p['load_time'] >= 3]

        return {
            'meta': {
                'base_url': self.base_url,
                'crawl_date': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'total_pages_crawled': len(self.pages_data),
                'max_pages': self.max_pages,
                'max_depth': self.max_depth
            },
            'summary': {
                'total_pages': len(self.pages_data),
                'working_pages': len(working_pages),
                'broken_pages': len(broken_pages),
                'total_internal_links': sum(p.get('internal_links_count', 0) for p in self.pages_data),
                'total_external_links': len(self.external_links),
                'working_external_links': len(working_ext),
                'broken_external_links': len(broken_ext),
                'avg_seo_score': avg_score,
                'avg_load_time': avg_load,
                'pages_with_schema': len([p for p in working_pages if p.get('schema_markup')]),
                'pages_with_og': len([p for p in working_pages if p.get('og_tags')]),
            },
            'seo_health': {
                'pages_no_title': len(pages_no_title),
                'pages_no_meta': len(pages_no_meta),
                'pages_no_h1': len(pages_no_h1),
                'pages_no_canonical': len(pages_no_canonical),
                'score_distribution': score_dist,
                'top_issues': [{'issue': k, 'count': len(v), 'urls': v[:5]} for k, v in top_issues]
            },
            'performance': {
                'avg_load_time': avg_load,
                'fast_pages': len(fast_pages),
                'slow_pages': len(slow_pages),
                'slowest_pages': sorted(working_pages, key=lambda x: x['load_time'], reverse=True)[:10]
            },
            'pages': working_pages,
            'broken_pages': broken_pages,
            'external_links': self.external_links,
            'broken_external_links': broken_ext
        }
