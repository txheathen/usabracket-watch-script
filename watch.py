#!/home/heath/Projects/usabracket-watch/.venv/bin/python3
"""
USA Bracketing Live Bout Board Watcher

Monitors a wrestling tournament bout board and displays live updates.
Supports filtering by mat and highlighting specific wrestlers.
"""

import re
import sys
import time
import os
from collections import defaultdict
from datetime import datetime

import requests
import yaml

# ANSI color codes
class Colors:
    RED = '\033[91m'
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    MAGENTA = '\033[95m'
    CYAN = '\033[96m'
    WHITE = '\033[97m'
    BLACK = '\033[30m'
    BOLD = '\033[1m'
    DIM = '\033[2m'
    RESET = '\033[0m'
    BG_RED = '\033[41m'
    BG_GREEN = '\033[42m'
    BG_YELLOW = '\033[43m'


def load_config(config_path='config.yaml'):
    """Load configuration from YAML file."""
    with open(config_path, 'r') as f:
        return yaml.safe_load(f)


def get_session(config):
    """Create authenticated session."""
    session = requests.Session()
    session.headers.update({
        'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36'
    })

    # Get login page for CSRF token
    login_page = session.get('https://www.usabracketing.com/login')
    csrf_match = re.search(r'name="_token" value="([^"]+)"', login_page.text)

    if not csrf_match:
        print(f"{Colors.RED}Failed to get CSRF token{Colors.RESET}")
        sys.exit(1)

    csrf_token = csrf_match.group(1)

    # Login
    login_data = {
        '_token': csrf_token,
        'login': config['username'],
        'password': config['password'],
        'remember': 'on'
    }

    session.post(
        'https://www.usabracketing.com/login',
        data=login_data,
        headers={'Referer': 'https://www.usabracketing.com/login'}
    )

    return session


def fetch_bout_board(session, url):
    """Fetch the bout board HTML."""
    response = session.get(url)
    return response.text


def parse_bouts(html):
    """Parse bout data from HTML."""
    rows = html.split('<tr>')
    bouts = []

    for row in rows:
        # Must have a 4-5 digit bout number
        bout_match = re.search(r">(\d{4,5})</td>", row)
        if not bout_match:
            continue

        bout_num = bout_match.group(1)

        # Get status
        status = "next"
        if "currentBout" in row and "#33cc00" in row:
            status = "CURRENT"
        elif "background-color:yellow" in row:
            status = "ON-DECK"

        # Get mat
        mat_match = re.search(r">(Mat \d+)</td>", row)
        mat = mat_match.group(1) if mat_match else "?"
        mat_num = int(mat.split()[1]) if mat != "?" else 0

        # Get division
        div_match = re.search(r"<a[^>]*href='[^']*brackets[^']*'>([^<]+)</a>", row)
        division = div_match.group(1).strip() if div_match else "?"

        # Get red wrestler
        red_match = re.search(r'class="color_red">([^<]+)<span[^>]*><a[^>]*>([^<]+)</a>', row)
        if red_match:
            red_name = f"{red_match.group(1).strip()} {red_match.group(2).strip()}"
        else:
            red_name = "BYE/TBD"

        # Get green wrestler
        green_match = re.search(r'class="color_green">([^<]+)<span[^>]*><a[^>]*>([^<]+)</a>', row)
        if green_match:
            green_name = f"{green_match.group(1).strip()} {green_match.group(2).strip()}"
        else:
            green_name = "BYE/TBD"

        # Get teams
        team_pattern = r"</span></div></td>\s*<td[^>]*style='font-size:16pt;padding:10px;'>([^<]*)</td>"
        teams = re.findall(team_pattern, row)

        # Determine team order based on wrestler order in HTML
        red_pos = row.find('color_red')
        green_pos = row.find('color_green')

        if red_pos < green_pos and red_pos != -1:
            red_team = teams[0].strip() if len(teams) > 0 else ""
            green_team = teams[1].strip() if len(teams) > 1 else ""
        else:
            green_team = teams[0].strip() if len(teams) > 0 else ""
            red_team = teams[1].strip() if len(teams) > 1 else ""

        bouts.append({
            'bout': bout_num,
            'status': status,
            'mat': mat,
            'mat_num': mat_num,
            'division': division,
            'red': red_name,
            'red_team': red_team,
            'green': green_name,
            'green_team': green_team
        })

    return bouts


def get_event_title(html):
    """Extract event title from HTML."""
    match = re.search(r'<title>([^-]+)', html)
    if match:
        return match.group(1).strip()
    return "Unknown Event"


def name_matches(name, highlight_names):
    """Check if name matches any highlight pattern."""
    name_lower = name.lower()
    for pattern in highlight_names:
        if pattern.lower() in name_lower:
            return True
    return False


def format_wrestler(name, team, highlight_names, is_red=True):
    """Format wrestler name with optional highlighting."""
    highlighted = name_matches(name, highlight_names)

    if highlighted:
        # Bright red background for highlighted names
        name_str = f"{Colors.BG_RED}{Colors.WHITE}{Colors.BOLD} {name} {Colors.RESET}"
    else:
        name_str = name

    if team:
        team_str = f"{Colors.DIM}({team}){Colors.RESET}"
        return f"{name_str} {team_str}"
    return name_str


