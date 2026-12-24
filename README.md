# Restock Hunter (free starter)

A personal stock-change monitor for Swiss Beauty, Nykaa and Flipkart product URLs.
It uses Python's standard library; no paid API or paid hosting is required.

## Important limitations
- The three supplied product URLs are already entered and enabled in `config.json`.
  Confirm each page is the exact shade/variant you want before relying on alerts.
- This first version uses text matching. It can miss stock changes or produce ambiguous
  results on pages whose stock is rendered by JavaScript, depends on a selected variant,
  or is blocked by the store. Treat alerts as "possible restock" and verify on the store.
- Keep checks respectful. Five-minute polling is the default. Do not bypass CAPTCHAs,
  queues, login protections, rate limits, or other anti-bot controls.
- Checkout is intentionally not automated. Alerts open the product page; you complete
  cart, address, OTP and payment yourself. This avoids accidental purchases and account
  lockouts.
- GitHub Actions scheduled runs can be delayed or skipped; it is not a guaranteed
  real-time monitor. GitHub-hosted runners are free within applicable account quotas.
- Do not put passwords, OTPs, payment details, cookies or session tokens in this repo.

## Hybrid setup (recommended, free)
1. Create a GitHub repository and upload this folder's contents.
2. Edit `config.json`: replace the three example URLs with product URLs and set
   `enabled` to `true` for the products you want.
3. Create a random, hard-to-guess ntfy topic name. Subscribe to the same topic in the
   ntfy Android app. Configure a loud notification sound in Android/ntfy settings.
4. In GitHub: Settings -> Secrets and variables -> Actions -> New repository secret.
   Name it `NTFY_TOPIC`; value is your random topic name (without `https://ntfy.sh/`).
5. Enable Actions and run **Check product stock** once using workflow_dispatch.
6. The workflow checks on a five-minute schedule. The first run establishes baseline;
   later transitions to in-stock trigger notifications.

`ntfy.sh` public topics are effectively public channels if someone guesses/knows the
topic name. Use a long random topic name and never send private information through it.

## Termux-only setup
1. Install Termux from F-Droid or its official GitHub release, and install the
   separate Termux:API Android app from the same source.
2. Copy this folder to Termux, or clone your repository.
3. Run `bash termux-setup.sh`.
4. Edit `config.json`, enable the products, then run `python monitor.py`.
5. To repeat every five minutes, run:
   `while true; do python monitor.py; sleep 300; done`
6. Keep Termux unrestricted from battery optimization while monitoring.

The included script prints alerts in Termux. For audible Termux-only alerts, you can
add a `termux-media-player play /path/to/your/ringtone.mp3` command inside `notify()`
after installing Termux:API and granting notification/media permissions.

## Product configuration
Each product entry supports:
- `name`: label shown in alerts
- `store`: informational store identifier
- `url`: exact product page URL
- `in_stock_text`: text clues indicating availability
- `out_of_stock_text`: text clues indicating unavailable stock
- `enabled`: true/false

If the store's page does not expose stock text in its HTML, a store-specific detector
will be needed. Do not assume a page-wide "Add to cart" phrase belongs to the selected
variant; verify it manually.
