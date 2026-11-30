import random
import time

import pandas as pd
from selenium import webdriver
from selenium.common import NoSuchElementException
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service

LINKS_FILE = "quark_url.xlsx"
CONTENTS_FILE = "夸克文章采集.xlsx"


def init_driver():
    chrome_options = Options()
    # chrome_options.add_argument("--headless")  # 无界面
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-blink-features=AutomationControlled")

    service = Service(r'chromedriver.exe')
    driver = webdriver.Chrome(service=service, options=chrome_options)
    return driver


def get_homepage_links(driver, homepage_url="https://123.quark.cn/"):
    driver.get(homepage_url)

    time.sleep(random.randint(3, 10))

    # 滑动页面加载更多推荐
    for _ in range(5):
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(random.randint(3, 8))

    links = set()
    div_elements = driver.find_elements(By.XPATH, '//*[@id="app"]/div[3]/div[1]/div/div/div[2]/div/div/div')
    for div_element in div_elements:
        try:
            url = div_element.find_element(By.TAG_NAME, "a").get_attribute("href")
            links.add(url)
            # print(url)
            if len(links) > 300:
                return list(links)
        except NoSuchElementException:
            print(div_element.text)
            time.sleep(100)
            break

    return list(links)


def get_article_content(driver, url):
    driver.get(url)

    try:
        time.sleep(random.randint(2, 8))  # 给JS再多点时间
        article_element = driver.find_element(By.XPATH, '//*[@id="app"]/div[2]/div/div[1]').text
        content_element = driver.find_element(By.XPATH, '//*[@id="app"]/div[3]/div[1]/div[1]').text

        return {
            "article_element": article_element,
            "content_element": content_element
        }
    except Exception as e:
        # print(f"抓取失败 {url} -- {e}")
        return None


def crawl():
    driver = init_driver()
    try:
        print("正在获取夸克首页推荐文章/回答链接...")
        article_links = get_homepage_links(driver)
        print(f"共获取到 {len(article_links)} 个链接")
        pd.Series(article_links, name="urls").to_excel(LINKS_FILE, index=False)

        articles = []
        article_contents = []
        valid_urls = []
        total = len(article_links)
        success = 0
        failed = 0
        for i, url in enumerate(article_links, 1):
            # print(f"[{i}/{total}] 正在抓取：{url}")
            if not url or len(url) < 10:
                failed += 1
                print(f"[{i}/{total}] 失败（无效链接）")
                continue

            article_content = get_article_content(driver, url)
            if not article_content:
                failed += 1
                print(f"[{i}/{total}] 失败")
                continue
            articles.append(article_content["article_element"])
            article_contents.append(article_content["content_element"])
            valid_urls.append(url)
            success += 1
            print(f"[{i}/{total}] 成功")

        pd.DataFrame({
            "article": articles,
            "contents": article_contents,
            "urls": valid_urls,
        }).to_excel(CONTENTS_FILE, index=False)
        print(f"采集结束：成功 {success} 篇，失败 {failed} 个，共 {total} 个链接")
        print(f"已保存到 {CONTENTS_FILE}")
    finally:
        driver.quit()


if __name__ == "__main__":
    crawl()
