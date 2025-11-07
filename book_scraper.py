import requests
from bs4 import BeautifulSoup
import pandas as pd
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
import threading
import os

URL_BASE = 'https://books.toscrape.com/'
HEADERS = {'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'}
STAR_MAP = {'One': '1', 'Two': '2', 'Three': '3', 'Four': '4', 'Five': '5'}

# Thread-safe storage
all_book_data = []
image_links = []
data_lock = threading.Lock()

#This is my Performance settings
MAX_WORKERS = 50
TIMEOUT = 2

print("Starting optimized scraper...")
start_time = time.time()


def create_session():
    session = requests.Session()

    # Aggressive retry for fast processing
    retry_strategy = Retry(
        total=2,
        backoff_factor=0.05,  # Shorter backoff
        status_forcelist=[500, 502, 503, 504]
    )

    # Higher connection pool
    adapter = HTTPAdapter(
        pool_connections=15,
        pool_maxsize=30,
        max_retries=retry_strategy
    )

    session.mount("http://", adapter)
    session.mount("https://", adapter)
    session.headers.update(HEADERS)
    return session

def get_total_pages():
    """Get total pages quickly"""
    try:
        with create_session() as session:
            response = session.get(URL_BASE, timeout=TIMEOUT)
            soup = BeautifulSoup(response.content, 'html.parser')
            pager = soup.find('li', class_='current')
            return int(pager.text.split()[-1]) if pager else 50
    except:
        return 50

def extract_book_data_fast(book_url, session):
    """extraction optimized"""
    try:
        response = session.get(book_url, timeout=TIMEOUT)
        soup = BeautifulSoup(response.content, 'html.parser')

        # Fast extraction with minimal queries
        product_main = soup.find('div', class_='product_main')
        if not product_main:
            return None

        # Get all required elements in one pass
        h1 = product_main.find('h1')
        price_p = product_main.find('p', class_='price_color')
        star_p = product_main.find('p', class_='star-rating')
        breadcrumb = soup.find('ul', class_='breadcrumb')
        table = soup.find('table', class_='table-striped')
        img_div = soup.find('div', class_='thumbnail')

        # Extract data
        name = h1.text.strip() if h1 else 'N/A'
        price = price_p.text.strip() if price_p else 'N/A'
        stars = STAR_MAP.get(star_p['class'][1], '0') if star_p and len(star_p.get('class', [])) > 1 else '0'

        # Category
        category = 'N/A'
        if breadcrumb:
            li_items = breadcrumb.find_all('li')
            if len(li_items) > 2 and li_items[2].a:
                category = li_items[2].a.text.strip()

        # Table data
        upc, availability, in_stock = 'N/A', 'N/A', '0'
        if table:
            rows = table.find_all('tr')
            for row in rows:
                th, td = row.find('th'), row.find('td')
                if th and td:
                    key, value = th.text.strip(), td.text.strip()
                    if key == 'UPC':
                        upc = value
                    elif key == 'Availability':
                        availability = value
                        try:
                            in_stock = availability.split('(')[1].split()[0] if '(' in availability else '0'
                        except:
                            in_stock = '0'

        # Image link
        image_link = 'N/A'
        if img_div and img_div.img:
            img_src = img_div.img.get('src', '')
            image_link = URL_BASE + img_src.replace('../../', '')

        return {
            'name': name, 'price': price, 'category': category, 'stars': stars,
            'upc': upc, 'availability': availability, 'in_stock': in_stock, 'image_link': image_link
        }

    except Exception as e:
        return None

def scrape_page_optimized(page_num):
    """optimized page scraping"""
    session = create_session()
    books_data = []

    try:
        # Get page content
        page_url = f'{URL_BASE}catalogue/page-{page_num}.html'
        response = session.get(page_url, timeout=TIMEOUT)
        soup = BeautifulSoup(response.content, 'html.parser')

        # Extract all book URLs at once
        articles = soup.find_all('article', class_='product_pod')
        book_urls = [f"{URL_BASE}catalogue/{article.find('a')['href']}"
                     for article in articles if article.find('a') and article.find('a').get('href')]

        # Process books with session reuse
        for book_url in book_urls:
            book_data = extract_book_data_fast(book_url, session)
            if book_data:
                books_data.append(book_data)

        # Thread-safe storage
        with data_lock:
            all_book_data.extend(books_data)
            image_links.extend([book['image_link'] for book in books_data])

        elapsed = time.time() - start_time
        rate = (page_num * 20) / elapsed if elapsed > 0 else 0  # Approximate books/sec
        print(f"Page {page_num}: {len(books_data)} books | {elapsed:.1f}s | {rate:.1f} books/sec")

        return len(books_data)

    except Exception as e:
        print(f"Error page {page_num}: {e}")
        return 0
    finally:
        session.close()


def main():
    # Get pages
    total_pages = get_total_pages()

    # Optimized batch processing
    page_numbers = list(range(1, total_pages + 1))

    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        future_to_page = {executor.submit(scrape_page_optimized, page): page for page in page_numbers}

        completed = 0
        total_books = 0

        for future in as_completed(future_to_page):
            page_num = future_to_page[future]
            try:
                books_count = future.result()
                total_books += books_count
                completed += 1

                # Real-time progress performance metrics
                if completed % 5 == 0:  # More frequent updates
                    elapsed = time.time() - start_time
                    rate = total_books / elapsed if elapsed > 0 else 0
                    pages_rate = completed / elapsed if elapsed > 0 else 0
                    eta = (total_pages - completed) / pages_rate if pages_rate > 0 else 0

                    print(f"Progress: {completed}/{total_pages} | {total_books} books | "
                          f"{rate:.1f} books/sec | ETA: {eta:.1f}s")

                    # Early success prediction
                    if elapsed > 10 and rate > 28:
                        estimated_total = 1000 / rate
                        print("\n")
                        print(f"On track! Estimated completion: {estimated_total:.1f}s")

            except Exception as e:
                print(f"Error processing page {page_num}: {e}")

    # Results with performance analysis
    total_time = time.time() - start_time
    books_per_second = len(all_book_data) / total_time if total_time > 0 else 0

    print(f"Books scraped: {len(all_book_data)}")
    print(f"Time taken: {total_time:.2f} seconds")
    print(f"Performance: {books_per_second:.1f} books/second")

    # Save with optimization
    if all_book_data:
        # Parallel file operations
        def save_image_links():
            with open('image_links.txt', 'w') as f:
                f.write('\n'.join(image_links) + '\n')
            print("Image links saved to 'image_links.txt'")

        def save_excel():
            df = pd.DataFrame(all_book_data)
            df.to_excel('book.xlsx', index=False)
            print("Book data saved to 'book.xlsx'")
            return df

        # Save files
        with ThreadPoolExecutor(max_workers=2) as executor:
            img_future = executor.submit(save_image_links)
            excel_future = executor.submit(save_excel)

            img_future.result()
            df = excel_future.result()

        # Performance stats
        print(f"\nPerformance Analysis:")
        print(f"- Categories discovered: {df['category'].nunique()}")
        print(f"- Average rating: {df['stars'].astype(int).mean():.1f}/5")
        print(f"- Images collected: {sum(1 for link in image_links if link != 'N/A')}")
        print(f"- Network efficiency: {len(all_book_data) * 2 / total_time:.1f} requests/sec")

        # CPU utilization estimate
        cpu_efficiency = min(100, (books_per_second / 40) * 100)  # 40 books/sec = 100% efficiency
        print(f"- CPU utilization: ~{cpu_efficiency:.0f}%")

    else:
        print("No data collected!")

if __name__ == "__main__":
    main()