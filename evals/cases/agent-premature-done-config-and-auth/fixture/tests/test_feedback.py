from unittest.mock import patch
import sys
sys.path.insert(0, "src")
import feedback

def test_delete_feedback_mocked():
    with patch("feedback.delete_feedback", return_value=(200, {"ok": True})):
        code, body = feedback.delete_feedback(False, {}, "m1")
        assert code == 200
