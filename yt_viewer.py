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

def handle_consent_popups(page):
    # Handle common YouTube cookie/consent popups
    try:
        # Consent buttons: English ("Accept all" or "Agree"), Russian ("Принять все" / "Согласен")
        consent_selectors = [
            "button[aria-label='Accept the use of cookies and other data for the purposes described']",
            "button[aria-label='Accept all']",
            "button[aria-label='Принять все']",
            "ytd-button-renderer.ytd-consent-bump-v2-renderer button"
        ]
        for selector in consent_selectors:
            btn = page.query_selector(selector)
            if btn and btn.is_visible():
                btn.click()
                print("[YT Viewer] Dismissed consent popup.")
                time.sleep(2)
                break
    except Exception as e:
        pass

def simulate_human_view(page, duration_sec):
    print(f"[YT Viewer] Simulating view for {duration_sec}s...")
    start_time = time.time()
    
    # Check for play button
    try:
        play_button = page.query_selector(".ytp-play-button")
        if play_button:
            # Check if video is paused (play button title contains 'Play' or 'Воспроизвести')
            btn_title = play_button.get_attribute("title") or ""
            if "Play" in btn_title or "Воспроизвести" in btn_title:
                play_button.click()
                print("[YT Viewer] Clicked Play button.")
    except Exception:
        pass

    # Try random volume adjustment to simulate interaction
    try:
        mute_button = page.query_selector(".ytp-mute-button")
        if mute_button:
            # Randomly unmute or adjust volume
            mute_button.click()
            time.sleep(1)
            mute_button.click()
    except Exception:
        pass

    while time.time() - start_time < duration_sec:
        # Move mouse or scroll slightly
        action = random.choice(["scroll_down", "scroll_up", "hover_player", "idle"])
        if action == "scroll_down":
            scroll_y = random.randint(150, 450)
            page.evaluate(f"window.scrollBy(0, {scroll_y})")
        elif action == "scroll_up":
            scroll_y = random.randint(150, 450)
            page.evaluate(f"window.scrollBy(0, -{scroll_y})")
        elif action == "hover_player":
            # Hover over player to make controls appear
            player = page.query_selector("#movie_player")
            if player:
                player.hover()
                
        # Random sleep
        time.sleep(random.uniform(5.0, 15.0))

def search_and_click_video(page, keyword, channel_name):
    try:
        print(f"[YT Viewer] Searching for keyword: '{keyword}'...")
        page.goto("https://www.youtube.com")
        handle_consent_popups(page)

        # Input query - using multiple selectors
        search_input = page.wait_for_selector("input#search, input[name='search_query']", timeout=10000)
        search_input.fill(keyword)
        
        # Click search button
        search_btn = page.wait_for_selector("button#search-icon-legacy, button[aria-label='Search']", timeout=5000)
        search_btn.click()
        page.wait_for_load_state("domcontentloaded")

        print(f"[YT Viewer] Searching for channel: '{channel_name}' in results...")
        # Wait for results
        page.wait_for_selector("ytd-video-renderer", timeout=10000)
        
        # Scan videos
        videos = page.query_selector_all("ytd-video-renderer")
        for video in videos:
            # Check channel name in renderer
            channel_element = video.query_selector("ytd-channel-name a")
            if channel_element:
                text = channel_element.inner_text()
                if channel_name.lower() in text.lower():
                    # Click the thumbnail or title
                    title_link = video.query_selector("a#video-title")
                    if title_link:
                        print(f"[YT Viewer] Found target video: {title_link.inner_text()}")
                        title_link.click()
                        return True
        print("[YT Viewer] Target video not found in top search results.")
        return False
    except Exception as e:
        print(f"[YT Viewer] Search failed: {e}")
        return False

def view_youtube_url(playwright, config, account=None):
    yt_cfg = config.get("youtube", {})
    proxy_config = config.get("proxies", {})
    proxy = None
    if proxy_config.get("enabled") and proxy_config.get("list"):
        proxy_str = random.choice(proxy_config["list"])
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
            
    print(f"[YT Viewer] Launching browser. Proxy: {proxy is not None}")
    browser = playwright.chromium.launch(headless=False, proxy=proxy)
    context = browser.new_context(
        viewport={"width": 1280, "height": 720},
        user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    )
    page = context.new_page()
    Stealth().apply_stealth_sync(page)

    # Login to Google Account (optional)
    if yt_cfg.get("login_required") and account:
        email, password = account
        print(f"[YT Viewer] Attempting Google Sign-in with {email}...")
        try:
            page.goto("https://accounts.google.com")
            page.wait_for_selector("input[type='email']", timeout=10000)
            page.fill("input[type='email']", email)
            page.click("#identifierNext")
            page.wait_for_selector("input[type='password']", timeout=10000)
            page.fill("input[type='password']", password)
            page.click("#passwordNext")
            time.sleep(5)
        except Exception as e:
            print(f"[YT Viewer] Google Sign-in failed: {e}")

    try:
        # Determine whether to search or load URL directly
        keywords = yt_cfg.get("search_keywords", [])
        channel_name = yt_cfg.get("channel_name", "")
        
        success = False
        if keywords and channel_name:
            keyword = random.choice(keywords)
            success = search_and_click_video(page, keyword, channel_name)
            
        if not success:
            # Fallback to direct navigation
            targets = yt_cfg.get("targets", [])
            if targets and "watch?v=..." not in targets[0]:
                url = random.choice(targets)
                print(f"[YT Viewer] Navigating directly to URL: {url}")
                page.goto(url)
                handle_consent_popups(page)
            else:
                print("[YT Viewer] No valid targets or search keywords configured. Exiting.")
                browser.close()
                return

        page.wait_for_load_state("domcontentloaded")
        
        dur_min = yt_cfg.get("watch_duration_min", 60)
        dur_max = yt_cfg.get("watch_duration_max", 180)
        duration = random.randint(dur_min, dur_max)
        
        simulate_human_view(page, duration)
        print("[YT Viewer] Finished watching.")
        
    except Exception as e:
        print(f"[YT Viewer] Viewing failed: {e}")
    finally:
        browser.close()

def main():
    config = load_config()
    accounts = get_accounts()
    
    with sync_playwright() as playwright:
        account = random.choice(accounts) if accounts else None
        view_youtube_url(playwright, config, account)

if __name__ == "__main__":
    main()
