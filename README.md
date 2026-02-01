# USA Bracketing Watch

A live terminal-based bout board monitor for [USA Bracketing](https://www.usabracketing.com) wrestling tournaments.

## Features

- Live updating display with configurable refresh interval
- Color-coded bout status (current, on-deck, upcoming)
- Filter by specific mats
- Highlight specific wrestlers with alert notifications
- Auto re-authentication on session expiry

## Installation

```bash
# Clone the repo
git clone <repo-url>
cd usabracket-watch

# Create virtual environment and install dependencies
python3 -m venv .venv
source .venv/bin/activate
pip install pyyaml requests
```

## Configuration

Copy the sample config and edit with your details:

```bash
cp config.yaml.sample config.yaml
```

Edit `config.yaml`:

| Option | Description |
|--------|-------------|
| `event_url` | The bout board URL from the tournament (ends with `/bout_board?public=true`) |
| `username` | Your usabracketing.com username |
| `password` | Your usabracketing.com password |
| `mats` | List of mat numbers to show (empty = all mats) |
| `highlight_names` | List of wrestler names to highlight (partial match, case-insensitive) |
| `refresh_interval` | Seconds between updates (default: 30) |
| `highlight_only` | If true, only show bouts with highlighted wrestlers |

### Example Config

```yaml
event_url: "https://www.usabracketing.com/events/abc123/bout_board?public=true"
username: "myuser"
password: "mypass"
mats: [1, 2, 3]
highlight_names:
  - "John Smith"
  - "Jane Doe"
refresh_interval: 15
highlight_only: false
```

## Usage

```bash
./watch.py
```

Or with a custom config path:

```bash
./watch.py /path/to/config.yaml
```

Press `Ctrl+C` to exit.

## Display

```
===========================================================================
                    Tournament Name - Public Bout Board
Updated: 2024-01-15 14:30:00
Watching for: John Smith
===========================================================================

  ALERT!
  CURRENT: John Smith on Mat 3 (10U - 75)

Mat 3
----------------------------------------------------------------------
 NOW  #3021 | 10U - 75
         RED:   John Smith (Team ABC)
         GREEN: Other Wrestler (Team XYZ)

 DECK #3022 | 10U - 80
         RED:   Another Kid (Team DEF)
         GREEN: Some Wrestler (Team GHI)
```

## License

MIT
