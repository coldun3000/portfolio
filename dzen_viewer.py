import json
import os
import time
import random
from playwright.sync_api import sync_playwright
from playwright_stealth import Stealth

def load_config():
    config_path = os.path.join(os.path.dirname(__file__), 'config.json')
    if os.path.exists(config_path):
        with open(config_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {}

def get_accounts():
    accounts_path = os.path.join(os.path.dirname(__file__), 'accounts.csv')
    accounts = []
    if os.path.exists(accounts_path):
        with open(accounts_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()
            for line in lines[1:]: # skip header
                parts = line.strip().split(',')
                if len(parts) >= 2:
                    accounts.append((parts[0], parts[1]))
    return accounts

def simulate_human_scroll(page, duration_sec):
    print(f"[Viewer] Simulating scroll for {duration_sec}s...")
    start_time = time.time()
    
    while time.time() - start_time < duration_sec:
        # Random scroll amount
        scroll_y = random.randint(100, 400)
        direction = 1 if random.random() > 0.1 else -1 # 90% scroll down, 10% scroll up
        page.evaluate(f"window.scrollBy(0, {scroll_y * direction})")
        
        # Random wait between scrolls
        time.sleep(random.uniform(1.5, 4.0))

def view_dzen_url(playwright, url, config, account=None):
    proxy_config = config.get("proxies", {})
    proxy = None
    if proxy_config.get("enabled") and proxy_config.get("list"):
        # Select random proxy
        proxy_str = random.choice(proxy_config["list"])
        # Format: host:port:user:pass or host:port
        parts = proxy_str.split(":")
        if len(parts) == 4:
            proxy = {
                "server": f"http://{parts[0]}:{parts[1]}",
                "username": parts[2],
                "password": parts[3]
            }
        elif len(parts) == 2:
            proxy = {
                "server": f"http://{parts[0]}:{parts[1]}"
            }
            
    print(f"[Viewer] Launching browser for {url}. Proxy enabled: {proxy is not None}")
    browser = playwright.chromium.launch(headless=False, proxy=proxy)
    
    # Enable stealth mode
    context = browser.new_context(
        viewport={"width": 1280, "height": 720},
        user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    )
    page = context.new_page()
    Stealth().apply_stealth_sync(page)

    # Optional: Login if account is provided and we are on Yandex/Dzen
    if account:
        email, password = account
        print(f"[Viewer] Logging in with {email}...")
        try:
            page.goto("https://passport.yandex.ru/auth")
            page.wait_for_selector("input[name='login']", timeout=10000)
            page.fill("input[name='login']", email)
            page.click("button[type='submit']")
            page.wait_for_selector("input[name='password']", timeout=10000)
            page.fill("input[name='password']", password)
            page.click("button[type='submit']")
            time.sleep(3)
        except Exception as e:
            print(f"[Viewer] Login failed or skipped: {e}")

    # Navigate to target Dzen URL
    try:
        page.goto(url)
        page.wait_for_load_state("domcontentloaded")
        print(f"[Viewer] Page loaded: {url}")
        
        # Simulate video click if video element is present
        try:
            video_play_btn = page.query_selector("button.zen-video-play-button")
            if video_play_btn:
                video_play_btn.click()
                print("[Viewer] Clicked play video button.")
        except Exception:
            pass

        # View duration simulation
        dur_min = config.get("dzen", {}).get("duration_min", 30)
        dur_max = config.get("dzen", {}).get("duration_max", 60)
        view_duration = random.randint(dur_min, dur_max)
        
        simulate_human_scroll(page, view_duration)
        print(f"[Viewer] Finished viewing: {url}")
        
    except Exception as e:
        print(f"[Viewer] View error: {e}")
    finally:
        browser.close()

def main():
    config = load_config()
    targets = config.get("dzen", {}).get("targets", [])
    if not targets or (len(targets) == 1 and "Z..." in targets[0]):
        print("[Viewer] No real target URLs specified in config.json. Exiting.")
        return

    accounts = get_accounts()
    print(f"[Viewer] Loaded {len(accounts)} accounts from accounts.csv")
    
    with sync_playwright() as playwright:
        for url in targets:
            # Use random account if available
            account = random.choice(accounts) if accounts else None
            view_dzen_url(playwright, url, config, account)

if __name__ == "__main__":
    main()
