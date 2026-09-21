import json
import os
import time
import random
import string
import requests
from playwright.sync_api import sync_playwright
from playwright_stealth import Stealth

def load_config():
    config_path = os.path.join(os.path.dirname(__file__), 'config.json')
    if os.path.exists(config_path):
        with open(config_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {}

def generate_random_string(length=10):
    return ''.join(random.choices(string.ascii_lowercase + string.digits, k=length))

def generate_name():
    first_names = ["Иван", "Петр", "Сергей", "Михаил", "Алексей", "Дмитрий", "Андрей", "Артем"]
    last_names = ["Иванов", "Петров", "Сидоров", "Смирнов", "Кузнецов", "Попов", "Васильев"]
    return random.choice(first_names), random.choice(last_names)

class SMSActivateClient:
    def __init__(self, api_key):
        self.api_key = api_key
        self.base_url = "https://api.sms-activate.org/stubs/handler_api.php"

    def get_number(self, service, country="0"):
        # Yandex: 'ya', Mail.ru: 'mr'
        params = {
            "api_key": self.api_key,
            "action": "getNumber",
            "service": service,
            "country": country
        }
        try:
            res = requests.get(self.base_url, params=params, timeout=15)
            # Response: ACCESS_NUMBER:$id:$number
            if "ACCESS_NUMBER" in res.text:
                parts = res.text.split(":")
                return parts[1], parts[2]
            else:
                print(f"[SMS] Error getting number: {res.text}")
                return None, None
        except Exception as e:
            print(f"[SMS] Network error: {e}")
            return None, None

    def set_status(self, activation_id, status):
        # 1 - phone ready/code sent, 6 - complete/success, 8 - cancel
        params = {
            "api_key": self.api_key,
            "action": "setStatus",
            "status": status,
            "id": activation_id
        }
        try:
            res = requests.get(self.base_url, params=params, timeout=15)
            return res.text
        except Exception as e:
            print(f"[SMS] Status error: {e}")
            return None

    def get_status(self, activation_id):
        params = {
            "api_key": self.api_key,
            "action": "getStatus",
            "id": activation_id
        }
        try:
            res = requests.get(self.base_url, params=params, timeout=15)
            # Response: STATUS_OK:$code, STATUS_WAIT_CODE, etc.
            if "STATUS_OK" in res.text:
                return "OK", res.text.split(":")[1]
            return res.text, None
        except Exception as e:
            print(f"[SMS] Get status error: {e}")
            return "ERROR", None

def solve_captcha_image(api_key, provider, image_bytes):
    # Support simple capmonster/rucaptcha image solving
    if provider == "capmonster":
        url = "https://api.capmonster.cloud/createTask"
        import base64
        img_b64 = base64.b64encode(image_bytes).decode('utf-8')
        payload = {
            "clientKey": api_key,
            "task": {
                "type": "ImageToTextTask",
                "body": img_b64
            }
        }
        try:
            res = requests.post(url, json=payload, timeout=15).json()
            if res.get("errorId") == 0:
                task_id = res.get("taskId")
                # Poll result
                res_url = "https://api.capmonster.cloud/getTaskResult"
                for _ in range(10):
                    time.sleep(3)
                    task_res = requests.post(res_url, json={"clientKey": api_key, "taskId": task_id}, timeout=15).json()
                    if task_res.get("status") == "ready":
                        return task_res.get("solution", {}).get("text")
            return None
        except Exception as e:
            print(f"[Captcha] Capmonster error: {e}")
            return None
    return None

def register_mail_ru(playwright, config):
    print("[Mail.ru] Starting registration...")
    browser = playwright.chromium.launch(headless=False)
    context = browser.new_context()
    page = context.new_page()
    Stealth().apply_stealth_sync(page)

    first, last = generate_name()
    username = f"usr_{generate_random_string(6)}"
    password = config.get("registration", {}).get("default_password", "SecurePassword123!")

    # Mail.ru registration page
    page.goto("https://account.mail.ru/signup")
    page.wait_for_load_state("networkidle")

    # Enter details
    page.fill("input[name='firstname']", first)
    page.fill("input[name='lastname']", last)
    # Generate username
    page.fill("input[name='username']", username)
    page.fill("input[name='password']", password)
    page.fill("input[name='password_retry']", password)

    # Gender selection (Male)
    page.click("label[data-test-id='gender-male']")

    # Use SMS
    sms_cfg = config.get("sms_service", {})
    if sms_cfg.get("api_key") == "YOUR_SMS_ACTIVATE_API_KEY" or not sms_cfg.get("api_key"):
        print("[Mail.ru] SMS API Key not configured. Please solve manually in the opened browser window.")
        # Pause to let the user manually finish registration
        page.pause()
        return

    sms_client = SMSActivateClient(sms_cfg["api_key"])
    act_id, phone = sms_client.get_number("mr", sms_cfg.get("country", "0"))
    if not phone:
        print("[Mail.ru] No phone number available from SMS service.")
        browser.close()
        return

    print(f"[Mail.ru] Got phone: {phone} (ID: {act_id})")

    # Enter phone
    # Need to clean prefix or country code if needed (e.g. mail.ru has country code selector)
    # Mail.ru usually inputs the phone with the country prefix already selected.
    # Let's clean phone to just local digits
    phone_input = phone[1:] if phone.startswith("7") else phone
    page.fill("input[name='phone']", phone_input)
    page.click("button[data-test-id='submit-button']")

    sms_client.set_status(act_id, "1") # Inform code is sent

    print("[Mail.ru] Waiting for SMS code...")
    code = None
    for i in range(20):
        time.sleep(5)
        status, received_code = sms_client.get_status(act_id)
        if status == "OK":
            code = received_code
            print(f"[Mail.ru] Received SMS code: {code}")
            break
        elif status == "STATUS_WAIT_CODE":
            print(f"[Mail.ru] Waiting... {i*5}s")
        else:
            print(f"[Mail.ru] Unexpected SMS status: {status}")
            break

    if code:
        page.fill("input[name='code']", code)
        page.click("button[data-test-id='submit-button']")
        sms_client.set_status(act_id, "6") # Completed
        time.sleep(5)
        print(f"[Mail.ru] Registered: {username}@mail.ru : {password}")
        save_account(f"{username}@mail.ru", password)
    else:
        print("[Mail.ru] SMS timeout. Cancelling registration.")
        sms_client.set_status(act_id, "8") # Cancel

    browser.close()

def register_yandex(playwright, config):
    print("[Yandex] Starting registration...")
    browser = playwright.chromium.launch(headless=False)
    context = browser.new_context()
    page = context.new_page()
    Stealth().apply_stealth_sync(page)

    first, last = generate_name()
    username = f"usr_{generate_random_string(6)}"
    password = config.get("registration", {}).get("default_password", "SecurePassword123!")

    page.goto("https://passport.yandex.ru/registration")
    page.wait_for_load_state("networkidle")

    # Fill details
    page.fill("input[name='firstname']", first)
    page.fill("input[name='lastname']", last)
    page.fill("input[name='login']", username)
    page.fill("input[name='password']", password)
    page.fill("input[name='password_confirm']", password)

    sms_cfg = config.get("sms_service", {})
    if sms_cfg.get("api_key") == "YOUR_SMS_ACTIVATE_API_KEY" or not sms_cfg.get("api_key"):
        print("[Yandex] SMS API Key not configured. Please complete manually in the browser.")
        page.pause()
        return

    sms_client = SMSActivateClient(sms_cfg["api_key"])
    act_id, phone = sms_client.get_number("ya", sms_cfg.get("country", "0"))
    if not phone:
        print("[Yandex] No phone number available from SMS service.")
        browser.close()
        return

    print(f"[Yandex] Got phone: {phone} (ID: {act_id})")

    # Input phone
    page.fill("input[name='phone']", f"+{phone}")
    page.click("button[type='submit']") # Submit phone to send SMS

    sms_client.set_status(act_id, "1")

    print("[Yandex] Waiting for SMS code...")
    code = None
    for i in range(20):
        time.sleep(5)
        status, received_code = sms_client.get_status(act_id)
        if status == "OK":
            code = received_code
            print(f"[Yandex] Received SMS code: {code}")
            break
        elif status == "STATUS_WAIT_CODE":
            print(f"[Yandex] Waiting... {i*5}s")
        else:
            print(f"[Yandex] Unexpected SMS status: {status}")
            break

    if code:
        page.fill("input[name='code']", code)
        page.click("button[type='submit']")
        sms_client.set_status(act_id, "6")
        time.sleep(5)
        print(f"[Yandex] Registered: {username}@yandex.ru : {password}")
        save_account(f"{username}@yandex.ru", password)
    else:
        print("[Yandex] SMS timeout. Cancelling registration.")
        sms_client.set_status(act_id, "8")

    browser.close()

def save_account(email, password):
    output_path = os.path.join(os.path.dirname(__file__), 'accounts.csv')
    file_exists = os.path.exists(output_path)
    with open(output_path, 'a', encoding='utf-8') as f:
        if not file_exists:
            f.write("email,password,timestamp\n")
        f.write(f"{email},{password},{int(time.time())}\n")
    print(f"[System] Account saved to {output_path}")

def main():
    config = load_config()
    domains = config.get("registration", {}).get("domains", ["yandex.ru"])
    
    with sync_playwright() as playwright:
        for domain in domains:
            if domain == "yandex.ru":
                try:
                    register_yandex(playwright, config)
                except Exception as e:
                    print(f"[Yandex] Error: {e}")
            elif domain == "mail.ru":
                try:
                    register_mail_ru(playwright, config)
                except Exception as e:
                    print(f"[Mail.ru] Error: {e}")

if __name__ == "__main__":
    main()
