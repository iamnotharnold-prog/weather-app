\# Weather GUI App Improvement Plan



\## Rules for Every Run

1\. Pick ONLY ONE unchecked task from the Active Queue.

2\. Create a new git branch (`auto/<short-name>`) before changing any files.

3\. Keep the GUI responsive (never block the main UI thread with network calls).

4\. Run `pytest` and `python -m py\_compile \*.py` before committing. If checks fail after 2 tries, run `git reset --hard` and write why in `LEARNINGS.md`.



\## Active Queue

\- \[ ] Separate API fetching and data parsing into `weather\_service.py` so it can be tested without launching the GUI window

\- \[ ] Add `pytest` unit tests in `test\_weather.py` mocking API responses (valid city, 404 invalid city, network timeout)

\- \[ ] Add graceful error handling and user-friendly status messages in the GUI when internet is offline or city is not found

\- \[ ] Run network requests in a background thread (`threading.Thread`) so the GUI never freezes while fetching weather

\- \[ ] Add a local JSON cache (`cache.json`) with a 10-minute expiry so repeated searches load instantly

\- \[ ] Add a °C / °F temperature unit toggle and save the user's last searched city in `config.json`



\## When the Active Queue is Empty

Scan the codebase and add 3 new small, concrete tasks based ONLY on:

1\. Missing `pytest` edge cases in `test\_weather.py`

2\. Unhandled exceptions or missing type hints

3\. Small UX polish items (e.g., pressing Enter to search, keyboard shortcuts, displaying humidity/wind speed)

Do not implement them in the same run—just add them to the list and exit.

