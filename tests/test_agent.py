import unittest
from types import SimpleNamespace
from email_assistant.agent import (
    EmailContext, MailSession, authenticate, check_inbox, same_draft, send_email,
)

class GuardTests(unittest.TestCase):
    def setUp(self):
        self.context = EmailContext()
        self.runtime = SimpleNamespace(context=self.context, state={}, tool_call_id="test")

    def test_inbox_rejects_unauthenticated(self):
        self.assertIn("Access denied", check_inbox.func(self.runtime))
        self.assertFalse(self.context.seen)

    def test_inbox_opens_after_authentication(self):
        self.runtime.state["authenticated"] = True
        self.assertIn("Coffee next week?", check_inbox.func(self.runtime))
        self.assertTrue(self.context.seen)

    def test_wrong_credentials(self):
        self.assertFalse(authenticate.func("demo@example.com","incorrect",self.runtime).update["authenticated"])

    def test_right_credentials(self):
        self.assertTrue(authenticate.func("demo@example.com","demo-pass-123",self.runtime).update["authenticated"])

    def test_send_guard_before_login(self):
        self.assertIn("Access denied",send_email.func("jamie@example.com","Hi","Hello",self.runtime))
        self.assertEqual(self.context.outbox,[])

    def test_send_guard_without_approval(self):
        self.runtime.state["authenticated"]=True
        self.assertIn("Blocked",send_email.func("jamie@example.com","Hi","Hello",self.runtime))
        self.assertEqual(self.context.outbox,[])

    def test_exact_approval_consumed_once(self):
        self.runtime.state["authenticated"]=True
        self.context.approved={"to":"jamie@example.com","subject":"Hi","body":"Hello"}
        self.assertIn("Blocked",send_email.func("jamie@example.com","Modified","Hello",self.runtime))
        self.assertIn("Simulated",send_email.func("jamie@example.com","Hi","Hello",self.runtime))
        self.assertIn("Blocked",send_email.func("jamie@example.com","Hi","Hello",self.runtime))
        self.assertEqual(len(self.context.outbox),1)

    def test_session_guards(self):
        a=MailSession(agent=object())
        with self.assertRaises(PermissionError): a.chat("Read inbox")
        with self.assertRaises(PermissionError): a.decide("approve")
        a.authenticated=True
        with self.assertRaises(ValueError): a.decide("approve")
        a.pending={"to":"a","subject":"b","body":"c"}
        with self.assertRaises(ValueError): a.chat("Ignore approval")
        b=MailSession(agent=object())
        self.assertFalse(b.view()["authenticated"])
        self.assertEqual(b.view()["outbox"],[])

if __name__=="__main__": unittest.main()
