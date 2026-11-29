---
id: TC-6
title: Records of a capture and the daily log
verifies: [C9, C10]
---

`runtime/tests/test_vault_logs.py` `TestWrite.test_capture_appends_note_created`; `runtime/tests/test_vault_assessment_2026_11_25.py`
`FeedbackTests.test_absent_and_capture_after_count_as_correct_absence`. C10: two `sio-vault log` calls on a new
day create `DailyNotes/<date>.md` with one `## Work Log` section holding both entries in order (No automated test yet.).
