import os
import time
import requests
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException

# --- CÀI ĐẶT ---

# DANH SÁCH TỪ KHÓA TÌM KIẾM
QUERIES = ['Kylian Mbappe', 'Steven Gerrard', 'Pavel Nedved']

# SỐ LƯỢNG ẢNH CẦN TẢI CHO MỖI TỪ KHÓA
NUM_IMAGES_TO_DOWNLOAD = 50

# THƯ MỤC LƯU DỮ LIỆU
SAVE_DIRECTORY = "datasets"

# ĐƯỜNG DẪN TỚI CHROMEDRIVER
DRIVER_PATH = './chromedriver.exe'


# --- HÀM CHÍNH ---

def create_project_folders(query):
    """Tạo thư mục datasets và thư mục con cho từng từ khóa."""
    if not os.path.exists(SAVE_DIRECTORY):
        os.makedirs(SAVE_DIRECTORY)
        print(f"Đã tạo thư mục: {SAVE_DIRECTORY}")

    query_folder_name = query.lower().replace(" ", "_")
    query_folder_path = os.path.join(SAVE_DIRECTORY, query_folder_name)
    if not os.path.exists(query_folder_path):
        os.makedirs(query_folder_path)
        print(f"Đã tạo thư mục: {query_folder_path}")
    return query_folder_path

def fetch_image_urls(query: str, max_links: int, driver: webdriver.Chrome):
    """Lấy URL của các hình ảnh từ Google Images (phiên bản cải tiến)."""
    search_url = f"https://www.google.com/search?tbm=isch&q={query} + face"
    driver.get(search_url)
    
    # **CẢI TIẾN: Xử lý màn hình "Chấp nhận" của Google nếu có**
    try:
        # Chờ tối đa 5 giây để nút "Accept all" hoặc tương tự xuất hiện và click
        accept_button = WebDriverWait(driver, 5).until(
            EC.element_to_be_clickable((By.XPATH, '//button[.//div[contains(text(), "Accept all")]] | //button[.//div[contains(text(), "Chấp nhận tất cả")]]'))
        )
        accept_button.click()
        print("Đã tự động chấp nhận điều khoản của Google.")
    except TimeoutException:
        # Không có màn hình chấp nhận, bỏ qua
        pass

    image_urls = set()
    print(f"Đang tìm kiếm URL hình ảnh cho: '{query}'...")
    
    # **CẢI TIẾN: Sử dụng WebDriverWait để chờ ảnh tải xong**
    try:
        WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "div.H8Rx8c"))
        )
    except TimeoutException:
        print("Trang không tải được ảnh sau 10 giây.")
        return []

    while len(image_urls) < max_links:
        # Cuộn trang xuống dưới cùng
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(1.5) # Chờ một chút để trang tải thêm ảnh

        # **CẢI TIẾN: Cập nhật CSS Selector cho thumbnail**
        # Selector này tìm tất cả các div chứa ảnh có thể click vào
        thumbnails = driver.find_elements(By.CSS_SELECTOR, "div.H8Rx8c")
        
        if not thumbnails:
            print("Không tìm thấy thumbnail với selector hiện tại.")
            break

        print(f"Tìm thấy {len(thumbnails)} thumbnails, đang xử lý...")

        for img_container in thumbnails[len(image_urls):max_links]:
            try:
                img_container.click()
                
                # **CẢI TIẾN: Chờ ảnh lớn xuất hiện với Selector mới**
                # Chờ tối đa 5 giây cho ảnh lớn hiện ra trong khung xem trước
                actual_image = WebDriverWait(driver, 5).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, 'img.sFlh5c'))
                )
                
                src = actual_image.get_attribute('src')
                if src and src.startswith('http'):
                    image_urls.add(src)
                    print(f"Đã tìm thấy {len(image_urls)}/{max_links} URL...")

            except Exception as e:
                # Bỏ qua nếu có lỗi khi click hoặc tìm ảnh lớn
                continue
        
        # Nếu không tìm được thêm ảnh thì dừng lại
        if len(image_urls) < len(thumbnails):
             print("Đã xử lý hết các ảnh tìm thấy trên trang. Kết thúc.")
             break
    
    return list(image_urls)


def download_image(folder_path: str, url: str, counter: int):
    """Tải một ảnh từ URL và lưu vào thư mục được chỉ định."""
    try:
        print(f"Đang tải ảnh {counter}: {url[:70]}...") # In rút gọn URL
        image_content = requests.get(url, timeout=15).content
        
        image_filename = f"{str(counter).zfill(4)}.jpg"
        image_path = os.path.join(folder_path, image_filename)
        
        with open(image_path, 'wb') as f:
            f.write(image_content)
        print(f"✓ Tải thành công, đã lưu tại: {image_path}")
        
    except requests.exceptions.RequestException as e:
        print(f"✗ Lỗi khi tải {url[:70]}...: {e}")
    except Exception as e:
        print(f"✗ Lỗi không xác định khi lưu ảnh: {e}")


def main():
    """Hàm chính để thực thi toàn bộ quy trình."""
    chrome_options = Options()
    # chrome_options.add_argument("--headless")
    chrome_options.add_argument("--start-maximized")
    # Giả lập user agent của một trình duyệt thông thường
    chrome_options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36")

    try:
        service = Service(executable_path=DRIVER_PATH)
        driver = webdriver.Chrome(service=service, options=chrome_options)
    except Exception as e:
        print(f"Lỗi khởi tạo WebDriver: {e}")
        return

    for query in QUERIES:
        print(f"\n{'='*15} BẮT ĐẦU VỚI TỪ KHÓA: {query.upper()} {'='*15}")
        target_folder = create_project_folders(query)
        image_urls = fetch_image_urls(query, NUM_IMAGES_TO_DOWNLOAD, driver)
        
        if image_urls:
            print(f"\nBắt đầu tải {len(image_urls)} ảnh về thư mục '{target_folder}'...")
            for i, url in enumerate(image_urls):
                download_image(target_folder, url, i + 1)
        else:
            print("Không tìm thấy URL ảnh nào cho từ khóa này.")
            
    driver.quit()
    print(f"\n{'='*20} HOÀN THÀNH TẤT CẢ {'='*20}")


if __name__ == "__main__":
    main()