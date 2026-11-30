import random
import time

import pandas as pd
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

LINKS_FILE = "zhihu_3.xlsx"
CONTENTS_FILE = "知乎文章采集_3.xlsx"


def init_driver():
    chrome_options = Options()
    # chrome_options.add_argument("--headless")  # 无界面
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-blink-features=AutomationControlled")

    service = Service(r'chromedriver.exe')
    driver = webdriver.Chrome(service=service, options=chrome_options)
    return driver


def get_homepage_links(driver, homepage_url="https://www.zhihu.com/"):
    driver.get(homepage_url)

    # 留出手动登录时间
    time.sleep(40)
    WebDriverWait(driver, 30).until(
        EC.presence_of_all_elements_located((By.TAG_NAME, "a"))
    )
    time.sleep(3)

    # 下滑页面加载更多推荐
    for _ in range(3):
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(random.randint(3, 8))

    links = set()
    for item in driver.find_elements(By.CLASS_NAME, 'ContentItem-title'):
        url = item.find_element(By.TAG_NAME, "a").get_attribute("href")
        print(url)
        links.add(url)

    return list(links)


def get_article_content(driver, url):
    driver.get(url)

    try:
        # 等待页面渲染（知乎文章需要时间）
        WebDriverWait(driver, 30).until(
            EC.presence_of_all_elements_located((By.CLASS_NAME, "QuestionHeader-title"))
        )
        time.sleep(random.randint(3, 8))  # 给JS再多点时间
        title = driver.find_element(By.CLASS_NAME, "QuestionHeader-title").text
        content = driver.find_element(By.XPATH, '//*[@id="content"]').text
        return title + "\n" + content
    except Exception as e:
        # print(f"抓取失败 {url} -- {e}")
        return None


def crawl():
    driver = init_driver()
    try:
        print("正在获取知乎首页推荐文章/回答链接...")
        article_links = get_homepage_links(driver)
        print(f"共获取到 {len(article_links)} 个链接")
        pd.Series(article_links, name="urls").to_excel(LINKS_FILE, index=False)

        article_contents = []
        valid_urls = []
        for url in article_links:
            article = get_article_content(driver, url)
            if not article:
                print(f"采集失败：{url}")
                continue
            article_contents.append(article)
            valid_urls.append(url)
            print(f"完成采集：{url}")

        pd.DataFrame({
            "contents": article_contents,
            "urls": valid_urls,
        }).to_excel(CONTENTS_FILE, index=False)
        print(f"共采集 {len(valid_urls)} 篇，已保存到 {CONTENTS_FILE}")
    finally:
        driver.quit()


if __name__ == "__main__":
    crawl()
