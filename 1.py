import os
import time
import random
import sys
from instagrapi import Client

class Colors:
    BLUE = '\033[94m'
    GREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'

PROCESSED_FILE = "processed.txt"
EXCEPTIONS_FILE = "users.txt"

def parse_num(val):
    val = str(val).lower().strip()
    if val.endswith('k'):
        try: return int(float(val[:-1]) * 1000)
        except: return 0
    try: return int(val)
    except: return 0

def load_processed():
    if os.path.exists(PROCESSED_FILE):
        with open(PROCESSED_FILE, "r") as f:
            return set(f.read().splitlines())
    return set()

def save_processed(uid):
    with open(PROCESSED_FILE, "a") as f:
        f.write(f"{uid}\n")

def load_exceptions():
    if os.path.exists(EXCEPTIONS_FILE):
        with open(EXCEPTIONS_FILE, "r") as f:
            return set(line.strip().lower() for line in f if line.strip())
    return set()

def banner():
    print(f"\n{Colors.BLUE}{Colors.BOLD}")
    print("="*55)
    print(" "*12 + "1-by-1 Followers Cleaner (Pro)")
    print("="*55)
    print(f"{Colors.ENDC}")

def main():
    banner()

    if not os.path.exists("session.txt"):
        print(f"{Colors.FAIL}[!] session.txt not found.{Colors.ENDC}")
        return

    with open("session.txt", "r") as f:
        session_id = f.read().strip()

    if not session_id:
        print(f"{Colors.FAIL}[!] session.txt is empty.{Colors.ENDC}")
        return

    exceptions = load_exceptions()
    if exceptions:
        print(f"{Colors.GREEN}[+] Loaded {len(exceptions)} protected users from users.txt{Colors.ENDC}\n")
    else:
        print(f"{Colors.WARNING}[!] No exceptions found (users.txt is empty or missing).{Colors.ENDC}\n")

    cl = Client()
    cl.request_timeout = 10 

    try:
        print(f"{Colors.WARNING}[*] Logging in...{Colors.ENDC}")
        cl.login_by_sessionid(session_id)
        print(f"{Colors.GREEN}[+] Logged in successfully!{Colors.ENDC}\n")
    except Exception as e:
        print(f"{Colors.FAIL}[!] Login failed, check your session.{Colors.ENDC}")
        return

    max_following_input = input(f"{Colors.WARNING}[?] Remove users following more than (e.g., 3000): {Colors.ENDC}")
    max_following = parse_num(max_following_input)

    limit_input = input(f"{Colors.WARNING}[?] How many to remove? (Enter a number or 'all'): {Colors.ENDC}")
    is_all = limit_input.strip().lower() == 'all'
    limit_num = 0 if is_all else parse_num(limit_input)

    delay_input = input(f"{Colors.WARNING}[?] Delay between removals in seconds? (e.g., 1.5 or 'r'): {Colors.ENDC}").strip().lower()

    print(f"\n{Colors.BLUE}[*] Starting real-time 1-by-1 scan... (Press Ctrl+C to stop){Colors.ENDC}\n")

    processed_users = load_processed()
    removed_count = 0
    skipped_exceptions_count = 0
    stop_scan = False
    fetch_amount = 15 

    try:
        while not stop_scan:
            try:
                followers = cl.user_followers(cl.user_id, amount=fetch_amount)
            except Exception as e:
                print(f"{Colors.FAIL}[!] Failed to fetch. Retrying...{Colors.ENDC}")
                time.sleep(5)
                continue

            new_found = False
            
            for uid, user_obj in followers.items():
                uid_str = str(uid)
                
                if uid_str in processed_users:
                    continue
                    
                new_found = True
                
                if not is_all and removed_count >= limit_num:
                    print(f"{Colors.GREEN}[+] Reached the requested limit ({limit_num}).{Colors.ENDC}")
                    stop_scan = True
                    break

                if user_obj.username.lower() in exceptions:
                    print(f"{Colors.GREEN}[*] Skipped {user_obj.username} (Protected){Colors.ENDC}\n")
                    skipped_exceptions_count += 1
                    processed_users.add(uid_str)
                    save_processed(uid_str)
                    time.sleep(0.5)
                    continue

                print(f"{Colors.WARNING}[*] Fetching info for: {user_obj.username}...{Colors.ENDC}")

                try:
                    f_info = cl.user_info(uid)
                    print(f"{Colors.BLUE}[+] User: {user_obj.username} | They follow: {f_info.following_count}{Colors.ENDC}")

                    if f_info.following_count >= max_following:
                        cl.user_remove_follower(uid)
                        removed_count += 1
                        print(f"{Colors.GREEN}[+] REMOVED {user_obj.username}{Colors.ENDC}\n")

                        if delay_input == 'r':
                            time.sleep(random.uniform(1.0, 4.0))
                        else:
                            try: time.sleep(float(delay_input))
                            except: time.sleep(1.0)
                    else:
                        print(f"{Colors.WARNING}[*] Kept {user_obj.username}. Moving to next...{Colors.ENDC}\n")
                        time.sleep(0.5)

                    processed_users.add(uid_str)
                    save_processed(uid_str)

                except Exception as e:
                    print(f"{Colors.FAIL}[!] Issue with {user_obj.username}, skipping...{Colors.ENDC}\n")
                    processed_users.add(uid_str)
                    save_processed(uid_str)
                    time.sleep(2)

            if stop_scan:
                break

            if not new_found:
                if len(followers) < fetch_amount:
                    break 

            fetch_amount += 15

    except KeyboardInterrupt:
        # هنا بيلقط الـ Ctrl + C
        print(f"\n\n{Colors.FAIL}[!] Process interrupted by user (Ctrl + C).{Colors.ENDC}")
    
    finally:
        # التقرير بيطلع سواء خلص طبيعي أو وقفته انت
        print(f"\n{Colors.BLUE}{Colors.BOLD}--- Final Report ---{Colors.ENDC}")
        print(f"{Colors.GREEN}[+] Total removed: {removed_count}{Colors.ENDC}")
        print(f"{Colors.WARNING}[+] Total protected users skipped: {skipped_exceptions_count}{Colors.ENDC}")
        print(f"{Colors.BLUE}[*] Exiting Script...{Colors.ENDC}\n")
        sys.exit(0)

if __name__ == "__main__":
    main()

# لو السيشن مش موجود السكربت هيقف.
# بس كدا
