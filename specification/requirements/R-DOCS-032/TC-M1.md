---
id: TC-M1
title: pip installs from the checkout
verifies: [C3]
---

Manual: in a scratch virtual environment, `MOCKITDOWN_SOURCE=file://<mockitdown checkout>/python pip install -r requirements.txt` installs mockitdown with the `markdown` extra, and `zensical build` renders a screen's mockup in the tier's pack.
