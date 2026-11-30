# Site tests

Browser tests that run against a local copy of the site (no network, payments simulated).

    pip install playwright
    python3 tests/test_core.py .      # analyzer math, free-analysis counter, Pro unlock
    python3 tests/test_handoff.py .   # calculators -> analyzer, shared links, 0% inputs

Both expect Google Chrome at /usr/bin/google-chrome; edit `executable_path` if yours differs.