def display_bouts(bouts, config, event_title):
    """Display bouts with filtering and highlighting."""
    highlight_names = config.get('highlight_names', [])
    mat_filter = config.get('mats', [])
    highlight_only = config.get('highlight_only', False)

    # Filter by mat if specified
    if mat_filter:
        bouts = [b for b in bouts if b['mat_num'] in mat_filter]

    # Filter to only highlighted if specified
    if highlight_only:
        bouts = [b for b in bouts if
                 name_matches(b['red'], highlight_names) or
                 name_matches(b['green'], highlight_names)]

    # Group by mat
    by_mat = defaultdict(list)
    for b in bouts:
        by_mat[b['mat']].append(b)

    # Clear screen
    os.system('clear' if os.name == 'posix' else 'cls')

    # Header
    print(f"{Colors.BOLD}{Colors.CYAN}{'='*75}{Colors.RESET}")
    print(f"{Colors.BOLD}{Colors.WHITE}{event_title:^75}{Colors.RESET}")
    print(f"{Colors.DIM}Updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}{Colors.RESET}")
    if highlight_names:
        print(f"{Colors.DIM}Watching for: {', '.join(highlight_names)}{Colors.RESET}")
    print(f"{Colors.BOLD}{Colors.CYAN}{'='*75}{Colors.RESET}")

    # Check for highlighted wrestlers in current/on-deck
    alerts = []
    for b in bouts:
        if b['status'] in ['CURRENT', 'ON-DECK']:
            if name_matches(b['red'], highlight_names):
                alerts.append((b['status'], b['mat'], b['red'], b['division']))
            if name_matches(b['green'], highlight_names):
                alerts.append((b['status'], b['mat'], b['green'], b['division']))

    if alerts:
        print()
        print(f"{Colors.BG_RED}{Colors.WHITE}{Colors.BOLD}  ALERT!  {Colors.RESET}")
        for status, mat, name, div in alerts:
            status_color = Colors.GREEN if status == 'CURRENT' else Colors.YELLOW
            print(f"  {status_color}{status}{Colors.RESET}: {Colors.BOLD}{name}{Colors.RESET} on {mat} ({div})")
        print()

    # Display bouts by mat
    for mat in sorted(by_mat.keys(), key=lambda x: int(x.split()[1]) if x != "?" else 999):
        print(f"\n{Colors.BOLD}{Colors.BLUE}{mat}{Colors.RESET}")
        print(f"{Colors.DIM}{'-'*70}{Colors.RESET}")

        for b in by_mat[mat]:
            # Status indicator
            if b['status'] == 'CURRENT':
                status_str = f"{Colors.BG_GREEN}{Colors.BLACK}{Colors.BOLD} NOW {Colors.RESET}"
            elif b['status'] == 'ON-DECK':
                status_str = f"{Colors.BG_YELLOW}{Colors.BLACK}{Colors.BOLD} DECK {Colors.RESET}"
            else:
                status_str = f"{Colors.DIM} next {Colors.RESET}"

            # Bout info
            bout_str = f"#{b['bout']}"
            div_str = f"{Colors.CYAN}{b['division']}{Colors.RESET}"

            print(f"{status_str} {bout_str:>6} | {div_str}")

            red_str = format_wrestler(b['red'], b['red_team'], highlight_names, True)
            green_str = format_wrestler(b['green'], b['green_team'], highlight_names, False)

            print(f"         {Colors.RED}RED:{Colors.RESET}   {red_str}")
            print(f"         {Colors.GREEN}GREEN:{Colors.RESET} {green_str}")
            print()

    # Footer
    print(f"{Colors.DIM}{'='*75}{Colors.RESET}")
    print(f"{Colors.DIM}Press Ctrl+C to exit | Refreshing every {config.get('refresh_interval', 30)}s{Colors.RESET}")


def main():
    # Load config
    script_dir = os.path.dirname(os.path.abspath(__file__))
    config_path = os.path.join(script_dir, 'config.yaml')

    if len(sys.argv) > 1:
        config_path = sys.argv[1]

    try:
        config = load_config(config_path)
    except FileNotFoundError:
        print(f"{Colors.RED}Config file not found: {config_path}{Colors.RESET}")
        sys.exit(1)

    print(f"{Colors.CYAN}Authenticating...{Colors.RESET}")
    session = get_session(config)

    refresh_interval = config.get('refresh_interval', 30)

    try:
        while True:
            try:
                html = fetch_bout_board(session, config['event_url'])

                # Check if we got redirected to login
                if 'login' in html.lower() and 'password' in html.lower():
                    print(f"{Colors.YELLOW}Session expired, re-authenticating...{Colors.RESET}")
                    session = get_session(config)
                    html = fetch_bout_board(session, config['event_url'])

                event_title = get_event_title(html)
                bouts = parse_bouts(html)
                display_bouts(bouts, config, event_title)

            except requests.RequestException as e:
                print(f"{Colors.RED}Network error: {e}{Colors.RESET}")

            time.sleep(refresh_interval)

    except KeyboardInterrupt:
        print(f"\n{Colors.CYAN}Exiting...{Colors.RESET}")
        sys.exit(0)


if __name__ == '__main__':
    main()
